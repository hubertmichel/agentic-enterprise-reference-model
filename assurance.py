"""Summarize declared outcomes and evidence intervals in local AERM bundles."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from validate import dt, key, validate


FAILURE_RESULTS = {'deny', 'rejected', 'failed'}
ACTION_OUTCOMES = ('passed', 'failed', 'pending')


def assess_action(action, evidence):
    results = defaultdict(list)
    for spec in evidence:
        results[spec['kind']].append(spec)

    negative_records = [
        {'kind': spec['kind'], 'result': spec['result']}
        for spec in evidence if spec['result'] in FAILURE_RESULTS
    ]
    executed = action['spec']['status'] == 'executed'
    status = 'passed' if executed else 'pending'
    if negative_records:
        status = 'failed'
    intervals = {}
    if executed:
        authorization, execution, verification = (
            dt(results[kind][0]['recordedAt'])
            for kind in ('authorization', 'execution', 'verification')
        )
        intervals = {
            'authorization_to_execution': (execution - authorization).total_seconds(),
            'execution_to_verification': (verification - execution).total_seconds(),
        }

    return {
        'action': action['metadata'],
        'declared_status': action['spec']['status'],
        'status': status,
        'evidence_counts': {kind: len(records) for kind, records in results.items()},
        'negative_records': negative_records,
        'record_intervals_seconds': intervals,
    }


def summarize(actions, errors):
    counts = Counter(action['status'] for action in actions)
    if errors:
        status = 'invalid'
    elif counts['failed']:
        status = 'failed'
    elif not actions or counts['pending']:
        status = 'pending'
    else:
        status = 'passed'
    return {
        'status': status,
        'action_counts': {outcome: counts[outcome] for outcome in ACTION_OUTCOMES},
        'actions': actions,
        'errors': errors,
    }


def assess(bundle):
    errors = validate(bundle)
    if errors:
        return summarize([], errors)

    evidence_by_action = defaultdict(list)
    for item in bundle['objects']:
        if item['kind'] == 'Evidence':
            evidence_by_action[key(item['spec']['action'])].append(item['spec'])
    actions = [
        assess_action(item, evidence_by_action[key(item['metadata'])])
        for item in bundle['objects'] if item['kind'] == 'Action'
    ]
    return summarize(actions, [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundles', nargs='+', type=Path)
    args = parser.parse_args()
    reports = []
    for path in args.bundles:
        try:
            report = assess(json.loads(path.read_text(encoding='utf-8')))
        except (OSError, ValueError) as error:
            report = summarize([], [str(error)])
        reports.append({'file': str(path), **report})

    print(json.dumps({'bundles': reports}, ensure_ascii=False, indent=2))
    return any(report['status'] != 'passed' for report in reports)


if __name__ == '__main__':
    sys.exit(main())
