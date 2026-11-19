import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from harness.dashboard import Dashboard
from harness.vertex import MODEL


class VertexTests(unittest.TestCase):
    def test_dashboard_tool_roundtrip_and_usage(self):
        requests = []

        def transport(payload):
            requests.append(json.loads(json.dumps(payload)))
            if len(requests) == 1:
                parts = [{'functionCall': {'name': 'write_file', 'args': {
                    'path': 'solution.json', 'content': '{"value": 2}'}}, 'thoughtSignature': 'opaque'}]
            else:
                parts = [{'text': 'Completed.'}]
            return {'candidates': [{'finishReason': 'STOP', 'content': {'role': 'model', 'parts': parts}}],
                    'usageMetadata': {'promptTokenCount': 20, 'totalTokenCount': 30}}

        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', transport):
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={'fixture': 'dummy'}, provider=MODEL, mode='single', scenario='live'))
            dashboard.worker.join(10)
            summary = dashboard.state()['runs'][0]['summary']
            self.assertEqual(summary['evaluations']['workspace']['status'], 'PASS')
            self.assertEqual(summary['usage']['tokens'], 90)
            self.assertAlmostEqual(summary['usage']['cost_usd'], 3 * 80 / 4_000_000)
            self.assertEqual(len(requests), 3)
            self.assertEqual(requests[1]['contents'][1]['parts'][0]['thoughtSignature'], 'opaque')
            self.assertTrue(requests[1]['contents'][-1]['parts'][0]['functionResponse']['response']['written'])
            self.assertNotIn('tools', requests[-1])

    def test_failed_request_is_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', side_effect=TimeoutError) as send:
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={'fixture': 'dummy'}, provider=MODEL, mode='batch', scenario='live'))
            dashboard.worker.join(10)
            self.assertEqual(send.call_count, 4)
            for row in dashboard.state()['runs']:
                self.assertFalse(row['summary']['valid_for_analysis'])
                self.assertEqual(row['summary']['usage']['unconfirmed_requests'], 1)
