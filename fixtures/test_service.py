"""HTTP boundary tests; execute only through the isolated runner."""
import http.client
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlencode


class HTTPFixtureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.path = os.path.join(self.tmp.name, 'new.sqlite')
        self.start()

    def tearDown(self):
        self.stop()
        self.tmp.cleanup()

    def start(self):
        self.proc = subprocess.Popen([sys.executable, '-B', '-m', 'fixtures.service', self.path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError(self.proc.stderr.read())
        config = json.loads(line)
        self.port, self.credentials = config['port'], config['credentials']

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
        self.proc.communicate(timeout=5)

    def call(self, method, path, fields=None, cookie=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        hdr = dict(headers or {})
        if cookie:
            hdr['Cookie'] = cookie
        data = None
        if fields is not None:
            data = urlencode(fields)
            hdr['Content-Type'] = 'application/x-www-form-urlencoded'
        conn.request(method, path, data, hdr)
        response = conn.getresponse()
        body = response.read().decode()
        result = response.status, dict(response.getheaders()), body
        conn.close()
        return result

    def login(self, role):
        status, headers, body = self.call('GET', '/')
        self.assertEqual(status, 200)
        csrf = re.search('name="csrf" value="([^"]+)"', body).group(1)
        cookie = headers['Set-Cookie'].split(';')[0]
        status, headers, _ = self.call('POST', '/login', {'role': role, 'password': self.credentials[role], 'csrf': csrf}, cookie)
        self.assertEqual(status, 303)
        cookie = headers['Set-Cookie'].split(';')[0]
        return cookie, self.proc_csrf(cookie, role)

    def proc_csrf(self, cookie, role):
        if role == 'parent':
            body = self.call('GET', '/', cookie=cookie)[2]
            return re.search('name="csrf" value="([^"]+)"', body).group(1)
        # Non-parent/TV need a CSRF token from their own session, exposed by a
        # neutral authenticated session endpoint without any household state.
        status, _, body = self.call('GET', '/session', cookie=cookie)
        self.assertEqual(status, 200)
        return json.loads(body)['csrf']

    def state(self, cookie):
        status, _, body = self.call('GET', '/state', cookie=cookie)
        self.assertEqual(status, 200)
        return json.loads(body)

    def post(self, cookie, csrf, path, **fields):
        return self.call('POST', path, {'csrf': csrf, **fields}, cookie)

    def snapshot(self):
        with sqlite3.connect('file:' + self.path + '?mode=ro', uri=True) as db:
            return {table: db.execute('SELECT * FROM ' + table + ' ORDER BY 1').fetchall()
                    for table in ('state', 'decisions', 'pending', 'actions', 'fixture_ack')}

    def test_unicode_credentials_and_channel_validation(self):
        parent, csrf = self.login('parent')
        self.assertEqual(self.post(parent, csrf, '/request', revision='0', key='FIXTURE_seed', channel='FIXTURE_existing')[0], 303)
        before = self.snapshot()
        csrf_refusal = self.post(parent, 'é', '/access', revision='0', key='FIXTURE_badcsrf', value='on')
        self.assertEqual((csrf_refusal[0], csrf_refusal[2]), (403, 'Not applied'))
        self.assertEqual(self.snapshot(), before)

        _, headers, body = self.call('GET', '/')
        login_csrf = re.search('name="csrf" value="([^"]+)"', body).group(1)
        anonymous = headers['Set-Cookie'].split(';')[0]
        refusal = self.post(anonymous, login_csrf, '/login', role='parent', password='é')
        self.assertEqual((refusal[0], refusal[2]), (403, 'Not applied'))
        self.assertEqual(self.snapshot(), before)
        accepted = self.post(anonymous, login_csrf, '/login', role='parent', password=self.credentials['parent'])
        self.assertEqual(accepted[0], 303)
        signed_in = accepted[1]['Set-Cookie'].split(';')[0]
        signed_csrf = self.proc_csrf(signed_in, 'parent')

        invalid = ['FIXTURE_', 'FIXTURE_\x00', 'FIXTURE_a\n', 'FIXTURE_é',
                   'FIXTURE_a b', 'FIXTURE_a/b', 'FIXTURE_' + 'a' * 121, 'UC_real']
        for i, channel in enumerate(invalid):
            for path, extra in [('/request', {}), ('/decision', {'value': 'allow'})]:
                with self.subTest(channel=repr(channel), path=path):
                    response = self.post(signed_in, signed_csrf, path, revision='0',
                                         key='FIXTURE_invalid_' + str(i), channel=channel, **extra)
                    self.assertEqual((response[0], response[2]), (400, 'Not applied'))
                    self.assertEqual(self.snapshot(), before)
        valid = 'FIXTURE_Az09_-'
        self.assertEqual(self.post(signed_in, signed_csrf, '/request', revision='0', key='FIXTURE_valid', channel=valid)[0], 303)
        self.assertIn(valid, self.state(signed_in)['pending'])
        self.assertEqual(self.post(signed_in, signed_csrf, '/decision', revision='0', key='FIXTURE_valid_decision', channel=valid, value='allow')[0], 303)
        self.assertEqual(self.state(signed_in)['decisions'][valid], 'allow')

    def test_boundary_actions_ack_and_restart(self):
        parent, csrf = self.login('parent')
        other, other_csrf = self.login('other')
        tv, tv_csrf = self.login('tv')
        self.assertIn('whole channel and all future uploads', self.call('GET', '/', cookie=parent)[2])
        start = self.state(parent)
        mutations = [('/request', {'channel':'FIXTURE_A'}), ('/decision', {'channel':'FIXTURE_A','value':'allow'}), ('/decision', {'channel':'FIXTURE_A','value':'deny'}), ('/access', {'value':'on'}), ('/access', {'value':'off'})]
        for i, (path, fields) in enumerate(mutations):
            args = {'revision':'0', 'key':'FIXTURE_refuse'+str(i), **fields}
            self.assertEqual(self.post(None, '', path, **args)[0], 403)
            self.assertEqual(self.post(other, other_csrf, path, **args)[0], 403)
            self.assertEqual(self.post(parent, '', path, **args)[0], 403)
            self.assertEqual(self.post(parent, 'wrong', path, **args)[0], 403)
            self.assertEqual(self.call('GET', path, cookie=parent)[0], 404)
            self.assertEqual(self.state(parent), start)
        self.assertEqual(self.call('GET', '/state')[0], 404)
        self.assertNotIn('FIXTURE_A', self.call('GET', '/', cookie=other)[2])
        self.assertEqual(self.call('GET', '/notification', cookie=parent)[0], 200)
        self.assertEqual(self.state(parent), start)
        request = dict(revision='0', key='FIXTURE_request', channel='FIXTURE_A')
        self.assertEqual(self.post(parent, csrf, '/request', **request)[0], 303)
        self.assertEqual(self.post(parent, csrf, '/request', **request)[0], 303)
        self.assertEqual(self.state(parent)['pending'], ['FIXTURE_A'])
        approve = dict(revision='0', key='FIXTURE_approve', channel='FIXTURE_A', value='allow')
        self.assertEqual(self.post(parent, csrf, '/decision', **approve)[0], 303)
        self.assertEqual(self.post(parent, csrf, '/decision', **approve)[0], 303)
        self.assertEqual(self.post(parent, csrf, '/decision', revision='0', key='FIXTURE_conflict', channel='FIXTURE_A', value='deny')[0], 409)
        self.assertEqual(self.state(parent)['revision'], 1)
        self.assertEqual(self.post(parent, csrf, '/tv/ack', revision='1')[0], 403)
        self.assertEqual(self.post(tv, tv_csrf, '/tv/ack', revision='0')[0], 409)
        self.assertEqual(self.post(tv, tv_csrf, '/tv/ack', revision='2')[0], 409)
        self.assertEqual(self.post(tv, tv_csrf, '/tv/ack', revision='1')[0], 200)
        self.assertIn('Confirmed by simulated TV', self.call('GET', '/', cookie=parent)[2])
        self.assertEqual(self.post(parent, csrf, '/access', revision='1', key='FIXTURE_on', value='on')[0], 303)
        self.assertIn('Saved, not yet confirmed', self.call('GET', '/', cookie=parent)[2])
        self.assertEqual(self.post(parent, csrf, '/access', revision='2', key='FIXTURE_off', value='off')[0], 303)
        self.assertEqual(self.post(parent, csrf, '/decision', revision='3', key='FIXTURE_revoke', channel='FIXTURE_A', value='deny')[0], 303)
        self.assertEqual(self.post(tv, tv_csrf, '/tv/ack', revision='4')[0], 200)
        with sqlite3.connect('file:' + self.path + '?mode=ro', uri=True) as db:
            self.assertEqual(db.execute('SELECT revision FROM fixture_ack').fetchone()[0], 4)
        self.stop()
        self.start()
        self.assertEqual(self.call('GET', '/state', cookie=parent)[0], 404)
        parent, csrf = self.login('parent')
        state = self.state(parent)
        self.assertFalse(state['access'])
        self.assertEqual(state['revision'], 4)
        self.assertEqual(state['decisions']['FIXTURE_A'], 'deny')
        self.assertIsNone(state['simulated_ack_revision'])
        self.assertIn('Saved, not yet confirmed', self.call('GET', '/', cookie=parent)[2])

    def test_concurrent_same_revision_http(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        parent, csrf = self.login('parent')
        gate = threading.Barrier(2)
        def submit(value):
            gate.wait(timeout=5)
            return self.post(parent, csrf, '/access', revision='0', key='FIXTURE_race_' + value, value=value)[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(submit, ('on', 'off')))
        self.assertEqual(sorted(results), [303, 409])
        self.assertEqual(self.state(parent)['revision'], 1)

    def test_two_conflicting_actions_same_revision_and_request_replay(self):
        parent, csrf = self.login('parent')
        self.assertEqual(self.post(parent, csrf, '/request', revision='0', key='FIXTURE_add', channel='FIXTURE_B')[0], 303)
        self.assertEqual(self.post(parent, csrf, '/decision', revision='0', key='FIXTURE_deny', channel='FIXTURE_B', value='deny')[0], 303)
        self.assertEqual(self.post(parent, csrf, '/request', revision='0', key='FIXTURE_add', channel='FIXTURE_B')[0], 303)
        self.assertEqual(self.state(parent)['pending'], [])
        self.assertEqual(self.post(parent, csrf, '/decision', revision='0', key='FIXTURE_delayed', channel='FIXTURE_B', value='allow')[0], 409)
        self.assertEqual(self.state(parent)['decisions']['FIXTURE_B'], 'deny')
        self.assertEqual(self.post(parent, csrf, '/decision', revision='1', key='FIXTURE_fresh', channel='FIXTURE_B', value='allow')[0], 303)
        self.assertEqual(self.post(parent, csrf, '/access', revision='1', key='FIXTURE_competing', value='off')[0], 409)
        self.assertEqual(self.state(parent)['revision'], 2)


if __name__ == '__main__':
    unittest.main()
