import unittest

from pilot_build import build_pilot
from validate import digest, validate


class BuildPilotTests(unittest.TestCase):
    def test_build_exports_runtime_evidence_for_the_local_draft(self):
        bundle = build_pilot()
        action = next(item for item in bundle['objects'] if item['kind'] == 'Action')
        records = [item['spec'] for item in bundle['objects'] if item['kind'] == 'Evidence']

        self.assertEqual(validate(bundle), [])
        self.assertEqual(action['spec']['status'], 'executed')
        self.assertEqual(action['spec']['parameters'], {'target': 'repo-staging'})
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
        self.assertEqual(records[2]['actorId'], 'build-executor')
        self.assertIn('Local pull request draft created', records[2]['details'])
        self.assertTrue(all(record['actionDigest'] == digest(action) for record in records))
        self.assertFalse(any(item['kind'] == 'LearningEvent' for item in bundle['objects']))
