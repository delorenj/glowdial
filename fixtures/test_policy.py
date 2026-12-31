"""FIXTURE host-only unit tests; never connects to a real device or service."""
import concurrent.futures
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest

from fixtures.policy import Authority, IdentityAdapter, NotificationAdapter, ParentBoundary, PlayerAdapter, Shell


class Clock:
    def __init__(self): self.t = 100.0
    def __call__(self): return self.t
    def advance(self, n): self.t += n


def markers(path):
    """Read the stored OFF and denial revisions through a separate read-only connection."""
    read = sqlite3.connect('file:' + path + '?mode=ro', uri=True)
    try:
        return (read.execute('SELECT off_revision FROM state WHERE id=1').fetchone()[0],
                dict(read.execute('SELECT channel, denied_revision FROM decisions')))
    finally: read.close()


class FixtureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'fixture.sqlite')
        self.clock = Clock()
        self.notification_path = os.path.join(self.tmp.name, 'FIXTURE-notifications.txt')
        self.notify = NotificationAdapter(self.notification_path)
        self.a = Authority(self.path, self.notify, self.clock)
        self.parent = ParentBoundary(self.a)
        self.identity = IdentityAdapter({'FIXTURE_video': 'FIXTURE_A', 'FIXTURE_future': 'FIXTURE_A', 'FIXTURE_b': 'FIXTURE_B'}, self.clock)
        for video, channel in self.identity.catalog.items():
            self.identity.results[video] = (channel, True, self.clock())
        self.player = PlayerAdapter(self.clock)
        self.shell = Shell(self.a, self.identity, self.player, self.clock, stop_latency=.25)
        self.shell.apply(self.a.state())

    def change(self, key, kind, value, channel=None):
        return self.a.mutate(key, self.a.state()['revision'], kind, value, channel)

    def ready(self):
        self.change('allow', 'decision', 'allow', 'FIXTURE_A')
        self.change('on', 'access', True)
        # Two missed revisions make the shell fail closed before taking state.
        self.shell.apply(self.a.state())
        nonce = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.a.lease(nonce, 10)))

    def play(self):
        self.assertTrue(self.shell.select('FIXTURE_video'))
        self.assertTrue(self.shell.load())
        self.assertTrue(self.shell.start())

    def test_empty_state_requests_dedup_and_denied(self):
        self.assertEqual(self.a.state(), {'revision': 0, 'access': False, 'decisions': {}, 'pending': []})
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            created = list(pool.map(lambda _: self.a.request('FIXTURE_A'), range(16)))
        self.assertEqual(sum(created), 1)
        self.assertEqual(self.notify.messages, ['new request'])
        with open(self.notification_path, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'new request\n')
        self.assertEqual(self.a.state()['revision'], 0)
        self.change('deny', 'decision', 'deny', 'FIXTURE_A')
        self.assertFalse(self.a.request('FIXTURE_A'))
        self.assertEqual(self.notify.messages, ['new request'])
        with self.assertRaises(ValueError): self.a.request('UC_real')

    def test_canonical_channel_grammar_at_authority(self):
        before = self.a.state()
        invalid = ['FIXTURE_', 'FIXTURE_\x00', 'FIXTURE_a\n', 'FIXTURE_é',
                   'FIXTURE_a b', 'FIXTURE_a/b', 'FIXTURE_' + 'a' * 121, 'UC_real']
        for index, channel in enumerate(invalid):
            with self.subTest(channel=repr(channel)):
                with self.assertRaises(ValueError):
                    self.a.request(channel)
                with self.assertRaises(ValueError):
                    self.a.mutate('invalid' + str(index), 0, 'decision', 'allow', channel)
                self.identity.catalog['FIXTURE_invalid'] = channel
                self.identity.results['FIXTURE_invalid'] = (channel, True, self.clock())
                self.assertIsNone(self.identity.verify('FIXTURE_invalid'))
                self.assertEqual(self.a.state(), before)
        self.assertTrue(self.a.request('FIXTURE_Az09_-'))
        self.assertTrue(self.a.mutate('valid', 0, 'decision', 'allow', 'FIXTURE_' + 'a' * 120)['applied'])

    def test_parent_boundary_all_actions_and_refusals(self):
        actions = [('approve','decision','allow','FIXTURE_A'), ('deny','decision','deny','FIXTURE_A'), ('on','access',True,None), ('off','access',False,None)]
        self.assertIn('whole channel', self.parent.preview())
        self.assertIn('future uploads', self.parent.preview())
        for label, kind, value, channel in actions:
            with self.subTest(action=label):
                revision = self.a.state()['revision']
                before = self.a.state()
                for suffix, method, auth, rights, csrf in [
                    ('signedout','POST',False,True,'FIXTURE_CSRF'),
                    ('norights','POST',True,False,'FIXTURE_CSRF'),
                    ('get','GET',True,True,'FIXTURE_CSRF'),
                    ('missing','POST',True,True,None),
                    ('wrong','POST',True,True,'FIXTURE_WRONG')]:
                    result = self.parent.submit(method,auth,rights,csrf,label+suffix,revision,kind,value,channel)
                    self.assertFalse(result['applied'])
                    self.assertEqual('state' in result, auth and rights)
                    self.assertEqual(self.a.state(),before)
                first = self.parent.submit('POST',True,True,'FIXTURE_CSRF',label,revision,kind,value,channel)
                self.assertTrue(first['applied'])
                after = self.a.state()
                self.assertEqual(after['revision'], revision+1)
                stale = self.parent.submit('POST',True,True,'FIXTURE_CSRF',label+'stale',revision,kind,value,channel)
                self.assertFalse(stale['applied'])
                self.assertEqual(stale['reason'],'not applied')
                self.assertEqual(stale['state'],after)
                self.assertEqual(self.a.state(),after)
                self.assertEqual(self.parent.submit('POST',True,True,'FIXTURE_CSRF',label,revision,kind,value,channel),first)
                self.assertEqual(self.a.state(),after)

    def test_parent_boundary_stale_duplicate_disclosure(self):
        self.assertIn('whole channel', self.parent.preview())
        self.assertIn('future uploads', self.parent.preview())
        for method, auth, rights, csrf in [('GET',True,True,'FIXTURE_CSRF'), ('POST',False,True,'FIXTURE_CSRF'), ('POST',True,False,'FIXTURE_CSRF'), ('POST',True,True,None), ('POST',True,True,'wrong')]:
            self.assertFalse(self.parent.submit(method,auth,rights,csrf,'x',0,'access',True)['applied'])
        first = self.parent.submit('POST',True,True,'FIXTURE_CSRF','x',0,'access',True)
        self.assertTrue(first['applied'])
        self.change('off','access',False)
        self.assertEqual(self.parent.submit('POST',True,True,'FIXTURE_CSRF','x',0,'access',True), first)
        conflict = self.parent.submit('POST',True,True,'FIXTURE_CSRF','x',0,'access',False)
        self.assertEqual(conflict['reason'], 'key conflict')
        stale = self.parent.submit('POST',True,True,'FIXTURE_CSRF','stale',0,'decision','allow','FIXTURE_A')
        self.assertEqual(stale['reason'],'not applied')
        self.assertEqual(stale['state']['revision'],2)
        self.assertFalse(self.a.state()['access'])

    def test_no_implicit_resume_reconnect_service_and_shell_restart(self):
        self.ready(); self.play()
        self.shell.disconnect()
        old = self.shell.permit
        self.shell.connected = True
        self.shell.apply(self.a.state())
        n = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.a.lease(n,10)))
        self.assertFalse(self.player.video or self.player.audio)
        self.assertFalse(old.live)
        self.assertFalse(self.shell.start())
        self.play()
        self.shell.authority = Authority(self.path, clock=self.clock)
        self.shell.tick()
        self.assertFalse(self.player.video or self.player.audio)
        self.shell.apply(self.shell.authority.state())
        n = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.shell.authority.lease(n,10)))
        self.assertFalse(self.shell.start())
        self.play()
        self.shell.disconnect()  # Terminate the old simulated session before shell restart.
        self.assertFalse(self.player.video or self.player.audio)
        restarted_player = PlayerAdapter(self.clock)
        restarted = Shell(self.shell.authority,self.identity,restarted_player,self.clock)
        restarted.apply(self.shell.authority.state())
        n = restarted.lease_request()
        self.assertTrue(restarted.accept_lease(*self.shell.authority.lease(n,10)))
        self.assertFalse(restarted.start())
        self.assertFalse(restarted_player.video or restarted_player.audio)
        self.assertTrue(restarted.select('FIXTURE_video'))
        self.assertTrue(restarted.load())
        self.assertTrue(restarted.start())

    def test_pending_and_decisions_survive_restart_off(self):
        self.a.request('FIXTURE_B')
        self.change('allow', 'decision', 'allow', 'FIXTURE_A')
        self.change('on', 'access', True)
        self.change('off', 'access', False)
        reopened = Authority(self.path, clock=self.clock)
        self.assertEqual(reopened.state(), self.a.state())
        self.assertEqual(reopened.state()['pending'], ['FIXTURE_B'])
        self.assertFalse(reopened.state()['access'])
        shell = Shell(reopened, self.identity, self.player, self.clock)
        shell.apply(reopened.state())
        self.assertFalse(shell.select('FIXTURE_video'))
        self.assertFalse(self.player.video or self.player.audio)

    def test_revoke_end_and_new_selection(self):
        self.ready(); self.play()
        revoke = self.change('revoke','decision','deny','FIXTURE_A')
        self.shell.apply(revoke['state'])
        self.assertFalse(self.player.video or self.player.audio)
        self.assertFalse(self.shell.permit.live)
        self.change('allow-again','decision','allow','FIXTURE_A')
        self.shell.apply(self.a.state())
        self.assertFalse(self.shell.start())
        n = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.a.lease(n,10)))
        self.play()

    def test_concurrent_identical_actions_and_key_reuse(self):
        def run(_):
            return self.a.mutate('same', 0, 'access', True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as p:
            results = list(p.map(run, range(16)))
        self.assertTrue(all(item == results[0] for item in results))
        self.assertEqual(self.a.state()['revision'], 1)
        self.assertEqual(self.a.mutate('same', 0, 'access', False)['reason'], 'key conflict')
        self.assertTrue(self.a.state()['access'])

    def test_unrelated_change_keeps_permit(self):
        for applied in (True, False):
            for value in ('allow', 'deny'):
                with self.subTest(applied=applied, value=value):
                    self.setUp()
                    self.ready()
                    self.assertTrue(self.shell.select('FIXTURE_video'))
                    self.assertTrue(self.shell.load())
                    other = self.change('other', 'decision', value, 'FIXTURE_B')
                    if applied:
                        self.assertTrue(self.shell.apply(other['state']))
                    self.assertTrue(self.shell.start())
                    self.assertTrue(self.player.video and self.player.audio)

    def test_reversed_off_or_denial_still_ends_permit(self):
        for undo in ([('access', False, None), ('access', True, None)],
                     [('decision', 'deny', 'FIXTURE_A'), ('decision', 'allow', 'FIXTURE_A')]):
            for trailing, separate in [(False, False), (True, False), (False, True), (True, True)]:
                with self.subTest(undo=undo[0][0], trailing=trailing, separate=separate):
                    self.setUp()
                    self.ready()
                    self.assertTrue(self.shell.select('FIXTURE_video'))
                    self.assertTrue(self.shell.load())
                    token = self.shell.permit.token
                    self.assertTrue(self.a.confirm(token, 'FIXTURE_control')['ok'])
                    # A second authority on the same file knows nothing of this permit.
                    writer = Authority(self.path, clock=self.clock) if separate else self.a
                    changes = undo + ([('decision', 'allow', 'FIXTURE_B')] if trailing else [])
                    for number, (kind, value, channel) in enumerate(changes):
                        self.assertTrue(writer.mutate(str(number), writer.state()['revision'], kind, value, channel)['applied'])
                    # The shell has not heard of the change; only the service can refuse.
                    self.assertFalse(self.a.confirm(token, 'FIXTURE_late')['ok'])
                    self.assertFalse(self.shell.start())
                    self.assertFalse(self.player.video or self.player.audio)

    def test_renewal_refused_after_undelivered_off_or_denial(self):
        for kind, value, channel in [('access', False, None), ('decision', 'deny', 'FIXTURE_A'),
                                     ('decision', 'allow', 'FIXTURE_B')]:
            with self.subTest(kind=kind, value=value, channel=channel):
                self.setUp()
                self.ready(); self.play()
                # A genuine lease issued before the change arrives after it commits.
                reply = self.a.lease(self.shell.lease_request(), 10)
                self.assertTrue(self.change('change', kind, value, channel)['applied'])
                self.assertTrue(self.shell.accept_lease(*reply))
                unrelated = channel == 'FIXTURE_B'
                self.assertEqual(self.shell.permit.live, unrelated)
                self.assertEqual(self.player.video, unrelated)
                self.assertEqual(self.player.audio, unrelated)

    def test_undelivered_off_or_denial_prevents_load(self):
        for kind, value, channel in [('access', False, None), ('decision', 'deny', 'FIXTURE_A'),
                                     ('decision', 'allow', 'FIXTURE_B')]:
            for point in ('create', 'prepare'):
                with self.subTest(kind=kind, value=value, channel=channel, before=point):
                    self.setUp()
                    self.ready()
                    self.assertTrue(self.shell.select('FIXTURE_video'))
                    self.player.events.clear()
                    commit = lambda: self.assertTrue(self.change('change', kind, value, channel)['applied'])
                    if point == 'create':
                        commit()
                    else:
                        create = self.player.create
                        self.player.create = lambda: (create(), commit())
                    unrelated = channel == 'FIXTURE_B'
                    self.assertEqual(self.shell.load(), unrelated)
                    loads = [e[0] for e in self.player.events if e[0] in ('create', 'prepare')]
                    self.assertEqual(loads, ['create', 'prepare'] if unrelated else
                                     ['create'] if point == 'prepare' else [])
                    self.assertEqual(self.shell.permit.live, unrelated)

    def test_off_cannot_overlap_final_start(self):
        self.ready()
        self.assertTrue(self.shell.select('FIXTURE_video'))
        self.assertTrue(self.shell.load())
        inside, release = threading.Event(), threading.Event()
        def hold():
            inside.set()
            self.assertTrue(release.wait(5))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            started = pool.submit(self.shell.start, 1, hold)
            self.assertTrue(inside.wait(5))
            off = self.change('off', 'access', False)
            applied = pool.submit(self.shell.apply, off['state'])
            self.assertFalse(applied.done())
            release.set()
            self.assertTrue(started.result(5))
            self.assertTrue(applied.result(5))
        self.assertFalse(self.player.video or self.player.audio)
        self.assertEqual(self.shell.events[-1][0], 'ack')
        self.assertFalse(self.shell.permit.live)

    def test_explicit_lease_bounds_and_old_state(self):
        self.ready(); self.play()
        old = self.shell.deadline
        n = self.shell.lease_request()
        body, sig = self.a.lease(n, 10)
        body['duration'] = 31
        body['expiry'] = body['issued'] + 31
        sig = self.a._sign(body)
        self.assertFalse(self.shell.accept_lease(body, sig))
        self.assertEqual(self.shell.deadline, old)
        n = self.shell.lease_request()
        body, sig = self.a.lease(n, 10)
        body['revision'] -= 1
        sig = self.a._sign(body)
        self.assertFalse(self.shell.accept_lease(body, sig))
        self.assertEqual(self.shell.deadline, old)
        self.shell.authority = Authority(self.path, clock=self.clock)
        self.shell.tick()
        self.assertFalse(self.player.video or self.player.audio)
        self.assertFalse(self.shell.permit.live)

    def test_late_renewal_never_revives_expired_permit(self):
        self.ready(); self.play()
        nonce = self.shell.lease_request()
        reply = self.a.lease(nonce, 30)
        old_permit = self.shell.permit
        self.clock.t = self.shell.deadline + .01
        self.assertTrue(self.shell.accept_lease(*reply))
        self.assertFalse(old_permit.live)
        self.assertFalse(self.player.video or self.player.audio)
        self.assertFalse(self.shell.load())

    def test_concurrent_conflicting_same_revision(self):
        barrier = threading.Barrier(2)
        def run(item):
            barrier.wait()
            return self.a.mutate(item, 0, 'decision', item, 'FIXTURE_A')
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as p:
            results = list(p.map(run, ['allow','deny']))
        self.assertEqual(sum(r['applied'] for r in results),1)
        self.assertEqual(self.a.state()['revision'],1)
        self.assertEqual(self.a.state()['decisions']['FIXTURE_A'], next(r['state']['decisions']['FIXTURE_A'] for r in results if r['applied']))

    def test_late_actions_and_new_approval_no_autostart(self):
        self.change('deny','decision','deny','FIXTURE_A')
        self.assertFalse(self.a.mutate('held', 0, 'decision','allow','FIXTURE_A')['applied'])
        self.assertFalse(self.a.mutate('held', 0, 'decision','allow','FIXTURE_A')['applied'])
        rev = self.a.state()['revision']
        self.change('off','access',False)
        self.assertFalse(self.a.mutate('held2',rev,'decision','allow','FIXTURE_A')['applied'])
        self.change('newallow','decision','allow','FIXTURE_A')
        self.change('newon','access',True)
        self.shell.apply(self.a.state())
        self.assertFalse(self.player.video)
        n = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.a.lease(n,10)))
        self.assertTrue(self.shell.select('FIXTURE_future'))
        self.assertTrue(self.shell.load())
        self.assertTrue(self.shell.start())

    def test_identity_nonfinite_and_malformed_fails_closed(self):
        self.ready()
        self.play()
        for observed in [float('nan'), float('inf'), float('-inf'), None, '100', True, (1,), 10**1000]:
            with self.subTest(observed=repr(observed)):
                self.identity.results['FIXTURE_video'] = ('FIXTURE_A',True,observed)
                count = sum(event[0] == 'create' for event in self.player.events)
                self.assertFalse(self.shell.select('FIXTURE_video'))
                self.assertFalse(self.shell.load())
                self.assertFalse(self.shell.start())
                self.assertEqual(count, sum(event[0] == 'create' for event in self.player.events))
        self.identity.results['FIXTURE_video'] = ('FIXTURE_A',True,100.0)
        for age in [float('nan'),float('inf'),-1,None,'10',True]:
            self.identity.max_age = age
            self.assertFalse(self.shell.select('FIXTURE_video'))
        self.identity.max_age = 10
        for now in [float('nan'),float('inf'),None,'100',True]:
            self.identity.clock = lambda: now
            self.assertFalse(self.shell.select('FIXTURE_video'))
        self.identity.clock = self.clock
        self.play()

    def test_authority_confirmation_enforces_terminal_lease(self):
        self.ready()
        self.assertTrue(self.shell.select('FIXTURE_video'))
        self.assertTrue(self.shell.load())
        token = self.shell.permit.token
        self.assertTrue(self.a.confirm(token,'FIXTURE_before')['ok'])
        # Renewal before expiry extends the active permit as a positive control.
        self.clock.advance(1)
        nonce = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.a.lease(nonce,20)))
        self.clock.advance(9)
        self.assertTrue(self.a.confirm(token,'FIXTURE_renewed')['ok'])
        self.clock.t = self.shell.deadline
        self.assertFalse(self.a.confirm(token,'FIXTURE_expired')['ok'])
        self.assertFalse(self.a.renew_permit(token,self.a.epoch,self.clock()+10))
        self.assertFalse(self.a.confirm(token,'FIXTURE_again')['ok'])
        n = self.shell.lease_request()
        self.assertTrue(self.shell.accept_lease(*self.a.lease(n,10)))
        self.assertFalse(self.a.confirm(token,'FIXTURE_new_lease')['ok'])
        self.assertFalse(self.shell.start())
        self.assertFalse(self.player.video or self.player.audio)

    def test_identity_and_terminal_invalidation(self):
        self.ready()
        for result in [None, ('FIXTURE_B',True,self.clock()), ('FIXTURE_A',False,self.clock()), ('FIXTURE_A',True,self.clock()-11)]:
            self.identity.results['FIXTURE_video'] = result
            before = len([e for e in self.player.events if e[0]=='create'])
            self.assertFalse(self.shell.select('FIXTURE_video'))
            self.assertEqual(before,len([e for e in self.player.events if e[0]=='create']))
        self.identity.results['FIXTURE_video'] = ('FIXTURE_A',True,self.clock())
        self.assertTrue(self.shell.select('FIXTURE_video'))
        old = self.shell.permit
        self.identity.results['FIXTURE_video'] = ('FIXTURE_B',True,self.clock())
        self.assertFalse(self.shell.load())
        self.assertFalse(old.live)
        self.identity.results['FIXTURE_video'] = ('FIXTURE_A',True,self.clock())
        self.assertFalse(self.shell.load())
        self.play()
        self.shell.disconnect()
        self.assertFalse(self.player.video or self.player.audio)
        self.assertFalse(self.shell.permit.live)

    def test_off_ack_and_confirmation(self):
        self.ready(); self.play()
        off = self.change('off','access',False)
        self.assertTrue(self.player.video)  # committed intent is distinct from shell application
        self.assertEqual(self.a.events[-1][0], 'committed-intent')
        self.shell.apply(off['state'])
        self.assertFalse(self.player.video or self.player.audio)
        self.assertEqual([x[0] for x in self.shell.events[-4:]], ['invalidate','disarm','stopped','ack'])
        self.assertEqual(self.shell.events[-1][1],off['state']['revision'])
        self.assertFalse(self.shell.start())
        self.change('on2','access',True)
        self.shell.apply(self.a.state())
        self.assertFalse(self.player.video)

    def test_confirmation_after_commit_and_expired(self):
        self.ready()
        self.assertTrue(self.shell.select('FIXTURE_video')); self.assertTrue(self.shell.load())
        self.change('off','access',False)
        self.assertFalse(self.shell.start())
        self.assertFalse(self.player.video)
        self.change('on2','access',True); self.shell.apply(self.a.state())
        n=self.shell.lease_request(); self.assertTrue(self.shell.accept_lease(*self.a.lease(n,10)))
        self.assertTrue(self.shell.select('FIXTURE_video')); self.assertTrue(self.shell.load())
        self.assertFalse(self.shell.start(hook=lambda: self.clock.advance(1.01)))
        self.assertFalse(self.player.video)

    def test_lease_latest_delayed_tampered_replay_and_restart(self):
        self.ready(); self.play()
        old = self.shell.deadline
        n1 = self.shell.lease_request(); r1 = self.a.lease(n1,10)
        n2 = self.shell.lease_request(); r2 = self.a.lease(n2,10)
        self.assertFalse(self.shell.accept_lease(*r1)); self.assertEqual(self.shell.deadline,old)
        body,sig = r2; altered = dict(body, duration=20)
        self.assertFalse(self.shell.accept_lease(altered,sig)); self.assertEqual(self.shell.deadline,old)
        self.assertTrue(self.shell.accept_lease(body,sig))
        self.assertFalse(self.shell.accept_lease(body,sig))
        n=self.shell.lease_request(); delayed=self.a.lease(n,1); self.clock.advance(1)
        self.assertFalse(self.shell.accept_lease(*delayed))
        n=self.shell.lease_request(); wrong=Authority(self.path, clock=self.clock).lease(n,10)
        self.assertFalse(self.shell.accept_lease(*wrong))
        n=self.shell.lease_request(); oldreply=self.a.lease(n,10)
        self.shell.authority = Authority(self.path, clock=self.clock)
        self.assertFalse(self.shell.accept_lease(*oldreply))
        self.clock.t=old-.25; self.shell.tick()
        self.assertFalse(self.player.video or self.player.audio)
        self.assertLessEqual(self.player.events[-2][1],old)

    def test_revision_gap_older_and_lease_newer(self):
        self.ready(); self.play()
        older = {'revision':0,'access':False,'decisions':{},'pending':[]}
        self.assertFalse(self.shell.apply(older)); self.assertTrue(self.player.video)
        self.change('off','access',False); self.change('on2','access',True)
        n=self.shell.lease_request()
        self.assertFalse(self.shell.accept_lease(*self.a.lease(n,10)))
        self.assertFalse(self.player.video); self.assertFalse(self.shell.permit.live)
        self.shell.apply(self.a.state()); self.assertFalse(self.player.video)

    def test_constraint_rollback(self):
        # Force an actual constraint error within the authority transaction via trigger.
        with self.a.connect() as db:
            db.execute("CREATE TRIGGER fail_action BEFORE INSERT ON actions BEGIN SELECT RAISE(ABORT, 'FIXTURE rollback'); END")
        with self.assertRaises(sqlite3.IntegrityError): self.change('bad','access',True)
        self.assertEqual(self.a.state()['revision'],0); self.assertFalse(self.a.state()['access'])
        with self.assertRaises(sqlite3.IntegrityError): self.change('off','access',False)
        with self.assertRaises(sqlite3.IntegrityError): self.change('deny','decision','deny','FIXTURE_A')
        self.assertEqual(self.a.state()['revision'],0)
        self.assertEqual(markers(self.path),(0,{}))

    def test_process_kill_boundaries_and_readonly_restart(self):
        code = '''import os,sys,signal\nfrom fixtures.policy import Authority\na=Authority(sys.argv[1])\ndef hook(point):\n if point == sys.argv[2]: os.kill(os.getpid(),signal.SIGKILL)\na.mutate(sys.argv[3], int(sys.argv[4]), sys.argv[5], {"allow":"allow","deny":"deny","on":True,"off":False}[sys.argv[6]], "FIXTURE_A" if sys.argv[5]=="decision" else None, hook)\n'''
        for kind, value in [('decision','allow'), ('decision','deny'), ('access','on'), ('access','off')]:
            for point in ['before_transaction','writes_before_commit','committed_before_publish','published_before_response']:
                with self.subTest(kind=kind,value=value,point=point):
                    path=os.path.join(self.tmp.name, kind+'-'+value+'-'+point+'.sqlite')
                    a=Authority(path)
                    a.request('FIXTURE_B')
                    if kind == 'decision': a.request('FIXTURE_A')
                    elif value=='off': a.mutate('setup',0,'access',True)
                    initial=a.state(); expected=initial['revision']
                    target = {'revision': expected+1, 'access': initial['access'], 'decisions': dict(initial['decisions']), 'pending': list(initial['pending'])}
                    if kind == 'decision':
                        target['decisions']['FIXTURE_A'] = value
                        target['pending'].remove('FIXTURE_A')
                    else: target['access'] = value == 'on'
                    before_markers = markers(path)
                    self.assertEqual(before_markers, (0, {}))
                    target_markers = (expected+1 if value == 'off' else 0,
                                      {'FIXTURE_A': expected+1 if value == 'deny' else 0} if kind == 'decision' else {})
                    result=subprocess.run([sys.executable,'-c',code,path,point,'interrupted',str(expected),kind,value],capture_output=True,text=True,env={'PYTHONPATH':os.getcwd(),'TMPDIR':os.environ['TMPDIR'],'PATH':os.environ.get('PATH','')})
                    self.assertEqual(result.returncode,-9,result.stderr)
                    def readonly():
                        read=sqlite3.connect('file:'+path+'?mode=ro',uri=True)
                        try:
                            read.execute('BEGIN')
                            rev, access=read.execute('SELECT revision,access FROM state WHERE id=1').fetchone()
                            return {'revision': rev, 'access': bool(access), 'decisions': dict(read.execute('SELECT channel,decision FROM decisions')), 'pending': [row[0] for row in read.execute('SELECT channel FROM pending ORDER BY channel')]}
                        finally: read.close()
                    committed=point in ('committed_before_publish','published_before_response')
                    expected_readback = target if committed else initial
                    self.assertEqual(readonly(),expected_readback)
                    self.assertEqual(markers(path),target_markers if committed else before_markers)
                    restarted=Authority(path, clock=self.clock)
                    self.assertEqual(restarted.state(),expected_readback)
                    player = PlayerAdapter(self.clock)
                    shell = Shell(restarted, self.identity, player, self.clock)
                    self.assertTrue(shell.apply(restarted.state()))
                    self.assertEqual(shell.state,expected_readback)
                    self.assertEqual(shell.events[-1][1], expected_readback['revision'])
                    self.assertFalse(player.video or player.audio)
                    v={'allow':'allow','deny':'deny','on':True,'off':False}[value]
                    retry=restarted.mutate('interrupted',expected,kind,v,'FIXTURE_A' if kind=='decision' else None)
                    self.assertTrue(retry['applied'])
                    self.assertEqual(readonly(),target)
                    self.assertEqual(markers(path),target_markers)
                    self.assertEqual(restarted.state(),target)
                    self.assertTrue(shell.apply(restarted.state()))
                    self.assertFalse(player.video or player.audio)


if __name__ == '__main__': unittest.main(verbosity=2)
