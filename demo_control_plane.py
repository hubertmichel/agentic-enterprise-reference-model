"""No cloud calls. The demo uses an isolated simulated workload."""
import hashlib, json, secrets, tempfile
from pathlib import Path
from datetime import datetime, timezone
from control_plane import ControlPlane

ROOT=Path(__file__).parent

def fixture(path):
    b=json.loads((ROOT/'examples/run-proposed.json').read_text()); action=b['objects'].pop()
    t=datetime.fromisoformat('2026-12-09T12:01:30+00:00').timestamp()
    tokens={k:secrets.token_urlsafe(32) for k in ('admin','owner','agent')}
    identities={'admin':{'id':'registry-admin','role':'admin'},'owner':{'id':'ops-owner','role':'human'},'agent':{'id':'demo-principal-sre','role':'agent','permissions':['workload.restart']}}
    creds={hashlib.sha256(tokens[k].encode()).hexdigest():v for k,v in identities.items()}
    state={'calls':0,'healthy':False}
    def run(p): state['calls']+=1; state['healthy']=True; return {'simulated':True}
    h={('restart-workload',1):{'cost':10,'duration':30,'currency':'EUR','targets':lambda p:[p['instance']], 'execute':run,'verify':lambda p,r: state['healthy']}}
    cp=ControlPlane(path,creds,secrets.token_bytes(32),h,clock=lambda:t)
    cp.install_registry(tokens['admin'],b)
    return cp,tokens,b,action,state

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        cp,t,b,a,state=fixture(Path(d)/'control.db')
        decision=cp.decide(t['agent'],a)
        print('PDP:',decision['decision'])
        print('PEP:',cp.execute(t['agent'],a,decision['permit'])['status'])
        print('Replay:',cp.execute(t['agent'],a,decision['permit'])['status'])
        print('Calls:',state['calls'],'Audit valid:',cp.verify_audit())
