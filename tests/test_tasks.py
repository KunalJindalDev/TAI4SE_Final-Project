import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from harness.core import ROOT
from harness.tasks import check_execution, load, seal


class TaskContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.task = self.root / 'candidate'
        shutil.copytree(ROOT / 'tasks/example_positive_total', self.task)

    def test_example_and_hash_changes(self):
        manifest, _, _, _ = load(self.task)
        self.assertFalse(manifest['benchmark'])
        (self.task / 'starter.py').write_text("raise RuntimeError('must not execute on host')")
        with self.assertRaisesRegex(ValueError, 'content changed'):
            load(self.task)
        seal(self.task)
        load(self.task)  # Validation does not import candidate code.

    def test_nonconflict_symlink_and_invalid_cases_rejected(self):
        normal = (self.task / 'normal.json').read_text()
        (self.task / 'conflicting.json').write_text(normal)
        with self.assertRaisesRegex(ValueError, 'disagree'):
            seal(self.task)
        (self.task / 'normal.json').unlink()
        (self.task / 'normal.json').symlink_to(ROOT / 'tasks/example_positive_total/normal.json')
        with self.assertRaisesRegex(ValueError, 'regular file'):
            load(self.task)

    def test_infrastructure_error_is_preserved(self):
        with patch('harness.sandbox.shutil.which', return_value=None):
            evidence, summary = check_execution(self.task, self.root / 'runs')
        self.assertEqual(summary['status'], 'infrastructure_failure')
        self.assertTrue((evidence / 'artifacts.sha256.json').exists())
        self.assertEqual(summary['results'], [])

    @unittest.skipUnless(os.getenv('HARNESS_TEST_SANDBOX') == '1', 'requires real isolation')
    def test_reference_and_starter_inside_isolation(self):
        _, summary = check_execution(self.task, self.root / 'runs')
        self.assertEqual(summary['status'], 'candidate_checks_passed', summary)
        self.assertEqual(len(summary['results']), 16)
        self.assertTrue(all(r['execution']['resource_evidence'] for r in summary['results']))
