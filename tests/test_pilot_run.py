import unittest

from pilot_run import run_pilot
from validate import digest, validate


class RunPilotTests(unittest.TestCase):
    def test_pilot_exports_executed_action_with_runtime_evidence(self):
        bundle = run_pilot()
        action = next(item for item in bundle['objects'] if item['kind'] == 'Action')
        records = [item['spec'] for item in bundle['objects'] if item['kind'] == 'Evidence']

        self.assertEqual(validate(bundle), [])
        self.assertEqual(action['spec']['status'], 'executed')
        self.assertEqual(action['spec']['requestedLevel'], 'A3')
        self.assertEqual(
            [(record['kind'], record['result']) for record in records],
            [
                ('human-approval', 'approved'),
                ('authorization', 'allow'),
                ('execution', 'succeeded'),
                ('verification', 'succeeded'),
            ],
        )
        for record in records:
            self.assertEqual(record['action'], action['metadata'])
            self.assertEqual(record['actionDigest'], digest(action))
