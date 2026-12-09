import copy,json,unittest
from pathlib import Path
from validate import validate,digest,SCHEMAS
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
class Contracts(unittest.TestCase):
    def setUp(self):self.b=json.loads((ROOT/'examples/run-executed.json').read_text())
    def obj(self,kind):return next(o for o in self.b['objects'] if o['kind']==kind)
    def spec(self,kind):return self.obj(kind)['spec']
    def invalid(self,fragment):self.assertTrue(any(fragment in e for e in validate(self.b)),validate(self.b))
    def rehash(self):
        a=self.obj('Action');a['spec']['digest']=digest(a)
        for o in self.b['objects']:
            if o['kind']=='Evidence':o['spec']['actionDigest']=a['spec']['digest']
    def test_schemas(self):
        for s in SCHEMAS.values():Draft202012Validator.check_schema(s)
    def test_all_examples(self):
        for p in (ROOT/'examples').glob('*.json'):
            with self.subTest(p=p):self.assertEqual([],validate(json.loads(p.read_text())))
    def test_extra_field(self):self.spec('Action')['untrusted']=True;self.invalid('Additional properties')
    def test_missing_owner(self):del self.spec('Delegation')['owner'];self.invalid('owner')
    def test_duplicate_identity(self):self.b['objects'].append(copy.deepcopy(self.obj('Agent')));self.invalid('duplicate identity')
    def test_unknown_reference(self):self.spec('Action')['agent']['version']=999;self.invalid('missing reference')
    def test_expired_delegation(self):self.spec('Delegation')['validUntil']='2026-12-09T12:00:30Z';self.invalid('expired delegation')
    def test_revoked_delegation(self):self.spec('Delegation')['status']='revoked';self.invalid('inactive or expired')
    def test_scope(self):self.spec('Action')['resources']=['other'];self.rehash();self.invalid('out of scope')
    def test_ceiling(self):self.spec('Action')['requestedLevel']='A5';self.rehash();self.invalid('autonomy ceiling exceeded')
    def test_deny(self):self.spec('Policy')['effect']='deny';self.invalid('denied by declared policy')
    def test_nonapproved_knowledge(self):self.spec('KnowledgeAsset')['status']='candidate';self.invalid('non-approved')
    def test_stale_knowledge(self):self.spec('KnowledgeAsset')['validUntil']='2026-12-09T12:00:00Z';self.invalid('stale knowledge')
    def test_tampering(self):self.spec('Action')['parameters']['instance']='other';self.invalid('digest mismatch')
    def test_parameters(self):self.spec('Action')['parameters']['instance']='other';self.rehash();self.invalid('parameters invalid')
    def test_proof_digest(self):self.spec('Evidence')['actionDigest']='0'*64;self.invalid('evidence digest mismatch')
    def test_missing_execution_proof(self):self.b['objects']=[o for o in self.b['objects'] if not(o['kind']=='Evidence' and o['spec']['kind']=='execution')];self.invalid('requires one authorization')
    def test_same_verifier(self):next(o for o in self.b['objects'] if o['kind']=='Evidence' and o['spec']['kind']=='verification')['spec']['actorId']='executor';self.invalid('verifier not independent')
    def test_write_a2(self):self.spec('Action')['requestedLevel']='A2';self.rehash();self.invalid('write below A3')
    def test_a3_approval(self):self.spec('Action')['requestedLevel']='A3';self.rehash();self.invalid('required owner approval')
    def test_inactive_agent(self):self.spec('Agent')['status']='suspended';self.invalid('inactive agent')
    def test_result_type(self):self.spec('Evidence')['result']='succeeded';self.invalid('result incompatible')
    def test_evidence_chronology(self):next(o for o in self.b['objects'] if o['kind']=='Evidence' and o['spec']['kind']=='verification')['spec']['recordedAt']='2026-12-09T12:01:01Z';self.invalid('chronology invalid')
if __name__=='__main__':unittest.main()
