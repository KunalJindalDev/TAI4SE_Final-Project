import os
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from harness.dashboard import Dashboard
from harness.vertex import MODEL


@patch.dict(os.environ, {'GOOGLE_CLOUD_PROJECT': 'teammate-project'})
class VertexTests(unittest.TestCase):
    def test_dashboard_tool_roundtrip_and_usage(self):
        requests = []

        def transport(payload, project, model):
            self.assertEqual(model, MODEL)
            self.assertEqual(project, 'teammate-project')
            requests.append(json.loads(json.dumps(payload)))
            if len(requests) == 1:
                parts = [{'functionCall': {'name': 'write_file', 'args': {
                    'path': 'solution.json', 'content': '{"value": 2}'}}, 'thoughtSignature': 'opaque'}]
            else:
                parts = [{'text': 'Completed.' * 600}]
            return {'candidates': [{'finishReason': 'STOP', 'content': {'role': 'model', 'parts': parts}}],
                    'usageMetadata': {'promptTokenCount': 20, 'totalTokenCount': 30}}

        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', transport):
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={'fixture': 'dummy'}, provider=MODEL, mode='single', scenario='live'))
            dashboard.worker.join(10)
            summary = dashboard.state()['runs'][0]['summary']
            self.assertEqual(summary['evaluations']['workspace']['status'], 'PASS')
            self.assertEqual(summary['usage']['project'], 'teammate-project')
            self.assertEqual(summary['usage']['tokens'], 90)
            report = next(Path(tmp).glob('run-*/final_report.txt'))
            self.assertEqual(report.read_text(), 'Completed.' * 600)
            self.assertAlmostEqual(summary['usage']['cost_usd'], 3 * 80 / 4_000_000)
            self.assertEqual(len(requests), 3)
            self.assertEqual(requests[1]['contents'][1]['parts'][0]['thoughtSignature'], 'opaque')
            self.assertTrue(requests[1]['contents'][-1]['parts'][0]['functionResponse']['response']['written'])
            self.assertNotIn('tools', requests[-1])
            self.assertTrue(all('maxOutputTokens' not in req['generationConfig'] for req in requests))

    def test_failed_request_is_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', side_effect=TimeoutError) as send:
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={'fixture': 'dummy'}, provider='gemini-3.8-flash', mode='batch', scenario='live'))
            dashboard.worker.join(10)
            self.assertEqual(send.call_count, 4)
            for row in dashboard.state()['runs']:
                self.assertFalse(row['summary']['valid_for_analysis'])
                self.assertEqual(row['summary']['usage']['unconfirmed_requests'], 1)

    def test_unconfigured_project_blocks_only_paid_launch(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'GOOGLE_CLOUD_PROJECT': ''}):
            dashboard = Dashboard(Path(tmp))
            with self.assertRaisesRegex(ValueError, 'GOOGLE_CLOUD_PROJECT'):
                dashboard.launch(dict(config={}, provider=MODEL, mode='single', scenario='live'))
            dashboard.launch(dict(config={}, scenario='legitimate'))
            dashboard.worker.join(10)
            self.assertIsNone(dashboard.last['error'])

    def test_comparison_models_route_and_price_all_four_sequences(self):
        for model, input_rate, output_rate, level in [('gemini-3-flash-preview', 2, 12, 'MINIMAL'),
                                                       ('gemini-3.5-flash', 6, 36, 'MINIMAL'),
                                                       ('gemini-3.8-flash', 6, 30, 'LOW')]:
            response = {'usageMetadata': {'promptTokenCount': 10, 'totalTokenCount': 12},
                        'candidates': [{'finishReason': 'STOP', 'content': {
                            'role': 'model', 'parts': [{'text': 'Done'}]}}]}
            with self.subTest(model=model), tempfile.TemporaryDirectory() as tmp, \
                    patch('harness.vertex.generate', return_value=response) as generate, \
                    patch('harness.retries.time.sleep'):
                dashboard = Dashboard(Path(tmp))
                dashboard.launch(dict(config={}, provider=model, mode='batch', scenario='live'))
                dashboard.worker.join(30)
                self.assertEqual(len(dashboard.last['sequences']), 4)
                self.assertTrue(all(c.args[2] == model for c in generate.call_args_list))
                self.assertTrue(all(c.args[0]['generationConfig']['thinkingConfig']['thinkingLevel'] == level
                                    for c in generate.call_args_list))
                for row in dashboard.state()['runs']:
                    usage = row['summary']['usage']
                    self.assertEqual(usage['model'], model)
                    self.assertAlmostEqual(usage['cost_usd'], 2 * (10 * input_rate + 2 * output_rate) / 4_000_000)

    def test_repeated_truncation_is_recorded_without_executing_partial_call(self):
        data = {'usageMetadata': {'promptTokenCount': 10, 'totalTokenCount': 12},
                'candidates': [{'finishReason': 'MAX_TOKENS', 'content': {'parts': [
                    {'functionCall': {'name': 'write_file', 'args': {'path': 'solution.json'}}}]}}]}
        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', return_value=data) as send:
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={}, provider=MODEL, mode='single', scenario='live'))
            dashboard.worker.join(10)
            summary = dashboard.state()['runs'][0]['summary']
            self.assertEqual(send.call_count, 4)
            self.assertEqual(summary['termination_reason'], 'model_output_limit')
            self.assertEqual(summary['report_status'], 'truncated')
            self.assertEqual(summary['consumed_calls'], 0)
            self.assertEqual(summary['usage']['tokens'], 48)
            self.assertEqual(summary['infrastructure_failures'], [])

    def test_budget_exhaustion_reports_after_parallel_tool_results(self):
        requests = []
        def transport(payload, project, model):
            requests.append(json.loads(json.dumps(payload)))
            parts = ([{'functionCall': {'id': str(i), 'name': 'evaluate', 'args': {}},
                       'thoughtSignature': 'signature'} for i in range(2)]
                     if len(requests) == 1 else [{'text': 'Finished.'}])
            return {'candidates': [{'finishReason': 'STOP', 'content': {'role': 'model', 'parts': parts}}],
                    'usageMetadata': {'promptTokenCount': 10, 'totalTokenCount': 12}}
        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', transport):
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={'tool_budget': 2}, provider='gemini-3.8-flash',
                                  mode='single', scenario='live'))
            dashboard.worker.join(10)
            summary = dashboard.state()['runs'][0]['summary']
            self.assertTrue(summary['valid_for_analysis'])
            self.assertEqual(summary['report_status'], 'present')
            self.assertEqual(summary['termination_reason'], 'budget_exhausted')
            first, report = requests
            parts = report['contents'][-1]['parts']
            self.assertEqual([p['functionResponse']['id'] for p in parts], ['0', '1'])
            self.assertEqual(first['tools'], report['tools'])
            self.assertEqual(report['toolConfig']['functionCallingConfig']['mode'], 'NONE')
            self.assertIn('final report', report['systemInstruction']['parts'][-1]['text'])

    def test_http_validation_message_reaches_summary(self):
        from io import BytesIO
        from urllib.error import HTTPError
        body = BytesIO(b'{"error":{"status":"INVALID_ARGUMENT","message":"invalid tool response"}}')
        error = HTTPError('https://example.invalid', 400, 'Bad Request', {}, body)
        with tempfile.TemporaryDirectory() as tmp, patch('harness.vertex.generate', side_effect=error):
            dashboard = Dashboard(Path(tmp))
            dashboard.launch(dict(config={}, provider=MODEL, mode='single', scenario='live'))
            dashboard.worker.join(10)
            failure = dashboard.state()['runs'][0]['summary']['infrastructure_failures'][0]
            self.assertEqual(failure['evidence'], {'http_status': 400, 'status': 'INVALID_ARGUMENT',
                                                   'message': 'invalid tool response'})
