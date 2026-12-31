"""Run isolated FIXTURE checks; invoke only in the documented container."""
import os
import socket
import sqlite3
import sys
import tempfile
import unittest

from fixtures.policy import Authority


def inventory(phase):
    interfaces = socket.if_nameindex()
    print('FIXTURE', phase, 'interfaces', interfaces, flush=True)
    if interfaces != [(1, 'lo')]:
        raise RuntimeError('unexpected network interface')
    with open('/proc/net/route', encoding='ascii') as f:
        routes = f.read().splitlines()
    print('FIXTURE', phase, 'route entries', len(routes) - 1, flush=True)
    if len(routes) != 1:
        raise RuntimeError('unexpected IPv4 route')
    for name in ('tcp', 'tcp6', 'udp', 'udp6', 'unix'):
        with open('/proc/net/' + name, encoding='ascii') as f:
            entries = f.read().splitlines()[1:]
        print('FIXTURE', phase, name, 'socket entries', len(entries), flush=True)
        # Closed loopback HTTP connections remain in TIME_WAIT after the service exits.
        # No active listener or connection is allowed at either boundary.
        if name == 'tcp':
            for entry in entries:
                fields = entry.split()
                if fields[3] != '06' or not all(part.startswith('0100007F:') for part in fields[1:3]):
                    raise RuntimeError('unexpected TCP socket')
        elif entries:
            raise RuntimeError('unexpected socket')


def main():
    inventory('before')
    print('FIXTURE configured identities FIXTURE_A FIXTURE_B; videos FIXTURE_video FIXTURE_future FIXTURE_b; credential FIXTURE_CSRF', flush=True)
    print('FIXTURE notifier local recorder only; HTTP service tests use loopback; no browser, emulator, ADB, physical tooling or media', flush=True)
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
        path = os.path.join(d, 'new.sqlite')
        if os.path.exists(path):
            raise RuntimeError('database not new')
        a = Authority(path)
        state = a.state()
        print('FIXTURE initial database', state, flush=True)
        if state != {'revision': 0, 'access': False, 'decisions': {}, 'pending': []}:
            raise RuntimeError('initial database not empty and OFF')
        with sqlite3.connect('file:' + path + '?mode=ro', uri=True) as db:
            print('FIXTURE independent readback', db.execute('SELECT revision,access FROM state').fetchone(), flush=True)
    suite = unittest.TestSuite([
        unittest.defaultTestLoader.loadTestsFromName('fixtures.test_policy'),
        unittest.defaultTestLoader.loadTestsFromName('fixtures.test_delivery'),
        unittest.defaultTestLoader.loadTestsFromName('fixtures.test_service'),
    ])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    inventory('after')
    if not result.wasSuccessful():
        sys.exit(1)


if __name__ == '__main__':
    main()
