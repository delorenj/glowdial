"""Disposable FIXTURE-only local policy authority and simulated shell.

Not a YouTube client, transport, player, or security boundary.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing
from dataclasses import dataclass


def _channel(value):
    if not isinstance(value, str) or re.fullmatch(r'FIXTURE_[A-Za-z0-9_-]{1,120}', value) is None:
        raise ValueError('fixture channel required')
    return value


def _dump(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'))


class NotificationAdapter:
    def __init__(self, path=None):
        self.messages = []
        self.path = path
        self.lock = threading.Lock()

    def notify(self):
        with self.lock:
            self.messages.append('new request')
            if self.path is not None:
                with open(self.path, 'a', encoding='utf-8') as out:
                    out.write('new request\n')


class IdentityAdapter:
    def __init__(self, catalog, clock=time.monotonic, max_age=10):
        self.catalog, self.clock, self.max_age = catalog, clock, max_age
        self.results = {}

    def verify(self, video):
        try:
            result = self.results.get(video)
            expected = self.catalog.get(video)
            if not expected or not result:
                return None
            channel, verified, observed = result
            now = self.clock()
            if any(type(n) not in (int, float) or not math.isfinite(n) for n in (now, observed, self.max_age)):
                return None
            age = now - observed
            if verified is not True or self.max_age < 0 or not math.isfinite(age) or age < 0 or age > self.max_age or channel != expected:
                return None
            return _channel(channel)
        except (TypeError, ValueError, OverflowError):
            return None


class PlayerAdapter:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.events = []
        self.video = self.audio = False

    def record(self, event):
        self.events.append((event, self.clock()))

    def create(self):
        self.record('create')

    def prepare(self):
        self.record('prepare')

    def start(self):
        self.video = self.audio = True
        self.record('start')

    def stop(self):
        self.video = self.audio = False
        self.record('observed-simulation-stop')
        self.record('clock')


class Authority:
    """Independent connections serialize writes; callbacks are test-only crash points."""
    NOTIFICATION_ATTEMPTS = 3
    def __init__(self, path, notifier=None, clock=time.monotonic):
        self.path, self.notifier, self.clock = path, notifier or NotificationAdapter(), clock
        self.epoch = secrets.token_hex(16)
        self.key = secrets.token_bytes(32)
        self.events = []
        self.permits = {}
        self.permit_lock = threading.RLock()
        with closing(self.connect()) as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL CHECK(revision>=0), access INTEGER NOT NULL CHECK(access IN (0,1)), off_revision INTEGER NOT NULL DEFAULT 0);
            INSERT OR IGNORE INTO state(id,revision,access) VALUES (1,0,0);
            CREATE TABLE IF NOT EXISTS decisions (channel TEXT PRIMARY KEY CHECK(channel GLOB 'FIXTURE_*'), decision TEXT NOT NULL CHECK(decision IN ('allow','deny')), denied_revision INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS pending (channel TEXT PRIMARY KEY CHECK(channel GLOB 'FIXTURE_*'));
            CREATE TABLE IF NOT EXISTS notification_delivery (
                channel TEXT PRIMARY KEY REFERENCES pending(channel) ON DELETE CASCADE,
                attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
                delivered INTEGER NOT NULL DEFAULT 0 CHECK(delivered IN (0,1))
            );
            CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, payload TEXT NOT NULL, result TEXT NOT NULL);
            ''')
            # Existing databases predate delivery receipts: do not guess whether
            # their pending requests already emitted an alert.
            db.execute('INSERT OR IGNORE INTO notification_delivery(channel,attempts) SELECT channel,3 FROM pending')

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.execute('PRAGMA foreign_keys=ON')
        return db

    @staticmethod
    def _state(db):
        rev, access = db.execute('SELECT revision, access FROM state WHERE id=1').fetchone()
        return {'revision': rev, 'access': bool(access), 'decisions': dict(db.execute('SELECT channel, decision FROM decisions')), 'pending': [r[0] for r in db.execute('SELECT channel FROM pending ORDER BY channel')]}

    def state(self):
        with closing(self.connect()) as db:
            db.execute('BEGIN')
            result = self._state(db)
            db.commit()
            return result

    def request(self, channel, key=None, expected_revision=None, hook=lambda _: None):
        channel = _channel(channel)
        payload = _dump([expected_revision, 'request', channel])
        db = self.connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            if key is not None:
                if not isinstance(key, str) or not key:
                    raise ValueError('idempotency key required')
                prior = db.execute('SELECT payload,result FROM actions WHERE id=?', (key,)).fetchone()
                if prior:
                    result = json.loads(prior[1]) if prior[0] == payload else {'applied': False}
                    db.commit()
                    return result
                if self._state(db)['revision'] != expected_revision:
                    result = {'applied': False}
                    db.execute('INSERT INTO actions VALUES (?,?,?)', (key, payload, _dump(result)))
                    db.commit()
                    return result
            decision = db.execute('SELECT decision FROM decisions WHERE channel=?', (channel,)).fetchone()
            created = False
            if decision is None:
                created = db.execute('INSERT OR IGNORE INTO pending(channel) VALUES (?)', (channel,)).rowcount == 1
                if created:
                    db.execute('INSERT INTO notification_delivery(channel) VALUES (?)', (channel,))
            result = {'applied': True, 'created': created}
            if key is not None:
                db.execute('INSERT INTO actions VALUES (?,?,?)', (key, payload, _dump(result)))
            hook('writes_before_commit')
            db.commit()
            hook('committed_before_delivery')
        finally:
            db.close()
        if created:
            self.retry_notification(channel)
        return result if key is not None else created

    def retry_notification(self, channel, hook=lambda _: None):
        """One explicit attempt; reserve durably before calling the local stub."""
        channel = _channel(channel)
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            changed = db.execute('''UPDATE notification_delivery SET attempts=attempts+1
                WHERE channel=? AND delivered=0 AND attempts<?''',
                (channel, self.NOTIFICATION_ATTEMPTS)).rowcount
            db.commit()
        if not changed:
            return False
        hook('reserved')
        try:
            self.notifier.notify()
        except Exception:
            return False
        hook('effect_before_receipt')
        with closing(self.connect()) as db:
            db.execute('UPDATE notification_delivery SET delivered=1 WHERE channel=?', (channel,))
        return True

    def mutate(self, key, expected_revision, kind, value, channel=None, hook=lambda _: None):
        if not isinstance(key, str) or not key:
            raise ValueError('idempotency key required')
        if kind == 'decision':
            _channel(channel)
            if value not in ('allow', 'deny'):
                raise ValueError('invalid decision')
        elif kind == 'access':
            if type(value) is not bool or channel is not None:
                raise ValueError('invalid access')
        else:
            raise ValueError('invalid action')
        payload = _dump([expected_revision, kind, value, channel])
        db = self.connect()
        try:
            hook('before_transaction')
            db.execute('BEGIN IMMEDIATE')
            prior = db.execute('SELECT payload,result FROM actions WHERE id=?', (key,)).fetchone()
            if prior:
                if prior[0] != payload:
                    result = {'applied': False, 'reason': 'key conflict', 'state': self._state(db)}
                else:
                    result = json.loads(prior[1])
                db.commit()
                return result
            current = self._state(db)
            if current['revision'] != expected_revision:
                result = {'applied': False, 'reason': 'not applied', 'state': current}
            else:
                revision = current['revision'] + 1
                if kind == 'decision':
                    db.execute('INSERT INTO decisions(channel,decision) VALUES (?,?) ON CONFLICT(channel) DO UPDATE SET decision=excluded.decision', (channel, value))
                    if value == 'deny':
                        db.execute('UPDATE decisions SET denied_revision=? WHERE channel=?', (revision, channel))
                    db.execute('DELETE FROM pending WHERE channel=?', (channel,))
                else:
                    db.execute('UPDATE state SET access=? WHERE id=1', (int(value),))
                    if not value:
                        db.execute('UPDATE state SET off_revision=? WHERE id=1', (revision,))
                db.execute('UPDATE state SET revision=? WHERE id=1', (revision,))
                result = {'applied': True, 'state': self._state(db)}
            db.execute('INSERT INTO actions VALUES (?,?,?)', (key, payload, _dump(result)))
            hook('writes_before_commit')
            db.commit()
            hook('committed_before_publish')
            if result['applied']:
                self.events.append(('committed-intent', self.clock(), result['state']['revision']))
            hook('published_before_response')
            return result
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _sign(self, payload):
        return hmac.new(self.key, _dump(payload).encode(), hashlib.sha256).hexdigest()

    def lease(self, nonce, duration):
        if not 0 < duration <= 30:
            raise ValueError('invalid duration')
        state = self.state()
        issued = self.clock()
        body = {'nonce': nonce, 'revision': state['revision'], 'access': state['access'], 'issued': issued, 'duration': duration, 'expiry': issued + duration, 'epoch': self.epoch}
        return body, self._sign(body)

    def valid(self, body, signature):
        return body.get('epoch') == self.epoch and hmac.compare_digest(self._sign(body), signature)

    def issue_permit(self, identity, video, channel, revision, lease_epoch, deadline):
        if lease_epoch != self.epoch or self.clock() >= deadline or identity.verify(video) != channel:
            return None
        db = self.connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            state = self._state(db)
            if (lease_epoch != self.epoch or self.clock() >= deadline or identity.verify(video) != channel
                    or not state['access'] or state['revision'] != revision or state['decisions'].get(channel) != 'allow'):
                db.commit()
                return None
            token = secrets.token_hex(16)
            with self.permit_lock:
                self.permits[token] = (channel, revision, lease_epoch, deadline)
            db.commit()
            return token
        finally:
            db.close()

    def end_permit(self, token):
        with self.permit_lock:
            self.permits.pop(token, None)

    @staticmethod
    def _permitted(db, permit):
        """Whether committed state still allows a permit; call inside a transaction.

        A later OFF or denial of this channel ends the permit for good, even if
        since reversed. Unrelated changes do not.
        """
        row = db.execute("SELECT s.access, s.off_revision, d.decision, d.denied_revision FROM state s JOIN decisions d ON d.channel=? WHERE s.id=1", (permit[0],)).fetchone()
        return bool(row and row[0] and row[2] == 'allow' and permit[1] >= max(row[1], row[3]))

    def renew_permit(self, token, epoch, deadline):
        # Same order as confirm: a committed OFF or denial cannot be renewed past.
        db = self.connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            with self.permit_lock:
                permit = self.permits.get(token)
                now = self.clock()
                ok = bool(permit and permit[2] == self.epoch and epoch == self.epoch and math.isfinite(now)
                          and now < permit[3] and now < deadline and self._permitted(db, permit))
                if ok:
                    self.permits[token] = (permit[0], permit[1], epoch, deadline)
                else:
                    self.permits.pop(token, None)
            db.commit()
            return ok
        finally:
            db.close()

    def confirm(self, token, nonce):
        # BEGIN IMMEDIATE serializes confirmation with parent writes.
        db = self.connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            with self.permit_lock:
                permit = self.permits.get(token)
                now = self.clock()
                if permit and (permit[2] != self.epoch or not math.isfinite(now) or now >= permit[3]):
                    self.permits.pop(token, None)
                    permit = None
                ok = bool(permit and self._permitted(db, permit))
            db.commit()
            return {'nonce': nonce, 'ok': ok}
        finally:
            db.close()


class ParentBoundary:
    DISCLOSURE = 'Approval covers the whole channel and all future uploads.'
    def __init__(self, authority):
        self.authority = authority

    def submit(self, method, authenticated, authorized, csrf, key, revision, kind, value, channel=None):
        if not authenticated or not authorized:
            # Household state is only for the parent; a refusal must not disclose it.
            return {'applied': False, 'reason': 'not applied'}
        if method != 'POST' or csrf != 'FIXTURE_CSRF':
            return {'applied': False, 'reason': 'not applied', 'state': self.authority.state()}
        return self.authority.mutate(key, revision, kind, value, channel)

    def preview(self):
        return self.DISCLOSURE


@dataclass
class Permit:
    video: str
    channel: str
    revision: int
    token: str
    live: bool = True


class Shell:
    def __init__(self, authority, identity, player, clock=time.monotonic, maximum=30, margin=0.01, stop_latency=0):
        if not 0 < maximum <= 30 or not .01 <= margin < 1 or stop_latency < 0:
            raise ValueError('invalid lease settings')
        self.authority, self.identity, self.player, self.clock = authority, identity, player, clock
        self.maximum, self.margin, self.stop_latency = maximum, margin, stop_latency
        self.state = None
        self.deadline = None
        self.pending_lease = None
        self.lease_epoch = None
        self.permit = None
        self.connected = True
        self.lock = threading.RLock()
        self.events = []

    def stop(self, reason):
        if self.permit:
            self.permit.live = False
            self.authority.end_permit(self.permit.token)
        self.events.append(('invalidate', reason, self.clock()))
        self.events.append(('disarm', reason, self.clock()))
        self.player.stop()
        self.events.append(('stopped', reason, self.clock()))

    def apply(self, state):
        with self.lock:
            if self.state and state['revision'] < self.state['revision']:
                return False
            old = self.state
            if old and state['revision'] == old['revision']:
                return state == old
            gap = old is not None and state['revision'] != old['revision'] + 1
            affected = self.permit and (not state['access'] or state['decisions'].get(self.permit.channel) != 'allow')
            if gap or affected or not state['access']:
                self.stop('state')
                self.deadline = None
            self.state = state
            self.events.append(('ack', state['revision'], self.clock()))
            return True

    def disconnect(self):
        with self.lock:
            self.connected = False
            self.pending_lease = None
            self.deadline = None
            self.stop('disconnect')

    def lease_request(self):
        with self.lock:
            self.tick()
            nonce = secrets.token_hex(16)
            self.pending_lease = (nonce, self.clock())
            return nonce

    def accept_lease(self, body, signature):
        with self.lock:
            self.tick()
            pending = self.pending_lease
            if not self.connected or not pending or body.get('nonce') != pending[0] or not self.authority.valid(body, signature):
                return False
            self.pending_lease = None
            duration = body.get('duration', 0)
            if not isinstance(duration, (int, float)) or not 0 < duration <= self.maximum or body.get('expiry') != body.get('issued') + duration:
                return False
            if not self.state or body['revision'] < self.state['revision']:
                return False
            if body['revision'] > self.state['revision']:
                self.stop('newer lease')
                self.deadline = None
                return False
            deadline = pending[1] + duration * (1 - self.margin)
            if not body['access'] or not self.state['access'] or self.clock() + self.stop_latency >= deadline:
                return False
            if self.permit and self.permit.live and not self.authority.renew_permit(self.permit.token, body['epoch'], deadline):
                self.stop('permit expired')
            self.deadline = deadline
            self.lease_epoch = body['epoch']
            return True

    def tick(self):
        with self.lock:
            if self.deadline is not None and (self.lease_epoch != self.authority.epoch or self.clock() + self.stop_latency >= self.deadline):
                self.stop('lease')
                self.deadline = None

    def select(self, video):
        with self.lock:
            self.stop('new selection')
            channel = self.identity.verify(video)
            if channel is None or not self.connected or self.lease_epoch != self.authority.epoch or not self.state or not self.state['access'] or self.deadline is None or self.clock() + self.stop_latency >= self.deadline:
                return False
            decision = self.state['decisions'].get(channel)
            if decision is None:
                self.authority.request(channel)
                return False
            if decision != 'allow':
                return False
            token = self.authority.issue_permit(self.identity, video, channel, self.state['revision'], self.lease_epoch, self.deadline)
            if token is None:
                return False
            self.permit = Permit(video, channel, self.state['revision'], token)
            return True

    def _live(self):
        return bool(self.connected and self.lease_epoch == self.authority.epoch and self.permit and self.permit.live and self.deadline is not None and self.clock() + self.stop_latency < self.deadline and self.identity.verify(self.permit.video) == self.permit.channel)

    def _permitted(self):
        # Ask the service too: it may have committed a change this shell has not applied.
        if not self._live():
            return False
        nonce = secrets.token_hex(16)
        reply = self.authority.confirm(self.permit.token, nonce)
        return bool(reply['ok'] and reply['nonce'] == nonce and self._live())

    def load(self):
        with self.lock:
            if not self._permitted():
                self.stop('invalid load')
                return False
            self.player.create()
            if not self._permitted():
                self.stop('invalid prepare')
                return False
            self.player.prepare()
            return True

    def start(self, window=1, hook=lambda: None):
        if not 0 < window <= 1:
            raise ValueError('invalid confirmation window')
        with self.lock:
            if not self._live():
                self.stop('invalid start')
                return False
            if self.permit is None:
                return False
            nonce, sent = secrets.token_hex(16), self.clock()
            reply = self.authority.confirm(self.permit.token, nonce)
            hook()
            if not reply['ok'] or reply['nonce'] != nonce or self.clock() - sent > window or not self._live():
                self.stop('confirmation')
                return False
            self.player.start()
            return True
