"""No cloud calls. The demo uses an isolated simulated workload."""
import argparse
import hashlib, json, secrets, tempfile
from pathlib import Path
from datetime import datetime, timezone
from control_plane import ControlPlane

ROOT=Path(__file__).parent

def lab_control(path, bundle, *, principal, permission, owner, handlers, now):
    tokens = {role: secrets.token_urlsafe(32) for role in ('admin', 'owner', 'agent')}
    identities = {
        'admin': {'id': 'registry-admin', 'role': 'admin'},
        'owner': {'id': owner, 'role': 'human'},
        'agent': {'id': principal, 'role': 'agent', 'permissions': [permission]},
    }
    credentials = {
        hashlib.sha256(tokens[role].encode()).hexdigest(): identity
        for role, identity in identities.items()
    }
    control = ControlPlane(path, credentials, secrets.token_bytes(32), handlers, clock=lambda: now)
    control.install_registry(tokens['admin'], bundle)
    return control, tokens

def fixture(path):
    b=json.loads((ROOT/'examples/run-proposed.json').read_text()); action=b['objects'].pop()
    t=datetime.fromisoformat('2026-12-09T12:01:30+00:00').timestamp()
    state={'calls':0,'healthy':False}
    def run(p): state['calls']+=1; state['healthy']=True; return {'simulated':True}
    h={('restart-workload',1):{'cost':10,'duration':30,'currency':'EUR','targets':lambda p:[p['instance']], 'execute':run,'verify':lambda p,r: state['healthy']}}
    cp, tokens = lab_control(
        path, b, principal='demo-principal-sre', permission='workload.restart',
        owner='ops-owner', handlers=h, now=t,
    )
    return cp,tokens,b,action,state

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metrics', action='store_true', help='emit the audit metrics as JSON')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        cp,t,b,a,state=fixture(Path(d)/'control.db')
        decision=cp.decide(t['agent'],a)
        execution = cp.execute(t['agent'], a, decision['permit'])
        replay = cp.execute(t['agent'], a, decision['permit'])
        if args.metrics:
            print(json.dumps(cp.operational_metrics(), indent=2))
        else:
            print('PDP:', decision['decision'])
            print('PEP:', execution['status'])
            print('Replay:', replay['status'])
            print('Calls:', state['calls'], 'Audit valid:', cp.verify_audit())
