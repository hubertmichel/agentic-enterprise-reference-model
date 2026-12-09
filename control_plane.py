"""AERM v0.3 lab: local trust boundary, PDP/PEP, SQLite reservations and audit.
No external endpoints, real cloud operations or production identity provider.
"""
import hashlib, hmac, json, secrets, sqlite3, time
from contextlib import contextmanager
from datetime import datetime, timezone
from copy import deepcopy
from operational_metrics import summarize_events
from validate import validate, digest, dt, key


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def sha(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()


class ControlPlane:
    """All registry objects and credential hashes are provisioned by trusted operator.
    Caller supplies only an action and a credential; never a policy or identity claim.
    The SQLite file, keys, clock and handlers are inside the trusted process boundary.
    """
    def __init__(self, path, credentials, signing_key, handlers, clock=time.time):
        if len(signing_key) < 32:
            raise ValueError('signing key must contain at least 32 bytes')
        self.path, self.credentials, self.secret = path, deepcopy(credentials), signing_key
        self.handlers, self.clock = dict(handlers), clock
        with self.tx() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS registry (singleton INTEGER PRIMARY KEY CHECK(singleton=1), revision INTEGER NOT NULL, content TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS approvals (action_digest TEXT PRIMARY KEY, revision INTEGER, actor TEXT, expires REAL);
            CREATE TABLE IF NOT EXISTS permits (id TEXT PRIMARY KEY, action_digest TEXT, revision INTEGER, principal TEXT, expires REAL, used INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS reservations (delegation TEXT, action_key TEXT, cost INTEGER, duration INTEGER, resources TEXT, PRIMARY KEY(delegation, action_key));
            CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY, body TEXT, previous TEXT, mac TEXT);
            ''')

    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.row_factory=sqlite3.Row
        try:
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback(); raise
        finally:
            c.close()

    def _identity(self, token):
        if not isinstance(token,str): return None
        hashed=hashlib.sha256(token.encode()).hexdigest()
        for expected, identity in self.credentials.items():
            if hmac.compare_digest(hashed,expected): return identity
        return None

    def _mac(self, value):
        return hmac.new(self.secret, canonical(value).encode(), hashlib.sha256).hexdigest()

    def _audit(self,c,event,**fields):
        prev=c.execute('SELECT seq, mac FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        body={'event':event,'time':self.clock(),**fields}
        seq=1 if prev is None else prev['seq']+1
        previous='' if prev is None else prev['mac']
        mac=self._mac([seq,previous,body])
        c.execute('INSERT INTO audit VALUES (?,?,?,?)',(seq,canonical(body),previous,mac))
        return {'seq':seq,'mac':mac}

    def install_registry(self, token, bundle):
        identity=self._identity(token)
        if not identity or identity['role']!='admin': raise PermissionError('operator only')
        if not isinstance(bundle,dict) or not isinstance(bundle.get('objects'),list): raise ValueError('invalid registry')
        if any(o['kind'] in ('Action','Evidence','LearningEvent') for o in bundle['objects']): raise ValueError('registry cannot include action/evidence/learning claims')
        errors=validate(bundle)
        if errors: raise ValueError(str(errors))
        # Exactly one current version of each identifier. New snapshots invalidate permits.
        ids=[o['metadata']['id'] for o in bundle['objects']]
        if len(ids)!=len(set(ids)): raise ValueError('multiple versions of one id')
        with self.tx() as c:
            prev=c.execute('SELECT revision FROM registry WHERE singleton=1').fetchone()
            revision=(prev['revision'] if prev else 0)+1
            c.execute('INSERT OR REPLACE INTO registry VALUES (1,?,?)',(revision,canonical(bundle)))
            self._audit(c,'registry.updated',revision=revision,registry_digest=sha(bundle),actor=identity['id'])
        return revision

    def _evaluate(self,c,identity,action):
        """Fail closed; caller data never defines policy, cost, or identity."""
        row=c.execute('SELECT * FROM registry WHERE singleton=1').fetchone()
        if not identity or identity['role']!='agent' or not row: return 'DENY','unknown identity or registry',None,None
        try:
            bundle=json.loads(row['content']); s=action['spec']; rev=row['revision']
            if action['kind']!='Action' or s['status']!='proposed': raise ValueError('expected proposed action')
            if validate({**bundle,'objects':bundle['objects']+[action]}): raise ValueError('contract or policy violation')
            ix={key(o['metadata']):o['spec'] for o in bundle['objects']}
            a,d,cap,ctx=(ix[key(s[k])] for k in ('agent','delegation','capability','context'))
            now=datetime.fromtimestamp(self.clock(),timezone.utc)
            if a['principalId']!=identity['id'] or cap['requiredPermission'] not in identity.get('permissions',[]): raise ValueError('identity or permission mismatch')
            if not dt(d['validFrom'])<=now<dt(d['validUntil']): raise ValueError('delegation not currently valid')
            if not dt(ctx['observedAt'])<=now or (now-dt(ctx['observedAt'])).total_seconds()>300: raise ValueError('stale or future context')
            if not dt(s['requestedAt'])<=now or (now-dt(s['requestedAt'])).total_seconds()>300: raise ValueError('stale or future request')
            for k in ctx['knowledgeAssets']:
                x=ix[key(k)]
                if x['status']!='approved' or not dt(x['reviewedAt'])<=now<dt(x['validUntil']): raise ValueError('knowledge not currently valid')
            level=int(s['requestedLevel'][1]); need=level==3 or s['environment'] in d['approval']['requiredEnvironments'] or cap['risk'] in ('high','critical') or cap['reversibility']=='irreversible'
            if cap['effect']!='read' and level<3: raise ValueError('write below A3')
            # Apply all active applicable policies, not just those listed by delegation.
            for o in bundle['objects']:
                if o['kind']!='Policy': continue
                p=o['spec']
                if p['status']!='active' or s['environment'] not in p['environments'] or (p['capabilities'] and s['capability'] not in p['capabilities']): continue
                if p['effect']=='deny' or (p['effect']=='cap-autonomy' and level>int(p['maximumLevel'][1])): raise ValueError('global policy denial')
                need |= p['effect']=='require-approval'
            handler=self.handlers.get(key(s['capability']))
            if not handler: raise ValueError('no trusted handler')
            # Handler metadata must be provisioned by operator, not caller.
            if set(handler['targets'](deepcopy(s['parameters'])))!=set(s['resources']): raise ValueError('parameters target resources outside request')
            cost,duration=handler['cost'],handler['duration']
            if any(type(x) is not int or x<0 for x in (cost,duration)) or handler['currency']!=d['budgets']['currency']: raise ValueError('invalid handler budget')
            # Conservative reservation by stable delegation ID, including across revisions.
            did=s['delegation']['id']; b=d['budgets']; rows=c.execute('SELECT * FROM reservations WHERE delegation=?',(did,)).fetchall()
            if any(r['action_key']==s['idempotencyKey'] for r in rows): raise ValueError('idempotency key already consumed')
            if len(rows)>=b['maxAttempts'] or sum(r['cost'] for r in rows)+cost>b['maxCostMinorUnits'] or sum(r['duration'] for r in rows)+duration>b['maxDurationSeconds'] or len(set(s['resources']).union(*(set(json.loads(r['resources'])) for r in rows)))>b['maxAffectedResources']: raise ValueError('budget exhausted')
            if now.timestamp()+duration>dt(d['validUntil']).timestamp(): raise ValueError('execution would exceed delegation validity')
            if need:
                appr=c.execute('SELECT * FROM approvals WHERE action_digest=?',(s['digest'],)).fetchone()
                if not appr or appr['revision']!=rev or appr['actor']!=d['owner'] or appr['expires']<=now.timestamp(): return 'REQUIRE_APPROVAL','owner approval required',rev,d
            return 'ALLOW','policy satisfied',rev,d
        except Exception as exc:
            return 'DENY',str(exc),None,None

    def approve(self, token, action):
        action = deepcopy(action)
        owner=self._identity(token)
        with self.tx() as c:
            # Resolve the subject from the operator registry, not a shared agent secret.
            agent=None
            try:
                row=c.execute('SELECT content FROM registry WHERE singleton=1').fetchone()
                principal=next(o['spec']['principalId'] for o in json.loads(row['content'])['objects'] if o['kind']=='Agent' and key(o['metadata'])==key(action['spec']['agent']))
                agent=next(i for i in self.credentials.values() if i['role']=='agent' and i['id']==principal)
            except (KeyError,TypeError,StopIteration): pass
            decision,reason,rev,d=self._evaluate(c,agent,action)
            if decision!='REQUIRE_APPROVAL' or not owner or owner['role']!='human' or owner['id']!=d['owner'] or owner['id']==agent['id']:
                self._audit(c,'approval.denied'); return False
            c.execute('INSERT OR REPLACE INTO approvals VALUES (?,?,?,?)',(action['spec']['digest'],rev,owner['id'],self.clock()+120))
            self._audit(c,'approval.granted',actor=owner['id'],digest=action['spec']['digest'],revision=rev)
            return True

    def decide(self, token, action):
        action = deepcopy(action)
        identity=self._identity(token)
        with self.tx() as c:
            decision,reason,rev,d=self._evaluate(c,identity,action)
            permit=None
            if decision=='ALLOW':
                nonce = secrets.token_urlsafe(24)
                expires = float(min(self.clock() + 60, dt(d['validUntil']).timestamp()))
                payload=[nonce,action['spec']['digest'],rev,identity['id'],expires]
                c.execute('INSERT INTO permits(id,action_digest,revision,principal,expires) VALUES (?,?,?,?,?)',payload)
                permit=nonce+'.'+self._mac(payload)
            self._audit(c,'decision',decision=decision,reason=reason,actor=identity['id'] if identity else None,digest=action['spec'].get('digest') if isinstance(action,dict) and isinstance(action.get('spec'),dict) else None)
            return {'decision':decision,'reason':reason,'permit':permit}

    def execute(self,token,action,permit):
        action = deepcopy(action)
        identity=self._identity(token)
        with self.tx() as c:
            decision,reason,rev,d=self._evaluate(c,identity,action)
            try:
                nonce,signature=permit.split('.')
                p=c.execute('SELECT * FROM permits WHERE id=?',(nonce,)).fetchone()
                s=action['spec']; h=self.handlers[key(s['capability'])]
                if decision!='ALLOW' or not p or p['used'] or p['expires']<=self.clock() or p['revision']!=rev or p['principal']!=identity['id'] or p['action_digest']!=s['digest'] or not hmac.compare_digest(signature,self._mac([nonce,p['action_digest'],p['revision'],p['principal'],p['expires']])): raise ValueError('invalid, expired, changed or used permit')
            except Exception as exc:
                self._audit(c,'execution.denied',reason=str(exc)); return {'status':'DENIED'}
            c.execute('UPDATE permits SET used=1 WHERE id=?',(nonce,))
            c.execute('INSERT INTO reservations VALUES (?,?,?,?,?)',(s['delegation']['id'],s['idempotencyKey'],h['cost'],h['duration'],canonical(s['resources'])))
            self._audit(c,'execution.reserved',digest=s['digest'],revision=rev,principal=identity['id'],permit_id=nonce)
        # Reservation is durable before invoking the side effect. No automatic retry.
        # This sample only runs simulated handlers; a crash leaves an unresolved reservation.
        started = time.perf_counter_ns()
        try:
            result=h['execute'](deepcopy(s['parameters'])); execution='SUCCEEDED'
        except Exception:
            result=None; execution='FAILED'
        execution_duration = time.perf_counter_ns() - started
        try:
            result_digest = sha(result)
        except (TypeError, ValueError, RecursionError):
            result_digest = None
        verified = False
        verification_duration = None
        if execution == 'SUCCEEDED' and result_digest is not None:
            started = time.perf_counter_ns()
            try:
                verified = h['verify'](deepcopy(s['parameters']), deepcopy(result)) is True
            except Exception:
                verified = False
            verification_duration = time.perf_counter_ns() - started
        with self.tx() as c:
            receipt = self._audit(
                c, 'execution.result', digest=s['digest'], execution=execution,
                verified=verified, result_digest=result_digest,
                execution_duration_ns=execution_duration,
                verification_duration_ns=verification_duration,
            )
        return {'status':'VERIFIED' if verified else 'ESCALATE','execution':execution,'evidence':receipt}

    def verify_audit(self):
        with self.tx() as c:
            return self._verify_audit(c)

    def _verify_audit(self, connection):
        previous = ''
        for seq, row in enumerate(connection.execute('SELECT * FROM audit ORDER BY seq'), start=1):
            if row['seq'] != seq or row['previous'] != previous:
                return False
            try:
                body = json.loads(row['body'])
                expected_mac = self._mac([seq, previous, body])
                if not hmac.compare_digest(row['mac'], expected_mac):
                    return False
            except (TypeError, ValueError):
                return False
            previous = row['mac']
        return True

    def operational_metrics(self):
        with self.tx() as c:
            if not self._verify_audit(c):
                raise ValueError('Cannot report metrics from an invalid audit journal')
            events = (json.loads(row['body']) for row in c.execute('SELECT body FROM audit'))
            return summarize_events(events)
