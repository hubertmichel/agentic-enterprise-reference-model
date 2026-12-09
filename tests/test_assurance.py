import json
import unittest
from pathlib import Path

from assurance import assess


EXAMPLES = Path(__file__).parents[1] / 'examples'


def example(name):
    return json.loads((EXAMPLES / f'{name}.json').read_text(encoding='utf-8'))


class AssuranceTests(unittest.TestCase):
    def test_completed_action_reports_declared_record_intervals(self):
        report = assess(example('run-executed'))
        self.assertEqual(report['status'], 'passed')
        self.assertEqual(report['action_counts'], {'passed': 1, 'failed': 0, 'pending': 0})
        action = report['actions'][0]
        self.assertEqual(action['evidence_counts']['verification'], 1)
        self.assertEqual(
            action['record_intervals_seconds'],
            {'authorization_to_execution': 1.0, 'execution_to_verification': 120.0},
        )

    def test_proposed_action_has_no_completed_intervals(self):
        report = assess(example('run-proposed'))
        self.assertEqual(report['status'], 'pending')
        self.assertEqual(report['actions'][0]['record_intervals_seconds'], {})

    def test_valid_bundle_can_report_failed_verification(self):
        bundle = example('run-executed')
        verification = next(
            item['spec'] for item in bundle['objects']
            if item['kind'] == 'Evidence' and item['spec']['kind'] == 'verification'
        )
        verification['result'] = 'failed'
        report = assess(bundle)
        self.assertEqual(report['status'], 'failed')
        self.assertEqual(report['errors'], [])
        self.assertEqual(
            report['actions'][0]['negative_records'],
            [{'kind': 'verification', 'result': 'failed'}],
        )

    def test_invalid_bundle_preserves_validator_errors(self):
        report = assess({'objects': []})
        self.assertEqual(report['status'], 'invalid')
        self.assertTrue(report['errors'])
        self.assertEqual(report['actions'], [])
