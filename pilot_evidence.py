"""Shared Control Plane sequence and evidence export for the local AERM pilots."""
from datetime import datetime, timezone
from itertools import count

from validate import key, validate


def execute_pilot(control, tokens, bundle, action, *, domain, execution_detail, verification_detail):
    delegation = next(
        entry['spec'] for entry in bundle['objects']
        if entry['kind'] == 'Delegation' and entry['metadata'] == action['spec']['delegation']
    )
    # Advance the scenario clock so each observation has a distinct timestamp.
    ticks = count(int(control.clock()))
    control.clock = lambda: next(ticks)

    if control.decide(tokens['agent'], action)['decision'] != 'REQUIRE_APPROVAL':
        raise RuntimeError('The pilot action should require owner approval')
    if not control.approve(tokens['owner'], action):
        raise RuntimeError('The pilot owner approval was refused')
    approved_at = control.clock()

    decision = control.decide(tokens['agent'], action)
    if decision['decision'] != 'ALLOW':
        raise RuntimeError('The approved pilot action was refused')
    authorized_at = control.clock()

    handler = control.handlers[key(action['spec']['capability'])]
    verify = handler['verify']
    execution_observed_at = None

    def observe_verification(parameters, result):
        nonlocal execution_observed_at
        execution_observed_at = control.clock()
        return verify(parameters, result)

    handler['verify'] = observe_verification
    try:
        outcome = control.execute(tokens['agent'], action, decision['permit'])
    finally:
        handler['verify'] = verify
    if outcome['status'] != 'VERIFIED' or execution_observed_at is None:
        raise RuntimeError('The simulated action failed verification')
    verified_at = control.clock()

    replay = control.execute(tokens['agent'], action, decision['permit'])
    if replay['status'] != 'DENIED' or not control.verify_audit():
        raise RuntimeError('The pilot replay or audit check failed')
    receipt_sequence = outcome['evidence']['seq']

    action['spec']['status'] = 'executed'
    bundle['objects'].append(action)
    observed_events = (
        ('human-approval', delegation['owner'], approved_at, 'approved', 'Owner approved the simulated action'),
        ('authorization', 'control-plane', authorized_at, 'allow', 'Control Plane issued a one-time permit'),
        (
            'execution', f'{domain}-executor', execution_observed_at, 'succeeded',
            f'{execution_detail}, audit sequence {receipt_sequence}',
        ),
        (
            'verification', delegation['verification']['verifierId'], verified_at, 'succeeded',
            f'{verification_detail}, audit sequence {receipt_sequence}',
        ),
    )
    for kind, actor, observed_at, result, details in observed_events:
        bundle['objects'].append({
            'apiVersion': bundle['apiVersion'],
            'kind': 'Evidence',
            'metadata': {'id': f'{domain}-{kind}', 'version': 1},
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
        raise RuntimeError('Invalid pilot evidence bundle:\n' + '\n'.join(errors))
    return bundle
