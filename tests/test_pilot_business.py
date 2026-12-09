import unittest

from pilot_business import business_pilot
from validate import digest, validate


class BusinessPilotTests(unittest.TestCase):
    def test_customer_reply_exports_evidence_bound_to_the_executed_action(self):
        bundle = business_pilot()
        action = next(item for item in bundle['objects'] if item['kind'] == 'Action')
        evidence = {
            item['spec']['kind']: item['spec']
            for item in bundle['objects'] if item['kind'] == 'Evidence'
        }

        self.assertEqual(validate(bundle), [])
        self.assertEqual(action['spec']['status'], 'executed')
        self.assertEqual(action['spec']['requestedLevel'], 'A3')
        self.assertEqual(action['spec']['parameters'], {'target': 'customer-case-01'})
        self.assertEqual(
            {kind: record['result'] for kind, record in evidence.items()},
            {
                'human-approval': 'approved',
                'authorization': 'allow',
                'execution': 'succeeded',
                'verification': 'succeeded',
            },
        )
        self.assertEqual(evidence['execution']['actorId'], 'business-executor')
        self.assertIn('Local customer reply draft created', evidence['execution']['details'])
        for record in evidence.values():
            self.assertEqual(record['action'], action['metadata'])
            self.assertEqual(record['actionDigest'], digest(action))
