"""Prepare and review local AERM learning candidates linked to execution evidence."""
import argparse
import hashlib
import json
from copy import deepcopy
from pathlib import Path

from assurance import assess
from control_plane import sha
from validate import dt, validate


def learning_source(bundle):
    report = assess(bundle)
    if report['status'] != 'passed' or len(report['actions']) != 1:
        raise ValueError('Learning requires one executed action with successful evidence')

    action = next(item for item in bundle['objects'] if item['kind'] == 'Action')
    delegation = next(
        item['spec'] for item in bundle['objects']
        if item['kind'] == 'Delegation' and item['metadata'] == action['spec']['delegation']
    )
    evidence = [item for item in bundle['objects'] if item['kind'] == 'Evidence']
    return action, delegation, evidence


def check_bundle(bundle):
    errors = validate(bundle)
    if errors:
        raise ValueError('\n'.join(errors))


def propose_learning(bundle, *, content, title, summary, valid_until):
    proposal = deepcopy(bundle)
    action, delegation, evidence = learning_source(proposal)
    if any(item['kind'] == 'LearningEvent' for item in proposal['objects']):
        raise ValueError('This dossier already contains a learning event')

    source_digest = sha({'action': action, 'evidence': evidence})
    ref = {'id': f'knowledge-{source_digest[:32]}', 'version': 1}
    proposal['objects'].extend((
        {
            'apiVersion': proposal['apiVersion'],
            'kind': 'KnowledgeAsset',
            'metadata': ref,
            'spec': {
                'owner': delegation['owner'],
                'title': title,
                'status': 'candidate',
                'classification': 'internal',
                'source': f'urn:aerm:evidence:sha256:{source_digest}',
                'contentDigest': hashlib.sha256(content).hexdigest(),
                'validUntil': valid_until,
            },
        },
        {
            'apiVersion': proposal['apiVersion'],
            'kind': 'LearningEvent',
            'metadata': {'id': f'learning-{source_digest[:32]}', 'version': 1},
            'spec': {
                'owner': delegation['owner'],
                'action': action['metadata'],
                'evidence': [item['metadata'] for item in evidence],
                'candidateKnowledge': ref,
                'status': 'proposed',
                'summary': summary,
            },
        },
    ))
    check_bundle(proposal)
    if dt(valid_until) <= max(dt(item['spec']['recordedAt']) for item in evidence):
        raise ValueError('Knowledge must remain valid after the source evidence')
    return proposal


def approve_learning(bundle, *, content, reviewer, reviewed_at):
    approved = deepcopy(bundle)
    action, delegation, evidence = learning_source(approved)
    events = [item['spec'] for item in approved['objects'] if item['kind'] == 'LearningEvent']
    if len(events) != 1 or events[0]['status'] != 'proposed':
        raise ValueError('Expected one proposed learning event')
    event = events[0]
    asset = next(
        item['spec'] for item in approved['objects']
        if item['kind'] == 'KnowledgeAsset' and item['metadata'] == event['candidateKnowledge']
    )
    source = sha({'action': action, 'evidence': evidence})
    if (
        event['owner'] != delegation['owner']
        or asset['owner'] != delegation['owner']
        or event['action'] != action['metadata']
        or event['evidence'] != [item['metadata'] for item in evidence]
        or asset['source'] != f'urn:aerm:evidence:sha256:{source}'
        or asset['status'] != 'candidate'
    ):
        raise ValueError('The learning candidate does not match the source evidence')
    if asset['contentDigest'] != hashlib.sha256(content).hexdigest():
        raise ValueError('The reviewed content does not match the candidate')

    agent = next(
        item for item in approved['objects']
        if item['kind'] == 'Agent' and item['metadata'] == action['spec']['agent']
    )
    conflicted = {
        delegation['owner'], agent['metadata']['id'], agent['spec']['principalId'],
        *(item['spec']['actorId'] for item in evidence if item['spec']['kind'] == 'execution'),
    }
    if reviewer in conflicted:
        raise ValueError('The knowledge reviewer must be independent of the owner, agent and executor')

    asset.update(status='approved', reviewer=reviewer, reviewedAt=reviewed_at)
    event['status'] = 'reviewed'
    check_bundle(approved)
    if dt(reviewed_at) < max(dt(item['spec']['recordedAt']) for item in evidence):
        raise ValueError('The review must follow the source evidence')
    return approved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    propose = commands.add_parser('propose')
    approve = commands.add_parser('approve')
    for command in (propose, approve):
        command.add_argument('bundle', type=Path)
        command.add_argument('--content', required=True, type=Path)
    propose.add_argument('--title', required=True)
    propose.add_argument('--summary', required=True)
    propose.add_argument('--valid-until', required=True)
    approve.add_argument('--reviewer', required=True)
    approve.add_argument('--reviewed-at', required=True)

    args = parser.parse_args()
    try:
        bundle = json.loads(args.bundle.read_text(encoding='utf-8'))
        content = args.content.read_bytes()
        if args.command == 'propose':
            result = propose_learning(
                bundle, content=content, title=args.title,
                summary=args.summary, valid_until=args.valid_until,
            )
        else:
            result = approve_learning(
                bundle, content=content, reviewer=args.reviewer, reviewed_at=args.reviewed_at,
            )
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
