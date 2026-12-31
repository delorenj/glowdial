"""Delivery recovery checks, only through the isolated fixture runner."""
import concurrent.futures
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest

from fixtures.policy import Authority, NotificationAdapter


class Broken:
    def notify(self):
        raise OSError('synthetic failure')


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'db')
        self.log = os.path.join(self.tmp.name, 'messages')

    def rows(self):
        with sqlite3.connect('file:' + self.path + '?mode=ro', uri=True) as db:
            return (db.execute('SELECT channel FROM pending ORDER BY channel').fetchall(),
                    db.execute('SELECT channel,attempts,delivered FROM notification_delivery ORDER BY channel').fetchall())

    def test_failure_restart_retry_and_exhaustion(self):
        a = Authority(self.path, Broken())
        self.assertTrue(a.request('FIXTURE_A'))
        self.assertEqual(self.rows(), ([('FIXTURE_A',)], [('FIXTURE_A', 1, 0)]))
        b = Authority(self.path, Broken())
        self.assertFalse(b.request('FIXTURE_A'))
        self.assertFalse(b.retry_notification('FIXTURE_A'))
        self.assertFalse(b.retry_notification('FIXTURE_A'))
        recorder = NotificationAdapter(self.log)
        c = Authority(self.path, recorder)
        self.assertFalse(c.retry_notification('FIXTURE_A'))
        self.assertEqual(self.rows(), ([('FIXTURE_A',)], [('FIXTURE_A', 3, 0)]))
        self.assertEqual(recorder.messages, [])
        self.assertTrue(c.request('FIXTURE_B'))
        self.assertEqual(recorder.messages, ['new request'])
        self.assertFalse(c.retry_notification('FIXTURE_B'))
        self.assertEqual(open(self.log, encoding='utf-8').read(), 'new request\n')
        self.assertTrue(c.mutate('deny', 0, 'decision', 'deny', 'FIXTURE_A')['applied'])
        self.assertFalse(c.retry_notification('FIXTURE_A'))
        self.assertFalse(Authority(self.path, recorder).request('FIXTURE_A'))

    def test_restart_success_after_failure_and_concurrent_dedup(self):
        a = Authority(self.path, Broken())
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: a.request('FIXTURE_A'), range(24)))
        self.assertEqual(sum(results), 1)
        recorder = NotificationAdapter(self.log)
        b = Authority(self.path, recorder)
        self.assertTrue(b.retry_notification('FIXTURE_A'))
        self.assertEqual(self.rows(), ([('FIXTURE_A',)], [('FIXTURE_A', 2, 1)]))
        self.assertFalse(Authority(self.path, recorder).request('FIXTURE_A'))
        self.assertEqual(recorder.messages, ['new request'])

    def test_request_commit_crash_boundaries(self):
        code = '''import os,signal,sys\nfrom fixtures.policy import Authority\na=Authority(sys.argv[1])\ndef hook(point):\n if point==sys.argv[2]: os.kill(os.getpid(),signal.SIGKILL)\na.request("FIXTURE_A", "FIXTURE_key", 0, hook)\n'''
        for point in ('writes_before_commit', 'committed_before_delivery'):
            with self.subTest(point=point):
                path = os.path.join(self.tmp.name, 'request-' + point)
                Authority(path)
                result = subprocess.run([sys.executable, '-B', '-c', code, path, point], capture_output=True)
                self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
                with sqlite3.connect('file:' + path + '?mode=ro', uri=True) as db:
                    committed = point == 'committed_before_delivery'
                    self.assertEqual(db.execute('SELECT channel FROM pending').fetchall(), [('FIXTURE_A',)] if committed else [])
                    self.assertEqual(db.execute('SELECT attempts,delivered FROM notification_delivery').fetchall(), [(0, 0)] if committed else [])
                    self.assertEqual(db.execute('SELECT count(*) FROM actions').fetchone()[0], int(committed))
                recorder = NotificationAdapter()
                a = Authority(path, recorder)
                self.assertTrue(a.request('FIXTURE_A', 'FIXTURE_key', 0)['applied'])
                if committed:
                    self.assertEqual(recorder.messages, [])
                    self.assertTrue(a.retry_notification('FIXTURE_A'))
                self.assertEqual(recorder.messages, ['new request'])
                self.assertFalse(a.retry_notification('FIXTURE_A'))

    def test_kill_before_effect_and_after_effect(self):
        code = '''import os,signal,sys\nfrom fixtures.policy import Authority,NotificationAdapter\na=Authority(sys.argv[1],NotificationAdapter(sys.argv[2]))\ndef hook(point):\n if point==sys.argv[3]: os.kill(os.getpid(),signal.SIGKILL)\na.retry_notification("FIXTURE_A",hook)\n'''
        for point in ('reserved', 'effect_before_receipt'):
            with self.subTest(point=point):
                path = os.path.join(self.tmp.name, point)
                log = path + '.log'
                a = Authority(path, Broken())
                self.assertTrue(a.request('FIXTURE_A'))
                result = subprocess.run([sys.executable, '-B', '-c', code, path, log, point], capture_output=True)
                self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
                with sqlite3.connect('file:' + path + '?mode=ro', uri=True) as db:
                    self.assertEqual(db.execute('SELECT channel FROM pending').fetchall(), [('FIXTURE_A',)])
                    self.assertEqual(db.execute('SELECT attempts,delivered FROM notification_delivery').fetchone(), (2, 0))
                recorder = NotificationAdapter(log)
                restarted = Authority(path, recorder)
                self.assertTrue(restarted.retry_notification('FIXTURE_A'))
                self.assertFalse(restarted.retry_notification('FIXTURE_A'))
                with open(log, encoding='utf-8') as stream:
                    self.assertEqual(stream.read(), 'new request\n' * (2 if point == 'effect_before_receipt' else 1))
                with sqlite3.connect('file:' + path + '?mode=ro', uri=True) as db:
                    self.assertEqual(db.execute('SELECT attempts,delivered FROM notification_delivery').fetchone(), (3, 1))

    def test_held_attempt_concurrent_retry_is_bounded(self):
        started, release = threading.Event(), threading.Event()
        class Held:
            def notify(self):
                started.set()
                if not release.wait(5):
                    raise RuntimeError('fixture hold timed out')
        a = Authority(self.path, Broken())
        a.request('FIXTURE_A')
        held = Authority(self.path, Held())
        recorder = NotificationAdapter()
        other = Authority(self.path, recorder)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            future = pool.submit(held.retry_notification, 'FIXTURE_A')
            try:
                self.assertTrue(started.wait(5))
                self.assertTrue(other.retry_notification('FIXTURE_A'))
                self.assertFalse(other.retry_notification('FIXTURE_A'))
            finally:
                release.set()
            self.assertTrue(future.result(5))
        self.assertEqual(self.rows(), ([('FIXTURE_A',)], [('FIXTURE_A', 3, 1)]))
        self.assertEqual(recorder.messages, ['new request'])

    def test_atomic_rollback_on_delivery_insert_failure(self):
        a = Authority(self.path)
        with a.connect() as db:
            db.execute("CREATE TRIGGER fail_delivery BEFORE INSERT ON notification_delivery BEGIN SELECT RAISE(ABORT, 'failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            a.request('FIXTURE_A')
        self.assertEqual(self.rows(), ([], []))

    def test_legacy_pending_is_exhausted_not_resent(self):
        a = Authority(self.path)
        with a.connect() as db:
            db.execute('DROP TABLE notification_delivery')
            db.execute("INSERT INTO pending VALUES ('FIXTURE_A')")
        recorder = NotificationAdapter()
        b = Authority(self.path, recorder)
        self.assertEqual(self.rows(), ([('FIXTURE_A',)], [('FIXTURE_A', 3, 0)]))
        self.assertFalse(b.retry_notification('FIXTURE_A'))
        self.assertEqual(recorder.messages, [])
