"""Export an AERM evidence bundle from a single simulated RUN execution."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_control_plane import fixture
from pilot_evidence import execute_pilot
from validate import digest


def run_pilot():
    with TemporaryDirectory() as directory:
        control, tokens, bundle, action, state = fixture(Path(directory) / 'run.db')
        delegation = next(
            entry['spec'] for entry in bundle['objects']
            if entry['kind'] == 'Delegation' and entry['metadata'] == action['spec']['delegation']
        )
        delegation['verification']['criteria'] = ['health-check-passed']
        control.install_registry(tokens['admin'], bundle)
        action['spec']['requestedLevel'] = 'A3'
        action['spec']['digest'] = digest(action)
        evidence = execute_pilot(
            control, tokens, bundle, action, domain='run',
            execution_detail='Simulated restart',
            verification_detail='Simulated health check passed',
        )
        if state['calls'] != 1:
            raise RuntimeError('The RUN action should execute exactly once')
        return evidence


if __name__ == '__main__':
    print(json.dumps(run_pilot(), ensure_ascii=False, indent=2))
