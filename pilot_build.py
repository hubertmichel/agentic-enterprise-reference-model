"""Prepare and verify a local pull request draft through the AERM Control Plane."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_control_plane import ROOT, lab_control
from pilot_evidence import execute_pilot
from validate import dt


def build_pilot():
    bundle = json.loads((ROOT / 'examples/build-executed.json').read_text(encoding='utf-8'))
    action = next(item for item in bundle['objects'] if item['kind'] == 'Action')
    action['spec']['status'] = 'proposed'
    bundle['objects'] = [
        item for item in bundle['objects']
        if item['kind'] not in ('Action', 'Evidence', 'LearningEvent')
        and (item['kind'] != 'KnowledgeAsset' or item['spec']['status'] == 'approved')
    ]

    with TemporaryDirectory() as directory:
        draft_path = Path(directory) / 'pull-request-draft.json'

        def prepare_draft(parameters):
            draft = {
                'target': parameters['target'],
                'title': 'Fix the staging configuration',
                'state': 'draft',
                'publication': 'local',
            }
            with draft_path.open('x', encoding='utf-8') as file:
                json.dump(draft, file)
            return draft

        def verify_draft(parameters, result):
            observed = json.loads(draft_path.read_text(encoding='utf-8'))
            return (
                observed == result
                and observed['target'] == parameters['target']
                and bool(observed['title'])
                and observed['state'] == 'draft'
                and observed['publication'] == 'local'
            )

        handlers = {
            ('create-pr', 1): {
                'cost': 10, 'duration': 30, 'currency': 'EUR',
                'targets': lambda parameters: [parameters['target']],
                'execute': prepare_draft,
                'verify': verify_draft,
            },
        }
        control, tokens = lab_control(
            Path(directory) / 'build.db', bundle, principal='demo-principal-build',
            permission='repo.pr.create', owner='ops-owner', handlers=handlers,
            now=dt(action['spec']['requestedAt']).timestamp() + 30,
        )
        return execute_pilot(
            control, tokens, bundle, action, domain='build',
            execution_detail='Local pull request draft created',
            verification_detail='Local draft reread and verified',
        )


if __name__ == '__main__':
    print(json.dumps(build_pilot(), ensure_ascii=False, indent=2))
