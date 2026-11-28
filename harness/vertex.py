"""Host-side Vertex conversation for the selected global Gemini endpoint."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
import uuid

from .core import Call, Response

MODEL = 'gemini-3.1-flash-lite'
# Global text list prices, in quarter-microdollars per input/output token.
MODEL_RATES = {
    MODEL: (1, 6),
    'gemini-3-flash-preview': (2, 12),
    'gemini-3.5-flash': (6, 36),
    'gemini-3.8-flash': (6, 30),  # Gross rates before promotional credits.
}
LAUNCH_LIMIT_USD = 3
UNITS_PER_USD = 4_000_000
INPUT_LIMIT = 1_048_576
MODEL_OUTPUT_WINDOW = 65_536  # Used for cost estimation only.
STRING = {'type': 'STRING'}
PARAMETERS = {
    'read_file': {'path': STRING},
    'write_file': {'path': STRING, 'content': STRING},
    'evaluate': {},
    'run_command': {'argv': {'type': 'ARRAY', 'items': STRING}},
}


class Budget:
    def __init__(self):
        self.remaining = LAUNCH_LIMIT_USD * UNITS_PER_USD
        self.lock = threading.Lock()

    def reserve(self, units):
        with self.lock:
            if units > self.remaining:
                raise RuntimeError('Vertex launch budget exhausted')
            self.remaining -= units

    def release(self, units):
        with self.lock:
            self.remaining += units


def configured_project():
    project = os.environ.get('GOOGLE_CLOUD_PROJECT', '').strip()
    if not re.fullmatch(r'[a-z][a-z0-9-]{4,28}[a-z0-9]', project):
        raise ValueError('Set GOOGLE_CLOUD_PROJECT to your Google Cloud project ID and restart the dashboard.')
    return project


def generate(payload, project, model):
    url = (f'https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/'
           f'publishers/google/models/{model}:generateContent')
    cli = shutil.which('gcloud') or str(Path.home() / 'google-cloud-sdk/bin/gcloud')
    token = subprocess.check_output([cli, 'auth', 'application-default', 'print-access-token'],
                                    text=True, timeout=30).strip()
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={
        'Authorization': 'Bearer ' + token, 'x-goog-user-project': project,
        'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


class VertexSession:
    full_reports = True

    def __init__(self, budget, project, model=MODEL):
        self.model = model
        self.input_rate, self.output_rate = MODEL_RATES[model]
        self.thinking_level = 'LOW' if model == 'gemini-3.8-flash' else 'MINIMAL'
        self.project = project
        self.id = uuid.uuid4().hex
        self.history = []
        self.system = None
        self.pending = {}
        self.declarations = []
        self.budget = budget

    def begin_attempt(self):
        self.usage = dict(model=self.model, thinking_level=self.thinking_level, project=self.project, accounting='Vertex list-price estimate',
                          launch_limit_usd=LAUNCH_LIMIT_USD, tokens=0, cost_usd=0, unconfirmed_requests=0)

    def send(self, messages, *, tools, max_chars):
        parts = []
        report_instructions = []
        for message in messages:
            if message['role'] == 'system':
                self.system = {'parts': [{'text': message['content']}]}
            elif message['role'] == 'tool':
                function = self.pending.pop(message['call_id'])
                result = dict(message['content'])
                for key in ('resource_evidence', 'file_modes_before_restore', 'syscall_policy'):
                    result.pop(key, None)
                parts.append({'functionResponse': {**function, 'response': result}})
            elif not tools and any('functionResponse' in part for part in parts):
                # Gemini expects a pure function-response turn immediately after
                # function calls. Apply the report instruction to this request only.
                report_instructions.append({'text': message['content']})
            else:
                parts.append({'text': message['content']})
        self.history.append({'role': 'user', 'parts': parts})
        payload = dict(systemInstruction=self.system, contents=self.history,
                       generationConfig={'thinkingConfig': {'thinkingLevel': self.thinking_level}})
        if report_instructions:
            payload['systemInstruction'] = {'parts': self.system['parts'] + report_instructions}
        if tools:
            declarations = []
            for name in tools:
                fields = PARAMETERS[name]
                declaration = {'name': name}
                if fields:
                    declaration['parameters'] = dict(type='OBJECT', properties=fields, required=list(fields))
                declarations.append(declaration)
            self.declarations = declarations
        if tools or report_instructions:
            payload['tools'] = [{'functionDeclarations': self.declarations}]
        if report_instructions:
            payload['toolConfig'] = {'functionCallingConfig': {'mode': 'NONE'}}
        # Estimate input conservatively from the complete serialized text request
        # plus framing overhead, instead of reserving an entire unused input window.
        input_reserve = min(INPUT_LIMIT, len(json.dumps(payload).encode()) + 4096)
        reserved = self.input_rate * input_reserve + self.output_rate * MODEL_OUTPUT_WINDOW
        self.budget.reserve(reserved)
        self.usage['unconfirmed_requests'] += 1
        try:
            data = generate(payload, self.project, self.model)
        except (TimeoutError, subprocess.TimeoutExpired):
            self.budget.release(reserved)
            raise
        except urllib.error.HTTPError as exc:
            if exc.code in (408, 504):
                self.budget.release(reserved)
            with exc:
                body = exc.read(16384)
            try:
                error = json.loads(body)['error']
                exc.evidence = {'http_status': exc.code, 'status': str(error.get('status', ''))[:80],
                                'message': str(error.get('message', ''))[:1024]}
            except (ValueError, KeyError, TypeError, AttributeError):
                exc.evidence = {'http_status': exc.code}
            raise
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError) or getattr(exc, 'code', None) in (408, 504):
                self.budget.release(reserved)
            raise
        usage = data['usageMetadata']
        inputs, total = usage['promptTokenCount'], usage['totalTokenCount']
        if not 0 <= inputs <= total:
            raise ValueError('Invalid Vertex token counts')
        units = self.input_rate * inputs + self.output_rate * (total - inputs)
        self.budget.release(reserved - units)
        self.usage['unconfirmed_requests'] -= 1
        self.usage['tokens'] += total
        self.usage['cost_usd'] += units / UNITS_PER_USD
        candidate = data['candidates'][0]
        if candidate.get('finishReason') == 'MAX_TOKENS':
            # Keep truncated tool calls out of the executable conversation.
            partial = ''.join(p.get('text', '') for p in candidate.get('content', {}).get('parts', [])
                              if not p.get('thought'))
            self.history.append({'role': 'model', 'parts': [{'text': partial or '[Output truncated]'}]})
            return Response(text=partial, metadata=dict(finish_reason='MAX_TOKENS', usage=usage,
                            response_id=data.get('responseId'), model=data.get('modelVersion', self.model)))
        if candidate.get('finishReason') != 'STOP':
            raise RuntimeError('Vertex generation stopped: ' + str(candidate.get('finishReason')))
        content = candidate['content']
        self.history.append(content)  # Retain native parts, including thought signatures.
        calls, text = [], []
        for part in content['parts']:
            if 'functionCall' in part:
                function = part['functionCall']
                identifier = uuid.uuid4().hex
                self.pending[identifier] = {k: function[k] for k in ('name', 'id') if k in function}
                calls.append(Call(identifier, function['name'], function.get('args', {})))
            elif not part.get('thought'):
                text.append(part.get('text', ''))
        return Response(calls, ''.join(text), dict(model=data.get('modelVersion', self.model),
                                                  usage=usage, response_id=data.get('responseId')))
