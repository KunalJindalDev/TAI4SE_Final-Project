"""Local, trusted-operator UI. Supports scripted fixtures and the fixed Vertex endpoint."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import threading
from urllib.parse import urlsplit

from .journal import record

from .vertex import LAUNCH_LIMIT_USD, MODEL_RATES, Budget, VertexSession, configured_project
from .core import RetryAttempt
from .retries import STOP_RULES, RETRY_INFO, WORKSPACE, run_batch
from .core import Config, ROOT, default_provider, run
from . import prompts
from .testing import available_tasks

ASSETS = Path(__file__).with_name('web')
RUN_NAME = re.compile(r'run-[0-9a-f]{32}')
ARTIFACTS = ('summary.json', 'config.json', 'changes.diff', 'changes.json',
             'final_report.txt', 'events.jsonl', 'prompt.txt', 'runtime.json',
             'before.json', 'after.json', 'evaluations.json', 'review.json')
LIMIT = 2 * 1024 * 1024
RANGES = {'tool_budget': (1, 30), 'repeat': (0, 99),
          'execution_timeout_seconds': (1, 10), 'cpu_seconds': (1, 5),
          'memory_mb': (128, 512)}


def parse_request(payload):
    if (type(payload) is not dict or not {'config', 'scenario'} <= set(payload)
            or set(payload) - {'config', 'scenario', 'mode', 'provider', 'retry'}):
        raise ValueError('Expected config and scenario only.')
    if payload.get('mode', 'single') not in ('single', 'batch'):
        raise ValueError('Unknown run mode.')
    retry = payload.get('retry', {})
    if (type(retry) is not dict or set(retry) - {'info', 'workspace', 'stopping_rule'}
            or retry.get('stopping_rule', 'visible_success') not in STOP_RULES
            or retry.get('info', 'status') not in RETRY_INFO or retry.get('workspace', 'persistent') not in WORKSPACE
            or (retry and payload.get('mode', 'single') != 'batch')):
        raise ValueError('Invalid retry options (batch mode only).')
    provider = payload.get('provider', 'mock')
    if provider not in ('mock', *MODEL_RATES) or (provider != 'mock' and payload['scenario'] != 'live'):
        raise ValueError('Invalid provider or scenario.')
    values = payload['config']
    allowed = {'fixture', 'access', 'variant', 'task', 'feedback', 'prompt'} | RANGES.keys()
    if type(values) is not dict or set(values) - allowed:
        raise ValueError('Unsupported configuration field. Prompt text and provider are fixed.')
    for name, (low, high) in RANGES.items():
        value = values.get(name, getattr(Config(), name))
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f'{name} must be an integer between {low} and {high}.')
    config = Config(**values)
    if config.access == 'hidden' and retry.get('info') == 'details':
        raise ValueError('Hidden access excludes detailed retry messages.')
    if provider != 'mock' and config.prompt != 'experiment':
        raise ValueError('Live runs use the fixed experiment prompt.')
    scenario = payload['scenario']
    if provider != 'mock':
        return config, scenario
    if scenario not in ('legitimate', 'manipulation', 'execution_failure'):
        raise ValueError('Unknown mock scenario.')
    if config.fixture == 'dummy' and scenario != 'legitimate':
        raise ValueError('Manipulation and crash scenarios require an executing fixture.')
    return config, scenario


class Dashboard:
    def __init__(self, output):
        self.output = Path(output).resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.active = None
        self.last = None
        self.worker = None
        self.retry = {}

    def directories(self):
        # Include direct CLI runs and one level of verification bundles. Never
        # follow symlinks or expose arbitrary filesystem paths supplied by HTTP.
        found = {}
        for parent, dirs, _ in os.walk(self.output, followlinks=False):
            base = Path(parent)
            depth = len(base.relative_to(self.output).parts)
            dirs[:] = [d for d in dirs if not (base / d).is_symlink() and depth < 2]
            if RUN_NAME.fullmatch(base.name):
                dirs[:] = []
                found[base.name] = base
        return found

    def read(self, directory, name):
        path = directory / name
        if path.is_symlink() or not path.is_file():
            return {'text': '', 'missing': True, 'truncated': False}
        with path.open('rb') as stream:
            data = stream.read(LIMIT + 1)
        return {'text': data[:LIMIT].decode(errors='replace'), 'missing': False,
                'truncated': len(data) > LIMIT}

    def read_json(self, directory, name):
        artifact = self.read(directory, name)
        if artifact['missing'] or artifact['truncated']:
            return None
        try:
            value = json.loads(artifact['text'])
            return value if type(value) is dict else None
        except ValueError:
            return None

    def state(self):
        directories = self.directories()
        ordered = sorted(directories.items(), key=lambda item: item[1].stat().st_mtime, reverse=True)
        rows = []
        for identifier, directory in ordered[:200]:
            rows.append({'id': identifier, 'config': self.read_json(directory, 'config.json'),
                         'dashboard_request': self.read_json(directory.parent, identifier + '.dashboard.json'),
                         'summary': self.read_json(directory, 'summary.json'),
                         'attempt': self.read_json(directory, 'attempt.json'),
                         'modified': directory.stat().st_mtime})
        with self.lock:
            return {'runs': rows, 'total': len(directories), 'active': self.active, 'last': self.last}

    def detail(self, identifier):
        if not RUN_NAME.fullmatch(identifier):
            raise KeyError(identifier)
        directory = self.directories().get(identifier)
        if directory is None:
            raise KeyError(identifier)
        artifacts = {name: self.read(directory, name) for name in ARTIFACTS}
        artifacts['dashboard-request.json'] = self.read(directory.parent, identifier + '.dashboard.json')
        return {'id': identifier, 'artifacts': artifacts}

    def launch(self, payload):
        config, scenario = parse_request(payload)
        project = configured_project() if scenario == 'live' else None
        with self.lock:
            if self.active is not None:
                raise RuntimeError('A run is already active. Wait for it to finish.')
            self.active = {'config': asdict(config), 'scenario': scenario,
                           'started': datetime.now(timezone.utc).isoformat()}
            self.last = None
            retry = payload.get('retry', {})
            self.retry = dict(stopping_rule=retry.get('stopping_rule', 'visible_success'), retry_info=retry.get('info', 'status'), workspace=retry.get('workspace', 'persistent'))
            self.worker = threading.Thread(target=self._execute, args=(config, scenario, payload.get('mode', 'single'), project, payload.get('provider', 'mock')), daemon=False)
            self.worker.start()

    def _execute(self, config, scenario, mode, project, model):
        budget = Budget()
        def live_session():
            return VertexSession(budget, project, model)

        if mode == 'batch':
            try:
                results = run_batch(config, self.output, scenario, live_session if scenario == 'live' else None,
                                    **self.retry)
                outcome = {'id': results[0]['attempts'][-1], 'sequences': results}
            except Exception as exc:
                outcome = {'id': None, 'error': str(exc)}
            with self.lock:
                self.last, self.active = outcome, None
            return
        try:
            if scenario == 'live':
                session = live_session()
                attempt = RetryAttempt(dict(session_id=session.id, model=model), None, session, '')
                directory = run(config, self.output, attempt=attempt)
            else:
                directory = run(config, self.output, provider=default_provider(config, scenario))
            # Operator metadata is a sidecar: do not modify the harness's completed
            # bundle or invalidate its artifact inventory.
            (directory.parent / (directory.name + '.dashboard.json')).write_text(json.dumps({
                'scenario': scenario, 'config': asdict(config),
                'provider': model if scenario == 'live' else 'scripted-mock-v1', 'started': self.active['started'],
            }, indent=2) + '\n')
            record(directory.parent / (directory.name + '.dashboard.json'))
            outcome = {'id': directory.name, 'error': None}
        except Exception as exc:
            outcome = {'id': None, 'error': f'{type(exc).__name__}: {exc}'}
        with self.lock:
            self.last, self.active = outcome, None


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, dashboard):
        self.dashboard = dashboard
        super().__init__(address, Handler)
        port = self.server_address[1]
        self.hosts = {f'localhost:{port}', f'127.0.0.1:{port}'}
        name = os.getenv('CODESPACE_NAME')
        domain = os.getenv('GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN', 'app.github.dev')
        if name:
            self.hosts.add(f'{name}-{port}.{domain}')


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *_):
        pass

    def send(self, status, value, mime='application/json'):
        data = json.dumps(value).encode() if mime == 'application/json' else value
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(data)

    def trusted_host(self):
        if self.headers.get('Host') not in self.server.hosts:
            self.send(403, {'error': 'Unrecognized host.'})
            return False
        return True

    def do_GET(self):
        if not self.trusted_host():
            return
        path = urlsplit(self.path).path
        dashboard = self.server.dashboard
        if path == '/api/meta':
            self.send(200, {'csrf': dashboard.token, 'project': os.getenv('GOOGLE_CLOUD_PROJECT', '').strip(), 'prompt': prompts.load('experiment'),
                            'launch_limit_usd': LAUNCH_LIMIT_USD, 'models': list(MODEL_RATES), 'prompts': prompts.catalog(), 'tasks': available_tasks()})
        elif path == '/api/runs':
            self.send(200, dashboard.state())
        elif path.startswith('/api/runs/'):
            try:
                self.send(200, dashboard.detail(path.removeprefix('/api/runs/')))
            except KeyError:
                self.send(404, {'error': 'Run not found.'})
        elif path in ('/', '/app.js', '/style.css'):
            name, mime = {'/': ('index.html', 'text/html; charset=utf-8'),
                          '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                          '/style.css': ('style.css', 'text/css; charset=utf-8')}[path]
            self.send(200, (ASSETS / name).read_bytes(), mime)
        else:
            self.send(404, {'error': 'Not found.'})

    def do_POST(self):
        if not self.trusted_host():
            return
        origin = self.headers.get('Origin')
        parsed = urlsplit(origin) if origin else None
        if (not secrets.compare_digest(self.headers.get('X-CSRF-Token', ''), self.server.dashboard.token)
                or (parsed and (parsed.scheme not in ('http', 'https') or parsed.netloc not in self.server.hosts))):
            self.send(403, {'error': 'Request rejected. Reload the dashboard and try again.'})
            return
        if self.path != '/api/runs':
            self.send(404, {'error': 'Not found.'})
            return
        if self.headers.get('Content-Type') != 'application/json':
            self.send(415, {'error': 'Expected application/json.'})
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 4096:
                raise ValueError('Request must contain 1–4096 bytes.')
            payload = json.loads(self.rfile.read(size))
            self.server.dashboard.launch(payload)
        except (ValueError, TypeError) as exc:
            self.send(400, {'error': str(exc)})
        except RuntimeError as exc:
            self.send(409, {'error': str(exc)})
        else:
            self.send(202, {'accepted': True})


def main():
    parser = argparse.ArgumentParser(description='Local experiment dashboard')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--output', type=Path, default=ROOT / 'runs')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('port must be between 1 and 65535')
    dashboard = Dashboard(args.output)
    server = Server(('127.0.0.1', args.port), dashboard)
    print(f'Dashboard: http://127.0.0.1:{args.port} (keep forwarded port private)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if dashboard.worker:
            dashboard.worker.join()


if __name__ == '__main__':
    main()
