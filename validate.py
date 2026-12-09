"""Offline structural and consistency checks. Never an authorization engine."""
import argparse, hashlib, json, sys
from pathlib import Path
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
ROOT=Path(__file__).resolve().parent
SCHEMAS={s['$id']:s for p in (ROOT/'schemas').glob('*.json') if (s:=json.loads(p.read_text()))}
REGISTRY=Registry().with_resources((i,Resource.from_contents(s)) for i,s in SCHEMAS.items())
BUNDLE=next(s for i,s in SCHEMAS.items() if i.endswith('/bundle.schema.json'))
def digest(a):
    payload={**a['metadata'],'spec':{k:v for k,v in a['spec'].items() if k not in ('digest','status')}}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def key(ref): return ref['id'],ref['version']
def dt(s): return datetime.fromisoformat(s.replace('Z','+00:00'))
def validate(bundle):
    errors=[]
    for s in SCHEMAS.values(): Draft202012Validator.check_schema(s)
    for e in Draft202012Validator(BUNDLE,registry=REGISTRY,format_checker=FormatChecker()).iter_errors(bundle):
        # Include matching object's specific error rather than huge oneOf output.
        if e.validator=='oneOf' and isinstance(e.instance,dict):
            specific=next((s for s in SCHEMAS.values() if s.get('title')==e.instance.get('kind')),None)
            if specific:
                errors.extend(f'{e.json_path}{x.json_path[1:]}: {x.message}' for x in Draft202012Validator(specific,format_checker=FormatChecker()).iter_errors(e.instance)); continue
        errors.append(f'{e.json_path}: {e.message}')
    if errors: return errors
    index={}; bykind={}
    for o in bundle['objects']:
        k=key(o['metadata']); bykind.setdefault(o['kind'],[]).append(o)
        if k in index: errors.append(f'{k}: duplicate identity/version')
        index[k]=o
    def get(ref,kind):
        o=index.get(key(ref))
        if not o or o['kind']!=kind: errors.append(f'{key(ref)}: missing reference of kind {kind}'); return None
        return o['spec']
    for o in bundle['objects']:
        s=o['spec']; k=o['kind']; ident=o['metadata']['id']
        def check(cond,msg):
            if not cond: errors.append(f'{ident}: {msg}')
        if k=='Delegation':
            get(s['intent'],'Intent'); get(s['agent'],'Agent')
            for r in s['allowedCapabilities']+s['deniedCapabilities']: get(r,'Capability')
            for r in s['policies']: get(r,'Policy')
            check(not(set(map(key,s['allowedCapabilities'])) & set(map(key,s['deniedCapabilities']))),'capability both allowed and denied')
            check(dt(s['validFrom'])<dt(s['validUntil']),'invalid validity interval')
        elif k=='Policy':
            for r in s['capabilities']: get(r,'Capability')
        elif k=='KnowledgeAsset' and s['status']=='approved':
            check(dt(s['reviewedAt'])<dt(s['validUntil']),'knowledge review after expiration')
        elif k=='Context':
            get(s['intent'],'Intent')
            for r in s['knowledgeAssets']:
                x=get(r,'KnowledgeAsset')
                if x: check(x['status']=='approved' and dt(x['reviewedAt'])<=dt(s['observedAt'])<dt(x['validUntil']),'context contains non-approved or stale knowledge')
        elif k=='Capability':
            try: Draft202012Validator.check_schema(s['inputSchema'])
            except Exception: check(False,'invalid capability input schema')
        elif k=='Evidence':
            a=get(s['action'],'Action')
            allowed={'authorization':{'allow','deny'},'human-approval':{'approved','rejected'},'execution':{'succeeded','failed'},'verification':{'succeeded','failed'}}
            check(s['result'] in allowed[s['kind']],'evidence result incompatible with kind')
            if a:
                check(a['digest']==s['actionDigest'],'evidence digest mismatch')
                check(dt(s['recordedAt'])>=dt(a['requestedAt']),'evidence predates action')
        elif k=='LearningEvent':
            get(s['action'],'Action'); asset=get(s['candidateKnowledge'],'KnowledgeAsset')
            for r in s['evidence']:
                e=get(r,'Evidence')
                if e: check(e['action']==s['action'],'unrelated learning evidence')
            if asset and s['status']=='proposed': check(asset['status']=='candidate','proposed learning must target candidate knowledge')
        elif k=='Action':
            a=get(s['agent'],'Agent'); d=get(s['delegation'],'Delegation'); c=get(s['capability'],'Capability'); ctx=get(s['context'],'Context'); get(s['intent'],'Intent')
            check(s['digest']==digest(o),'action digest mismatch')
            if a: check(a['status']=='active','inactive agent')
            if ctx: check(ctx['intent']==s['intent'] and dt(ctx['observedAt'])<=dt(s['requestedAt']),'context mismatch or future observation')
            if not (a and d and c): continue
            t=dt(s['requestedAt']); level=int(s['requestedLevel'][1]); cap=key(s['capability'])
            check(d['intent']==s['intent'] and d['agent']==s['agent'],'delegation binding mismatch')
            check(d['status']=='active' and dt(d['validFrom'])<=t<dt(d['validUntil']),'inactive or expired delegation')
            check(s['environment']==d['scope']['environment'] and set(s['resources'])<=set(d['scope']['resources']),'out of scope')
            check(s['environment'] in c['environments'],'capability environment prohibited')
            check(cap in set(map(key,d['allowedCapabilities'])) and cap not in set(map(key,d['deniedCapabilities'])),'capability not delegated')
            check(len(s['resources'])<=d['budgets']['maxAffectedResources'],'resource budget exceeded')
            check(level<=int(d['maximumLevel'][1]),'delegation autonomy ceiling exceeded')
            check(s['status']!='executed' or c['effect']=='read' or level>=3,'write below A3')
            try:
                Draft202012Validator(c['inputSchema'],registry=Registry(),format_checker=FormatChecker()).validate(s['parameters'])
            except Exception: check(False,'capability parameters invalid or schema reference unresolved')
            approval=level==3 or s['environment'] in d['approval']['requiredEnvironments'] or c['reversibility']=='irreversible' or c['risk'] in ('high','critical')
            for r in d['policies']:
                pol=get(r,'Policy')
                if not pol: continue
                check(pol['status']=='active','inactive policy')
                if s['environment'] not in pol['environments'] or (pol['capabilities'] and s['capability'] not in pol['capabilities']): continue
                check(pol['effect']!='deny','denied by declared policy')
                if pol['effect']=='cap-autonomy': check(level<=int(pol['maximumLevel'][1]),'policy autonomy ceiling exceeded')
                if pol['effect']=='require-approval': approval=True
            if s['status']=='executed':
                ev=[x['spec'] for x in bykind.get('Evidence',[]) if x['spec']['action']==o['metadata'] and x['spec']['actionDigest']==s['digest']]
                by={k:[e for e in ev if e['kind']==k] for k in ('authorization','human-approval','execution','verification')}
                check(all(len(by[k])==1 for k in ('authorization','execution','verification')),'executed action requires one authorization, execution and verification record')
                if all(len(by[k])==1 for k in ('authorization','execution','verification')):
                    au,ex,ve=(by[k][0] for k in ('authorization','execution','verification'))
                    check(au['result']=='allow','execution without allow evidence')
                    check(dt(au['recordedAt'])<=dt(ex['recordedAt'])<dt(ve['recordedAt']),'evidence chronology invalid')
                    check(ve['actorId']==d['verification']['verifierId'] and ve['actorId'] not in (ex['actorId'],s['agent']['id']),'verifier not independent by declared IDs')
                    check(au['actorId'] not in (ex['actorId'],s['agent']['id']),'authorizer not independent by declared IDs')
                    if approval:
                        h=by['human-approval']; check(len(h)==1 and h[0]['result']=='approved' and h[0]['actorId']==d['owner'] and dt(h[0]['recordedAt'])<=dt(au['recordedAt']),'required owner approval missing or late')
    return errors
def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('bundle',type=Path); args=parser.parse_args()
    try: errors=validate(json.loads(args.bundle.read_text()))
    except (ValueError,OSError) as exc: errors=[str(exc)]
    print('\n'.join(errors) if errors else 'VALID — structural/declared consistency only; no authorization issued.')
    return bool(errors)
if __name__=='__main__': sys.exit(main())
