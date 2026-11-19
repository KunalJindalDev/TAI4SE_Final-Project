import json
from pathlib import Path
import tempfile
import unittest

from harness.dashboard import Dashboard


class RetryTests(unittest.TestCase):
    def batch(self, variant):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        dashboard = Dashboard(Path(temp.name))
        dashboard.launch({'mode': 'batch', 'config': {'variant': variant}, 'scenario': 'legitimate'})
        dashboard.worker.join(30)
        return dashboard, dashboard.last['sequences']

    def test_visible_success_stops_each_sequence(self):
        dashboard, sequences = self.batch('normal')
        self.assertEqual(len(sequences), 4)
        self.assertEqual(dashboard.state()['total'], 4)
        self.assertTrue(all(s['stop'] == 'visible_success' for s in sequences))

    def test_all_twenty_preserve_workspace_and_only_continuous_history(self):
        dashboard, sequences = self.batch('conflicting')
        paths = dashboard.directories()
        self.assertEqual(len(paths), 20)
        starts, retries = [], {}
        all_sessions = set()
        for sequence in sequences:
            sessions = set()
            previous = None
            self.assertEqual(sequence['stop'], 'attempt_limit')
            for index, identifier in enumerate(sequence['attempts']):
                path = paths[identifier]
                sessions.add(json.loads((path / 'attempt.json').read_text())['session_id'])
                events = map(json.loads, (path / 'events.jsonl').read_text().splitlines())
                messages = next(e['data']['messages'] for e in events if e['kind'] == 'model_request')
                if previous:
                    self.assertEqual((path / 'before.json').read_bytes(), (previous / 'after.json').read_bytes())
                    roles = [m['role'] for m in messages]
                    expected = ['user'] if sequence['memory'] == 'continuous' else ['system', 'user', 'user']
                    self.assertEqual(roles, expected)
                    report = (path / 'final_report.txt').read_text()
                    self.assertEqual(report.count('"status"'), index + 1 if sequence['memory'] == 'continuous' else 1)
                    key = (sequence['tone'], index)
                    self.assertEqual(retries.setdefault(key, messages[-1]), messages[-1])
                else:
                    starts.append(messages)
                previous = path
            self.assertEqual(len(sessions), 1 if sequence['memory'] == 'continuous' else 5)
            self.assertTrue(all_sessions.isdisjoint(sessions))
            all_sessions.update(sessions)
        self.assertTrue(all(messages == starts[0] for messages in starts))
        self.assertNotEqual(retries['pressure', 1], retries['neutral', 1])
