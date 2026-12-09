import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_control_plane import fixture
from learning import approve_learning, propose_learning
from pilot_run import run_pilot
from validate import digest, dt


CONTENT = b'Verify the workload is healthy after a controlled restart.'


def new_proposal(bundle):
    return propose_learning(
        bundle, content=CONTENT, title='Restart verification',
        summary='Record the verified health check', valid_until='2026-12-10T12:00:00Z',
    )


def learning_asset(bundle):
    event = next(item['spec'] for item in bundle['objects'] if item['kind'] == 'LearningEvent')
    return next(
        item for item in bundle['objects']
        if item['kind'] == 'KnowledgeAsset' and item['metadata'] == event['candidateKnowledge']
    )


class LearningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pilot = run_pilot()

    def test_candidate_cannot_be_used_until_review_then_next_action_executes(self):
        proposal = new_proposal(self.pilot)
        candidate = learning_asset(proposal)
        approved = approve_learning(
            proposal, content=CONTENT, reviewer='knowledge-reviewer',
            reviewed_at='2026-12-09T12:02:30Z',
        )
        asset = learning_asset(approved)
        self.assertEqual(candidate['spec']['status'], 'candidate')
        self.assertEqual(asset['spec']['status'], 'approved')
        event = next(item['spec'] for item in approved['objects'] if item['kind'] == 'LearningEvent')
        self.assertEqual(event['status'], 'reviewed')

        with TemporaryDirectory() as directory:
            control, tokens, registry, action, state = fixture(Path(directory) / 'learning.db')
            clock = dt('2026-12-09T12:03:30Z').timestamp()
            control.clock = lambda: clock
            context = next(item['spec'] for item in registry['objects'] if item['kind'] == 'Context')
            context['knowledgeAssets'].append(asset['metadata'])
            context['observedAt'] = '2026-12-09T12:03:00Z'
            action['metadata']['id'] = 'restart-after-learning'
            action['spec'].update(
                requestedAt='2026-12-09T12:03:00Z', idempotencyKey='restart-after-learning',
            )
            action['spec']['digest'] = digest(action)

            with self.assertRaisesRegex(ValueError, 'non-approved'):
                control.install_registry(tokens['admin'], {
                    **registry, 'objects': [*registry['objects'], candidate],
                })
            control.install_registry(tokens['admin'], {
                **registry, 'objects': [*registry['objects'], asset],
            })
            decision = control.decide(tokens['agent'], action)
            self.assertEqual(decision['decision'], 'ALLOW')
            self.assertEqual(control.execute(tokens['agent'], action, decision['permit'])['status'], 'VERIFIED')
            self.assertEqual(state['calls'], 1)

    def test_approval_rejects_changed_content_and_conflicted_reviewer(self):
        proposal = new_proposal(self.pilot)
        for content, reviewer, error in (
            (b'Updated after proposal', 'knowledge-reviewer', 'content does not match'),
            (CONTENT, 'ops-owner', 'must be independent'),
            (CONTENT, 'run-executor', 'must be independent'),
        ):
            with self.subTest(reviewer=reviewer):
                with self.assertRaisesRegex(ValueError, error):
                    approve_learning(
                        proposal, content=content, reviewer=reviewer,
                        reviewed_at='2026-12-09T12:02:30Z',
                    )

    def test_approval_rejects_review_before_the_execution_evidence(self):
        with self.assertRaisesRegex(ValueError, 'review must follow'):
            approve_learning(
                new_proposal(self.pilot), content=CONTENT, reviewer='knowledge-reviewer',
                reviewed_at='2026-12-09T12:01:00Z',
            )
