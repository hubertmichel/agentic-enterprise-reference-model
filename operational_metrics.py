"""Aggregate local Control Plane audit events into operational measures."""
from collections import Counter


def summarize_events(events):
    counts = Counter()
    decisions = Counter()
    outcomes = Counter()
    timings = {
        stage: {'samples': 0, 'total_ns': 0, 'max_ns': None}
        for stage in ('execution', 'verification')
    }

    for event in events:
        kind = event['event']
        counts[kind] += 1
        if kind == 'decision':
            decisions[event['decision']] += 1
        if kind == 'execution.result':
            outcomes['verified' if event['verified'] else 'escalated'] += 1
            for stage, stats in timings.items():
                duration = event.get(f'{stage}_duration_ns')
                if duration is not None:
                    stats['samples'] += 1
                    stats['total_ns'] += duration
                    stats['max_ns'] = max(stats['max_ns'] or 0, duration)

    return {
        'decisions': {status: decisions[status] for status in ('ALLOW', 'REQUIRE_APPROVAL', 'DENY')},
        'approvals': {'granted': counts['approval.granted'], 'denied': counts['approval.denied']},
        'executions': {
            'reserved': counts['execution.reserved'],
            'denied': counts['execution.denied'],
            'verified': outcomes['verified'],
            'escalated': outcomes['escalated'],
            'without_result': counts['execution.reserved'] - counts['execution.result'],
        },
        'durations': timings,
    }
