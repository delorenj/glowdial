"""Isolated loopback FIXTURE service. Never expose outside a disposable sandbox."""
import html
import hmac
import json
import secrets
import sqlite3
import sys
from http import cookies
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from fixtures.policy import Authority, ParentBoundary, _channel


def esc(value):
    return html.escape(str(value), quote=True)


STYLE = '''<style>
:root { color-scheme: light; font: 16px/1.5 system-ui,sans-serif; color:#172c35; background:#edf3f4 }
* { box-sizing:border-box } body { margin:0 } main { max-width:42rem; margin:auto; padding:1.25rem }
h1 { font-size:1.7rem; margin:.25rem 0 } h2 { font-size:1.2rem; margin:1.8rem 0 .5rem }
p { margin:.5rem 0 } .notice { background:#d9e9ec; padding:1rem; border-radius:.5rem }
section { border-top:1px solid #a5bbc0; margin-top:1.4rem } form { margin:.6rem 0 }
button,input { font:inherit; min-height:2.8rem; padding:.5rem .75rem; border:1px solid #53717a; border-radius:.35rem }
button { background:#174e5c; color:white; cursor:pointer } button.secondary { background:white; color:#173c46 }
input { max-width:100%; background:white; color:#172c35 } label { display:block; font-weight:600 }
.actions { display:flex; flex-wrap:wrap; gap:.5rem } li { margin:1rem 0 } :focus-visible { outline:3px solid #b55700; outline-offset:2px }
</style>'''


class FixtureServer(HTTPServer):
    def __init__(self, db_path, credentials, port=0):
        self.authority = Authority(db_path)
        self.credentials = credentials
        self.sessions = {}
        self.epoch = secrets.token_hex(16)
        with sqlite3.connect(db_path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS fixture_ack (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, epoch TEXT NOT NULL)')
        super().__init__(('127.0.0.1', port), Handler)

    def ack(self):
        with sqlite3.connect(self.authority.path) as db:
            row = db.execute('SELECT revision,epoch FROM fixture_ack WHERE id=1').fetchone()
        return row if row else None


class Handler(BaseHTTPRequestHandler):
    server_version = 'Fixture'

    def log_message(self, *_):
        pass

    def reply(self, code, body, cookie=None, location=None, content_type='text/html; charset=utf-8'):
        data = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        if cookie:
            self.send_header('Set-Cookie', 'fixture_session=' + cookie + '; HttpOnly; SameSite=Strict; Path=/')
        if location:
            self.send_header('Location', location)
        self.end_headers()
        self.wfile.write(data)

    def session(self):
        jar = cookies.SimpleCookie()
        try:
            jar.load(self.headers.get('Cookie', ''))
            token = jar['fixture_session'].value
        except (KeyError, cookies.CookieError):
            return None
        return self.server.sessions.get(token)

    def host_ok(self):
        return self.headers.get('Host') == '127.0.0.1:' + str(self.server.server_port)

    def doc(self, body):
        return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Glowdial fixture</title>' + STYLE + '<main>' + body + '</main></html>'

    def hidden(self, csrf, revision=None):
        fields = '<input type="hidden" name="csrf" value="' + esc(csrf) + '">'
        if revision is not None:
            fields += '<input type="hidden" name="revision" value="' + str(revision) + '"><input type="hidden" name="key" value="' + secrets.token_urlsafe(24) + '">'
        return fields

    def login_page(self):
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        self.server.sessions[token] = {'role': 'anonymous', 'csrf': csrf}
        body = '<h1>Fixture sign in</h1><p>Simulation only. Use credentials generated for this run.</p><form method="post" action="/login">' + self.hidden(csrf) + '<label for="role">Role</label><select id="role" name="role"><option>parent</option><option>other</option><option>tv</option></select><label for="password">Run credential</label><input id="password" name="password" type="password" required autocomplete="off"><p><button>Sign in</button></p></form>'
        self.reply(200, self.doc(body), token)

    def page(self, session, message=''):
        state = self.server.authority.state()
        rev = state['revision']
        ack = self.server.ack()
        confirmed = ack == (rev, self.server.epoch)
        status = 'Confirmed by simulated TV for this revision.' if confirmed else 'Saved, not yet confirmed by the TV.'
        fields = self.hidden(session['csrf'], rev)
        body = '<p>FIXTURE · local simulation</p><h1>Channel controls</h1><div class="notice"><strong>Viewing intent: ' + ('ON' if state['access'] else 'OFF') + '</strong><p>' + status + '</p><p>Simulation only; confirmation does not prove audio stopped.</p></div>'
        if message:
            body += '<p role="alert">' + esc(message) + '</p>'
        body += '<section><h2>Viewing access</h2><div class="actions">'
        for value in ('on', 'off'):
            body += '<form method="post" action="/access">' + self.hidden(session['csrf'], rev) + '<input type="hidden" name="value" value="' + value + '"><button>Turn ' + value.upper() + '</button></form>'
        body += '</div><p>Changing access never starts playback.</p></section><section><h2>Channel requests</h2><p>' + ParentBoundary.DISCLOSURE + '</p>'
        body += '<form method="post" action="/request">' + fields + '<label for="channel">Add a synthetic channel request</label><input id="channel" name="channel" placeholder="FIXTURE_channel" required><button>Add request</button></form>'
        channels = sorted(set(state['pending']) | set(state['decisions']))
        if not channels:
            body += '<p>No requests or decisions yet.</p>'
        else:
            body += '<ul>'
            for channel in channels:
                body += '<li><strong>' + esc(channel) + '</strong> — ' + esc('pending' if channel in state['pending'] else state['decisions'][channel]) + '<div class="actions">'
                for value, label in [('allow', 'Approve'), ('deny', 'Deny'), ('deny', 'Revoke')]:
                    body += '<form method="post" action="/decision">' + self.hidden(session['csrf'], rev) + '<input type="hidden" name="channel" value="' + esc(channel) + '"><input type="hidden" name="value" value="' + value + '"><button class="secondary">' + label + '</button></form>'
                body += '</div></li>'
            body += '</ul>'
        return self.doc(body + '</section>')

    def do_GET(self):
        if not self.host_ok():
            return self.reply(400, 'Bad request')
        path = urlsplit(self.path).path
        session = self.session()
        if path in ('/', '/notification', '/preview'):
            if session and session['role'] == 'parent':
                return self.reply(200, self.page(session))
            return self.login_page()
        if path == '/session' and session and session['role'] in ('parent', 'other', 'tv'):
            return self.reply(200, json.dumps({'csrf': session['csrf']}), content_type='application/json')
        if path == '/state' and session and session['role'] == 'parent':
            state = self.server.authority.state()
            ack = self.server.ack()
            state['simulated_ack_revision'] = ack[0] if ack and ack[1] == self.server.epoch else None
            return self.reply(200, json.dumps(state), content_type='application/json')
        return self.reply(404, 'Not found')

    def do_POST(self):
        if not self.host_ok():
            return self.reply(400, 'Bad request')
        origin = self.headers.get('Origin')
        if origin and origin != 'http://127.0.0.1:' + str(self.server.server_port):
            return self.reply(403, 'Not applied')
        session = self.session()
        try:
            size = int(self.headers.get('Content-Length', '-1'))
            if not 0 <= size <= 8192 or self.headers.get_content_type() != 'application/x-www-form-urlencoded':
                raise ValueError()
            parsed = parse_qs(self.rfile.read(size).decode('utf-8'), keep_blank_values=True, strict_parsing=True, max_num_fields=20)
            if any(len(v) != 1 for v in parsed.values()):
                raise ValueError()
            form = {k: v[0] for k, v in parsed.items()}
        except (ValueError, UnicodeError):
            return self.reply(400, 'Not applied')
        if not session or not hmac.compare_digest(session['csrf'].encode('utf-8'), form.get('csrf', '').encode('utf-8')):
            return self.reply(403, 'Not applied')
        path = urlsplit(self.path).path
        if path == '/login':
            role = form.get('role', '')
            password = form.get('password', '')
            if role not in self.server.credentials or not hmac.compare_digest(self.server.credentials[role].encode('utf-8'), password.encode('utf-8')):
                return self.reply(403, 'Not applied')
            token = secrets.token_urlsafe(32)
            self.server.sessions[token] = {'role': role, 'csrf': secrets.token_urlsafe(32)}
            return self.reply(303, '', token, '/')
        if path == '/tv/ack':
            if session['role'] != 'tv':
                return self.reply(403, 'Not applied')
            try:
                revision = int(form['revision'])
            except (KeyError, ValueError):
                return self.reply(400, 'Not applied')
            state = self.server.authority.state()
            if revision != state['revision']:
                return self.reply(409, 'Not applied')
            # Acknowledgement is a simulated TV assertion, not an audio observation.
            with sqlite3.connect(self.server.authority.path) as db:
                db.execute('INSERT INTO fixture_ack VALUES (1,?,?) ON CONFLICT(id) DO UPDATE SET revision=excluded.revision,epoch=excluded.epoch', (revision, self.server.epoch))
            return self.reply(200, 'Simulated TV acknowledgement saved')
        if session['role'] != 'parent':
            return self.reply(403, 'Not applied')
        if path not in ('/request', '/decision', '/access'):
            return self.reply(404, 'Not found')
        try:
            revision = int(form['revision'])
            key = form['key']
            if not key or len(key) > 128:
                raise ValueError()
            if path == '/request':
                channel = _channel(form['channel'])
                result = self.server.authority.request(channel, key, revision)
            elif path == '/decision':
                result = self.server.authority.mutate(key, revision, 'decision', form['value'], form['channel'])
            else:
                if form['value'] not in ('on', 'off'):
                    raise ValueError()
                result = self.server.authority.mutate(key, revision, 'access', form['value'] == 'on')
        except (KeyError, ValueError):
            return self.reply(400, 'Not applied')
        if not result['applied']:
            return self.reply(409, self.page(session, 'Not applied: state changed. Review and try again.'))
        return self.reply(303, '', location='/')


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python -m fixtures.service NEW_DATABASE_PATH')
    import os
    path = sys.argv[1]
    # A restart may reopen this run's database; the caller must create it in tmpfs.
    if not os.path.realpath(path).startswith(os.path.realpath(os.environ['TMPDIR']) + os.sep):
        raise SystemExit('database must be in run directory')
    credentials = {role: 'FIXTURE_' + secrets.token_urlsafe(24) for role in ('parent', 'other', 'tv')}
    server = FixtureServer(path, credentials)
    print(json.dumps({'port': server.server_port, 'credentials': credentials}), flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()
