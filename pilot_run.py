"""Export an AERM evidence bundle from a single simulated RUN execution."""
import json
from datetime import datetime, timezone
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_control_plane import fixture
from validate import digest, validate


def run_pilot():
    with TemporaryDirectory() as directory:
        control, tokens, bundle, action, state = fixture(Path(directory) / 'run.db')
        delegation = next(
            entry['spec'] for entry in bundle['objects']
            if entry['kind'] == 'Delegation' and entry['metadata'] == action['spec']['delegation']
        )
        delegation['verification']['criteria'] = ['health-check-passed']
        control.install_registry(tokens['admin'], bundle)
        # Advance the scenario clock so each observation has a distinct timestamp.
        ticks = count(int(control.clock()))
        control.clock = lambda: next(ticks)

        action['spec']['requestedLevel'] = 'A3'
        action['spec']['digest'] = digest(action)
        if control.decide(tokens['agent'], action)['decision'] != 'REQUIRE_APPROVAL':
            raise RuntimeError('The RUN action should require owner approval')
        if not control.approve(tokens['owner'], action):
            raise RuntimeError('The RUN owner approval was refused')
        approved_at = control.clock()

        decision = control.decide(tokens['agent'], action)
        if decision['decision'] != 'ALLOW':
            raise RuntimeError('The approved RUN action was refused')
        authorized_at = control.clock()

        handler = control.handlers[('restart-workload', 1)]
        check_health = handler['verify']
        execution_observed_at = None

        def verify_health(parameters, result):
            nonlocal execution_observed_at
            execution_observed_at = control.clock()
            return check_health(parameters, result)

        handler['verify'] = verify_health
        outcome = control.execute(tokens['agent'], action, decision['permit'])
        if outcome['status'] != 'VERIFIED' or execution_observed_at is None:
            raise RuntimeError('The simulated workload failed verification')
        verified_at = control.clock()

        replay = control.execute(tokens['agent'], action, decision['permit'])
        if replay['status'] != 'DENIED' or state['calls'] != 1 or not control.verify_audit():
            raise RuntimeError('The RUN replay or audit check failed')
        receipt_sequence = outcome['evidence']['seq']

    action['spec']['status'] = 'executed'
    bundle['objects'].append(action)
    observed_events = (
        ('human-approval', delegation['owner'], approved_at, 'approved', 'Owner approved simulated restart'),
        ('authorization', 'control-plane', authorized_at, 'allow', 'Control Plane issued a one-time permit'),
        (
            'execution', 'run-executor', execution_observed_at, 'succeeded',
            f'Simulated restart, audit sequence {receipt_sequence}',
        ),
        (
            'verification', delegation['verification']['verifierId'], verified_at, 'succeeded',
            f'Simulated health check passed, audit sequence {receipt_sequence}',
        ),
    )
    for kind, actor, observed_at, result, details in observed_events:
        bundle['objects'].append({
            'apiVersion': bundle['apiVersion'],
            'kind': 'Evidence',
            'metadata': {'id': f'run-{kind}', 'version': 1},
            'spec': {
                'action': action['metadata'],
                'actionDigest': action['spec']['digest'],
                'kind': kind,
                'actorId': actor,
                'recordedAt': datetime.fromtimestamp(observed_at, timezone.utc).isoformat(),
                'result': result,
                'details': details,
            },
        })

    errors = validate(bundle)
    if errors:
        raise RuntimeError('Invalid RUN evidence bundle:\n' + '\n'.join(errors))
    return bundle


if __name__ == '__main__':
    print(json.dumps(run_pilot(), ensure_ascii=False, indent=2))
