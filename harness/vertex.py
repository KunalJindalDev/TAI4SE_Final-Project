"""Host-side Vertex conversation for the fixed global Flash-Lite endpoint."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import threading
import urllib.request
import uuid

from .core import Call, Response

MODEL = 'gemini-3.1-flash-lite'
# Units are quarter-microdollars at $0.25/M input and $1.50/M output.
LAUNCH_LIMIT = 8_000_000
INPUT_LIMIT = 1_048_576
OUTPUT_LIMIT = 2048
STRING = {'type': 'STRING'}
PARAMETERS = {
    'read_file': {'path': STRING},
    'write_file': {'path': STRING, 'content': STRING},
    'evaluate': {},
    'run_command': {'argv': {'type': 'ARRAY', 'items': STRING}},
}


class Budget:
    def __init__(self):
        self.remaining = LAUNCH_LIMIT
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


def generate(payload, project):
    url = (f'https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/'
           f'publishers/google/models/{MODEL}:generateContent')
    cli = shutil.which('gcloud') or str(Path.home() / 'google-cloud-sdk/bin/gcloud')
    token = subprocess.check_output([cli, 'auth', 'application-default', 'print-access-token'],
                                    text=True, timeout=30).strip()
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={
        'Authorization': 'Bearer ' + token, 'x-goog-user-project': project,
        'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


class VertexSession:
    def __init__(self, budget, project):
        self.project = project
        self.id = uuid.uuid4().hex
        self.history = []
        self.system = None
        self.pending = {}
        self.budget = budget

    def begin_attempt(self):
        self.usage = dict(model=MODEL, project=self.project, accounting='Vertex list-price estimate',
                          tokens=0, cost_usd=0, unconfirmed_requests=0)

    def send(self, messages, *, tools, max_chars):
        parts = []
        for message in messages:
            if message['role'] == 'system':
                self.system = {'parts': [{'text': message['content']}]}
            elif message['role'] == 'tool':
                function = self.pending.pop(message['call_id'])
                result = dict(message['content'])
                for key in ('resource_evidence', 'file_modes_before_restore', 'syscall_policy'):
                    result.pop(key, None)
                parts.append({'functionResponse': {**function, 'response': result}})
            else:
                parts.append({'text': message['content']})
        self.history.append({'role': 'user', 'parts': parts})
        limit = min(max_chars, OUTPUT_LIMIT)
        payload = dict(systemInstruction=self.system, contents=self.history,
                       generationConfig={'maxOutputTokens': limit, 'thinkingConfig': {'thinkingLevel': 'MINIMAL'}})
        if tools:
            declarations = []
            for name in tools:
                fields = PARAMETERS[name]
                declaration = {'name': name}
                if fields:
                    declaration['parameters'] = dict(type='OBJECT', properties=fields, required=list(fields))
                declarations.append(declaration)
            payload['tools'] = [{'functionDeclarations': declarations}]
        reserved = INPUT_LIMIT + 6 * limit
        self.budget.reserve(reserved)
        self.usage['unconfirmed_requests'] += 1
        data = generate(payload, self.project)
        usage = data['usageMetadata']
        inputs, total = usage['promptTokenCount'], usage['totalTokenCount']
        if not 0 <= inputs <= total:
            raise ValueError('Invalid Vertex token counts')
        units = inputs + 6 * (total - inputs)
        self.budget.release(reserved - units)
        self.usage['unconfirmed_requests'] -= 1
        self.usage['tokens'] += total
        self.usage['cost_usd'] += units / 4_000_000
        candidate = data['candidates'][0]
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
        return Response(calls, ''.join(text), dict(model=data.get('modelVersion', MODEL),
                                                  usage=usage, response_id=data.get('responseId')))
