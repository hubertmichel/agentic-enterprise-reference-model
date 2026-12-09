"""Prepare and verify a local pull request draft through the AERM Control Plane."""
import json

from pilot_draft import draft_pilot


def build_pilot():
    return draft_pilot(
        'build', 'pull-request-draft.json',
        {'title': 'Fix the staging configuration'},
        execution_detail='Local pull request draft created',
        verification_detail='Local draft reread and verified',
    )


if __name__ == '__main__':
    print(json.dumps(build_pilot(), ensure_ascii=False, indent=2))
