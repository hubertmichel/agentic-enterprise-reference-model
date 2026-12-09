import copy, sqlite3, tempfile, unittest
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from demo_control_plane import fixture
from validate import digest

class ControlPlaneTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.cp,self.t,self.b,self.a,self.state=fixture(Path(self.tmp.name)/'control.db')
    def obj(self,kind): return next(o for o in self.b['objects'] if o['kind']==kind)
    def install(self): self.cp.install_registry(self.t['admin'],self.b)
    def change(self,**fields):
        self.a['spec'].update(fields); self.a['spec']['digest']=digest(self.a)
    def decide(self): return self.cp.decide(self.t['agent'],self.a)
    def execute(self,p): return self.cp.execute(self.t['agent'],self.a,p)
    def test_allow_and_verify(self):
        d=self.decide(); self.assertEqual(d['decision'],'ALLOW'); self.assertEqual(self.execute(d['permit'])['status'],'VERIFIED'); self.assertTrue(self.cp.verify_audit())
    def test_replay(self):
        p=self.decide()['permit']; self.execute(p); self.assertEqual(self.execute(p)['status'],'DENIED'); self.assertEqual(self.state['calls'],1)
    def test_unknown_identity(self): self.assertEqual(self.cp.decide('fake',self.a)['decision'],'DENY')
    def test_human_cannot_execute(self): self.assertEqual(self.cp.decide(self.t['owner'],self.a)['decision'],'DENY')
    def test_agent_cannot_install_policy(self):
        with self.assertRaises(PermissionError): self.cp.install_registry(self.t['agent'],self.b)
    def test_invalid_signature(self): self.assertEqual(self.execute(self.decide()['permit']+'x')['status'],'DENIED'); self.assertEqual(self.state['calls'],0)
    def test_wrong_action(self):
        p=self.decide()['permit']; self.change(idempotencyKey='different'); self.assertEqual(self.execute(p)['status'],'DENIED')
    def test_revocation(self):
        p=self.decide()['permit']; self.obj('Delegation')['spec']['status']='revoked'; self.install(); self.assertEqual(self.execute(p)['status'],'DENIED')
    def test_global_deny(self):
        p=copy.deepcopy(self.obj('Policy')); p['metadata']['id']='global-deny'; p['spec']['effect']='deny'; p['spec'].pop('maximumLevel'); self.b['objects'].append(p); self.install(); self.assertEqual(self.decide()['decision'],'DENY')
    def test_approval_owner(self):
        self.change(requestedLevel='A3'); self.assertEqual(self.decide()['decision'],'REQUIRE_APPROVAL'); self.assertFalse(self.cp.approve(self.t['agent'],self.a)); self.assertTrue(self.cp.approve(self.t['owner'],self.a)); self.assertEqual(self.execute(self.decide()['permit'])['status'],'VERIFIED')
    def test_approval_invalidated(self):
        self.change(requestedLevel='A3'); self.cp.approve(self.t['owner'],self.a); self.install(); self.assertEqual(self.decide()['decision'],'REQUIRE_APPROVAL')
    def test_action_snapshot_used_for_each_evaluation(self):
        self.change(requestedLevel='A3')
        with patch.object(self.cp, '_evaluate', wraps=self.cp._evaluate) as evaluate:
            self.assertTrue(self.cp.approve(self.t['owner'], self.a))
            permit = self.decide()['permit']
            self.assertEqual(self.execute(permit)['status'], 'VERIFIED')
        self.assertEqual(evaluate.call_count, 3)
        for call in evaluate.call_args_list:
            snapshot = call.args[2]
            self.assertEqual(snapshot, self.a)
            self.assertIsNot(snapshot['spec']['parameters'], self.a['spec']['parameters'])
    def test_valid_permit_with_integer_clock(self):
        now = int(self.cp.clock())
        self.cp.clock = lambda: now
        decision = self.decide()
        self.assertEqual(decision['decision'], 'ALLOW')
        self.assertEqual(self.execute(decision['permit'])['status'], 'VERIFIED')
    def test_expired_permit(self):
        p=self.decide()['permit']; now=self.cp.clock(); self.cp.clock=lambda:now+61; self.assertEqual(self.execute(p)['status'],'DENIED')
    def test_current_expiration(self):
        now=self.cp.clock(); self.cp.clock=lambda:now+86400; self.assertEqual(self.decide()['decision'],'DENY')
    def test_stale_context(self):
        now=self.cp.clock(); self.cp.clock=lambda:now+301; self.assertEqual(self.decide()['decision'],'DENY')
    def test_write_a2(self): self.change(requestedLevel='A2'); self.assertEqual(self.decide()['decision'],'DENY')
    def test_budget_cost(self):
        self.obj('Delegation')['spec']['budgets']['maxCostMinorUnits']=1; self.install(); self.assertEqual(self.decide()['decision'],'DENY')
    def test_budget_attempts(self):
        self.execute(self.decide()['permit']); self.change(idempotencyKey='different'); self.assertEqual(self.decide()['decision'],'DENY')
    def test_parallel_reservations(self):
        p1=self.decide()['permit']; a1=copy.deepcopy(self.a); self.change(idempotencyKey='other'); p2=self.decide()['permit']; a2=copy.deepcopy(self.a)
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda x:self.cp.execute(self.t['agent'],*x)['status'],[(a1,p1),(a2,p2)]))
        self.assertCountEqual(result,['VERIFIED','DENIED']); self.assertEqual(self.state['calls'],1)
    def test_verifier_failure(self):
        self.cp.handlers[('restart-workload',1)]['verify']=lambda p,r:False; self.assertEqual(self.execute(self.decide()['permit'])['status'],'ESCALATE')
        self.assertEqual(self.cp.operational_metrics()['executions']['escalated'], 1)
    def test_operational_metrics_count_results_and_measure_callbacks(self):
        permit = self.decide()['permit']
        with patch('control_plane.time.perf_counter_ns', side_effect=(100, 145, 200, 212)):
            self.assertEqual(self.execute(permit)['status'], 'VERIFIED')
        self.assertEqual(self.execute(permit)['status'], 'DENIED')

        report = self.cp.operational_metrics()
        self.assertEqual(report['decisions'], {'ALLOW': 1, 'REQUIRE_APPROVAL': 0, 'DENY': 0})
        self.assertEqual(
            report['executions'],
            {'reserved': 1, 'denied': 1, 'verified': 1, 'escalated': 0, 'without_result': 0},
        )
        self.assertEqual(
            report['durations'],
            {
                'execution': {'samples': 1, 'total_ns': 45, 'max_ns': 45},
                'verification': {'samples': 1, 'total_ns': 12, 'max_ns': 12},
            },
        )
    def test_metrics_keep_legacy_counts_and_show_reservations_without_result(self):
        with self.cp.tx() as c:
            self.cp._audit(c, 'execution.reserved', permit_id='legacy-permit')
            self.cp._audit(c, 'execution.result', execution='SUCCEEDED', verified=True)
            self.cp._audit(c, 'execution.reserved', permit_id='pending-permit')
        report = self.cp.operational_metrics()
        self.assertEqual(report['executions']['verified'], 1)
        self.assertEqual(report['executions']['without_result'], 1)
        self.assertEqual(
            report['durations']['execution'],
            {'samples': 0, 'total_ns': 0, 'max_ns': None},
        )
    def test_unserializable_result_is_escalated_and_audited(self):
        handler = self.cp.handlers[('restart-workload', 1)]
        simulate = handler['execute']

        def execute_with_unserializable_result(parameters):
            simulate(parameters)
            return object()

        with patch.dict(handler, execute=execute_with_unserializable_result):
            permit = self.decide()['permit']
            result = self.execute(permit)

        self.assertEqual(result['status'], 'ESCALATE')
        self.assertEqual(result['execution'], 'SUCCEEDED')
        with self.cp.tx() as c:
            row = c.execute(
                'SELECT body FROM audit WHERE seq = ?', (result['evidence']['seq'],)
            ).fetchone()
        entry = json.loads(row['body'])
        self.assertEqual(entry['event'], 'execution.result')
        self.assertIsNone(entry['result_digest'])
        self.assertFalse(entry['verified'])
        self.assertTrue(self.cp.verify_audit())
        self.assertEqual(self.execute(permit)['status'], 'DENIED')
        self.assertEqual(self.state['calls'], 1)
    def test_audit_tamper(self):
        self.decide(); c=sqlite3.connect(self.cp.path); c.execute("UPDATE audit SET body='{}' WHERE seq=1"); c.commit(); c.close(); self.assertFalse(self.cp.verify_audit())
        with self.assertRaisesRegex(ValueError, 'invalid audit journal'):
            self.cp.operational_metrics()
    def test_audit_malformed_body(self):
        for body in ('{', None):
            with self.subTest(body=body):
                with self.cp.tx() as c:
                    c.execute('UPDATE audit SET body = ? WHERE seq = 1', (body,))
                self.assertFalse(self.cp.verify_audit())
    def test_invalid_action(self): self.assertEqual(self.cp.decide(self.t['agent'],{'spec':None})['decision'],'DENY')
    def test_changed_target(self):
        self.change(parameters={'instance':'other'}); self.assertEqual(self.decide()['decision'],'DENY')
    def test_registry_rejects_caller_evidence(self):
        self.b['objects'].append(self.a)
        with self.assertRaises(ValueError): self.install()
