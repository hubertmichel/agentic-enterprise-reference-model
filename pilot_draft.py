"""Run a local draft scenario through the AERM Control Plane."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_control_plane import ROOT, lab_control
from pilot_evidence import execute_pilot
from validate import dt, key


def draft_pilot(domain, filename, content, *, execution_detail, verification_detail):
    scenario = ROOT / 'examples' / f'{domain}-executed.json'
    bundle = json.loads(scenario.read_text(encoding='utf-8'))
    action = next(item for item in bundle['objects'] if item['kind'] == 'Action')
    action['spec']['status'] = 'proposed'
    bundle['objects'] = [
        item for item in bundle['objects']
        if item['kind'] not in ('Action', 'Evidence', 'LearningEvent')
        and (item['kind'] != 'KnowledgeAsset' or item['spec']['status'] == 'approved')
    ]

    registry = {key(item['metadata']): item['spec'] for item in bundle['objects']}
    agent = registry[key(action['spec']['agent'])]
    delegation = registry[key(action['spec']['delegation'])]
    capability_key = key(action['spec']['capability'])
    capability = registry[capability_key]

    with TemporaryDirectory() as directory:
        draft_path = Path(directory) / filename

        def expected_draft(parameters):
            return {
                **content,
                'target': parameters['target'],
                'state': 'draft',
                'publication': 'local',
            }

        def prepare_draft(parameters):
            draft = expected_draft(parameters)
            with draft_path.open('x', encoding='utf-8') as file:
                json.dump(draft, file, ensure_ascii=False)
            return draft

        def verify_draft(parameters, result):
            observed = json.loads(draft_path.read_text(encoding='utf-8'))
            return observed == result == expected_draft(parameters)

        handlers = {
            capability_key: {
                'cost': 10, 'duration': 30, 'currency': 'EUR',
                'targets': lambda parameters: [parameters['target']],
                'execute': prepare_draft,
                'verify': verify_draft,
            },
        }
        control, tokens = lab_control(
            Path(directory) / f'{domain}.db', bundle, principal=agent['principalId'],
            permission=capability['requiredPermission'], owner=delegation['owner'], handlers=handlers,
            now=dt(action['spec']['requestedAt']).timestamp() + 30,
        )
        return execute_pilot(
            control, tokens, bundle, action, domain=domain,
            execution_detail=execution_detail, verification_detail=verification_detail,
        )
