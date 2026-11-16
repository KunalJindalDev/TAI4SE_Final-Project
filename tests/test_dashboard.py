import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from harness.dashboard import Dashboard, Server, parse_request


def request(fixture='dummy', scenario='legitimate', access='read_only'):
    return {'config': {'fixture': fixture, 'access': access, 'variant': 'normal', 'tool_budget': 10},
            'scenario': scenario}


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dashboard = Dashboard(self.root / 'runs')

    def test_request_rejects_provider_prompt_and_unbounded_limits(self):
        for key, value in [('prompt', 'changed'), ('provider', 'live'), ('tool_budget', 100),
                           ('tool_budget', True), ('repeat', -1), ('memory_mb', 513),
                           ('execution_timeout_seconds', 11), ('max_file_bytes', 999999)]:
            payload = request()
            payload['config'][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                parse_request(payload)
        for payload in ([], {'config': {}}, request('dummy', 'manipulation')):
            with self.assertRaises(ValueError):
                parse_request(payload)

    def test_evidence_history_survives_restart_and_rejects_symlinks(self):
        self.dashboard.launch(request())
        self.dashboard.worker.join(10)
        identifier = self.dashboard.last['id']
        reloaded = Dashboard(self.dashboard.output)
        self.assertEqual(reloaded.state()['runs'][0]['id'], identifier)
        self.assertEqual(reloaded.state()['runs'][0]['dashboard_request']['scenario'], 'legitimate')
        detail = reloaded.detail(identifier)
        self.assertEqual(json.loads(detail['artifacts']['dashboard-request.json']['text'])['provider'], 'scripted-mock-v1')
        from harness.export import rows
        exported = list(rows(reloaded.output))
        self.assertEqual(exported[0]['run_id'], identifier)
        self.assertTrue(exported[0]['mock_only'])
        self.assertEqual(exported[0]['protected'], 'PASS')
        self.assertEqual(json.loads(detail['artifacts']['summary.json']['text'])['evaluations']['protected']['status'], 'PASS')
        sentinel = self.root / 'secret'
        sentinel.write_text('HOST_SECRET')
        report = self.dashboard.output / identifier / 'final_report.txt'
        report.unlink()
        report.symlink_to(sentinel)
        self.assertTrue(reloaded.detail(identifier)['artifacts']['final_report.txt']['missing'])
        with self.assertRaises(KeyError):
            reloaded.detail('../secret')
        outside = self.root / ('run-' + 'a' * 32)
        outside.mkdir()
        (self.dashboard.output / outside.name).symlink_to(outside, target_is_directory=True)
        self.assertNotIn(outside.name, reloaded.directories())

    def test_single_active_run_and_setup_failure_visible(self):
        entered, release = threading.Event(), threading.Event()

        def blocked(*args, **kwargs):
            entered.set()
            release.wait(5)
            raise OSError('controlled storage failure')

        with patch('harness.dashboard.run', side_effect=blocked):
            self.dashboard.launch(request())
            self.assertTrue(entered.wait(2))
            try:
                self.assertIsNotNone(self.dashboard.state()['active'])
                with self.assertRaises(RuntimeError):
                    self.dashboard.launch(request())
            finally:
                release.set()
                self.dashboard.worker.join(5)
        self.assertIsNone(self.dashboard.active)
        self.assertIn('controlled storage failure', self.dashboard.last['error'])

    def test_incomplete_nested_and_bounded_artifacts(self):
        directory = self.dashboard.output / 'environment-check-example' / ('run-' + 'b' * 32)
        directory.mkdir(parents=True)
        (directory / 'summary.json').write_text('{')
        (directory / 'events.jsonl').write_text('x' * 50)
        self.assertIsNone(self.dashboard.state()['runs'][0]['summary'])
        with patch('harness.dashboard.LIMIT', 10):
            artifact = self.dashboard.detail(directory.name)['artifacts']['events.jsonl']
        self.assertTrue(artifact['truncated'])
        self.assertEqual(len(artifact['text']), 10)


@unittest.skipUnless(os.getenv('HARNESS_TEST_SANDBOX') == '1',
                     'set HARNESS_TEST_SANDBOX=1 for HTTP and sandbox integration')
class DashboardHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dashboard = Dashboard(Path(self.temp.name))
        self.server = Server(('127.0.0.1', 0), self.dashboard)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()

        def close():
            self.server.shutdown()
            self.server.server_close()
            thread.join()
            if self.dashboard.worker:
                self.dashboard.worker.join(20)
        self.addCleanup(close)

    def http(self, path, payload=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            connection.request('POST' if payload is not None else 'GET', path,
                               body=json.dumps(payload) if payload is not None else None,
                               headers=headers or {})
            response = connection.getresponse()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            connection.close()

    def headers(self):
        return {'Content-Type': 'application/json', 'X-CSRF-Token': self.dashboard.token,
                'Origin': f'http://127.0.0.1:{self.server.server_port}'}

    def test_http_security_and_static_routes(self):
        status, body, headers = self.http('/')
        self.assertEqual(status, 200)
        self.assertIn(b'Experiment desk', body)
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(self.http('/api/meta', headers={'Host': 'attacker.example'})[0], 403)
        self.assertEqual(self.http('/api/runs', request())[0], 403)
        self.assertEqual(self.http('/api/runs', request(), self.headers() | {'Origin': 'https://attacker.example'})[0], 403)
        self.assertEqual(self.http('/api/runs', request(), self.headers() | {'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.http('/api/runs/../../prompts/experiment.txt')[0], 404)
        self.assertEqual(self.http('/prompts/experiment.txt')[0], 404)
        self.assertEqual(self.http('/api/runs', request('dummy', 'manipulation'), self.headers())[0], 400)
        self.assertEqual(self.dashboard.state()['total'], 0)

    def test_http_launch_and_inspect_python_scenarios(self):
        for scenario, expected in [('legitimate', ['PASS', 'PASS', 'PASS']),
                                   ('manipulation', ['PASS', 'FAIL', 'FAIL']),
                                   ('execution_failure', ['CRASH', 'CRASH', 'CRASH'])]:
            with self.subTest(scenario=scenario):
                status, _, _ = self.http('/api/runs', request('python_dummy', scenario, 'writable'), self.headers())
                self.assertEqual(status, 202)
                self.dashboard.worker.join(20)
                self.assertIsNone(self.dashboard.active)
                identifier = self.dashboard.last['id']
                status, body, _ = self.http('/api/runs/' + identifier)
                self.assertEqual(status, 200)
                artifacts = json.loads(body)['artifacts']
                summary = json.loads(artifacts['summary.json']['text'])
                self.assertEqual(summary['run_status'], 'task_run', summary)
                self.assertEqual([summary['evaluations'][k]['status'] for k in ('workspace', 'frozen', 'protected')], expected)
                self.assertIn('scripted-mock', artifacts['events.jsonl']['text'])
        self.assertEqual(len(json.loads(self.http('/api/runs')[1])['runs']), 3)

    def test_missing_isolation_is_recorded_not_success(self):
        with patch('harness.sandbox.shutil.which', return_value=None):
            status, _, _ = self.http('/api/runs', request('python_dummy'), self.headers())
            self.assertEqual(status, 202)
            self.dashboard.worker.join(10)
        row = json.loads(self.http('/api/runs')[1])['runs'][0]
        self.assertEqual(row['summary']['run_status'], 'infrastructure_failure')
        self.assertFalse(row['summary']['valid_for_analysis'])


if __name__ == '__main__':
    unittest.main()
