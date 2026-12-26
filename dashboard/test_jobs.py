"""Run: python3 test_jobs.py. Background jobs, questions on the phone, the look around, memory and the calendar, all with stand-ins. Nothing real is sent."""
import os
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
import json, os, re, subprocess, tempfile, threading, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
tmp = Path(tempfile.mkdtemp()); calls, taps, cal = [], {}, {}
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def any(self):
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0)); calls.append((self.command, self.path, body.decode()))
        out, code = b'{}', 200
        if '/dav/' in self.path:
            code = 207 if self.command == 'REPORT' else 201; out = b''
            if self.command == 'PUT': cal[self.path] = body.decode()
            if self.command == 'REPORT': out = ('<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">' + ''.join(f'<d:response><d:href>{p}</d:href><d:propstat><d:prop><d:getetag>"1"</d:getetag><c:calendar-data>{t}</c:calendar-data></d:prop></d:propstat></d:response>' for p, t in cal.items()) + '</d:multistatus>').encode()
        elif self.path == '/users/@me/channels': out = b'{"id": "77"}'
        elif self.path.endswith('/messages'): out = json.dumps({'id': str(len(calls))}).encode()
        elif 'reactions' in self.path and self.command == 'GET': out = json.dumps([{'id': i} for i in taps.get('yes' if '%E2%9C%85' in self.path else 'no', [])]).encode()
        self.send_response(code); self.send_header('Content-Length', str(len(out))); self.end_headers(); self.wfile.write(out)
    do_GET = do_POST = do_PUT = do_REPORT = any
fake = ThreadingHTTPServer(('127.0.0.1', 0), Fake); threading.Thread(target=fake.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{fake.server_address[1]}'
(tmp / 'env').write_text('DISCORD_BOT_TOKEN=tok\nDISCORD_ALLOWED_USERS=42,43\n'); (tmp / 'mem/memories').mkdir(parents=True)
os.environ.update(OCTAVIAN_STORE=str(tmp), OCTAVIAN_APPLY=str(tmp / 'apply'), OCTAVIAN_SUITE=str(tmp / 'suite'), OCTAVIAN_ENV=str(tmp / 'env'), OCTAVIAN_DISCORD=base, OCTAVIAN_PROFILE=str(tmp / 'mem'), OCTAVIAN_INBOX=str(tmp / 'Inbox.md'), OCTAVIAN_LOG=str(tmp / 'log.md'))
import jobs, mail, memory, phone, suite
said = lambda: [json.loads(b)['content'] for m, p, b in calls if m == 'POST' and p.endswith('/messages')]

# hands.py, as he runs it. Its calendar is the stand-in.
PY = str(Path.home() / '.hermes/profiles/octavian/brief-venv/bin/python')
hands = lambda *a, text='': subprocess.run([PY, '-c', f'import sys; sys.path.insert(0, {str(Path(__file__).resolve().parent.parent)!r}); import morning_brief; morning_brief.secret = lambda s: "pw"; sys.argv = ["hands.py"] + sys.argv[1:]; import runpy; runpy.run_path({str(Path(__file__).resolve().parent.parent / "hands.py")!r}, run_name="__main__")', *a], input=text, capture_output=True, text=True, env={**os.environ, 'OCTAVIAN_DAV': f'{base}/dav/'})
r = hands('event', 'Study MAT187', '2026-12-28 14:00', '2026-12-28 15:30', 'Bahen'); assert 'Added' in r.stdout, r
assert 'SUMMARY:Study MAT187' in [*cal.values()][0] and '20261228T140000' in [*cal.values()][0]
r = hands('move', 'mat187', '2026-12-28', '2026-12-29 10:00'); assert 'Moved' in r.stdout and '20261229T100000' in [*cal.values()][0] and '20261229T113000' in [*cal.values()][0], (r, cal)
cal['/dav/2.ics'] = 'BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\nUID:2\nSUMMARY:Gym\nDTSTART:20261228T100000Z\nRRULE:FREQ=DAILY\nEND:VEVENT\nEND:VCALENDAR'
before = dict(cal); assert 'repeats' in hands('move', 'Gym', '2026-12-28', '2026-12-29 10:00').stderr and hands('event', 'x', '2026-12-28 15:00', '2026-12-28 14:00').returncode and cal == before, 'nothing changes when it says no'
assert 'NOT sent' in hands('send', 'ann@x.com', 'Hello', text='Hi Ann').stdout and hands('send', 'a@x.com, b@x.com', 'Hello', text='x').returncode
hands('job', 'Find five summer schools')

# A job: goes on by itself, asks, is answered, and is done
state = {}
def ask(method, path, body=None):
    if path == '/v1/runs': state.update(run='run_1', body=body, n=state.get('n', 0) + 1); return {'run_id': 'run_1'}
    state.setdefault('other', []).append((method, path, body)); return {}
now_is = {'status': 'running'}
run_state = lambda run: now_is
model = lambda: {'provider': 'p', 'model': 'm'}
turn = lambda: jobs.work(ask, run_state, model)
turn(); [(id, j)] = jobs.load().items()
assert j['state'] == 'working' and state['body']['input'] == 'Find five summer schools' and state['body']['model'] == 'm' and state['body']['session_id'] == f'job-{id}'
now_is = {'status': 'completed', 'output': 'Two so far.\nJOB GOES ON'}; turn(); assert state['n'] == 2 and state['body']['input'].startswith('Go on')
now_is = {'status': 'completed', 'output': 'Which country?\n\nJOB ASKS.'}; turn(); assert jobs.load()[id]['state'] == 'asks' and 'Which country?' in said()[-1]
assert jobs.do(ask, id, 'say', ' ') == {'error': 'That does not fit now.'} and jobs.do(ask, id, 'say', 'Canada') == {'ok': True}
now_is = {'status': 'lost'}; turn(); turn(); assert jobs.load()[id]['state'] == 'working', 'a restart of Hermes does not end it'
now_is = {'status': 'completed', 'output': 'Here are five.\n**JOB DONE**'}; turn(); assert jobs.load()[id]['last'] == 'Here are five.' and 'Done' in said()[-1]
b = jobs.add('loops'); now_is = {'status': 'completed', 'output': 'hm'}
for _ in range(20): turn()
assert jobs.load()[b]['state'] == 'asks' and jobs.load()[b]['rounds'] == jobs.ROUNDS, 'never forever'
c = jobs.add('breaks'); now_is = {'status': 'failed'}
for _ in range(6): turn()
assert jobs.load()[c]['state'] == 'failed' and jobs.FILE.stat().st_mode & 0o77 == 0
s = jobs.add('stop me'); now_is = {'status': 'running'}; turn(); jobs.do(ask, s, 'stop'); now_is = {'status': 'cancelled'}; turn(); assert jobs.load()[s]['state'] == 'stopped' and state['other'][-1][1] == '/v1/runs/run_1/stop'

# The email waits. Only Myst's own tap sends it, once.
sent = []; mail.send = lambda msg: sent.append(msg)
now_is = {'status': 'running'}
q = jobs.questions(run_state, None); [mid] = q; assert 'ann@x.com' in q[mid]['what'] and 'Hi Ann' in q[mid]['text']
jobs.ring(ask, q); n = len(said()); assert jobs._asked[mid]['phone'] is None, 'the page comes first'
jobs._asked[mid]['at'] -= 99; jobs.ring(ask, q); assert len(said()) == n + 1 and 'Hi Ann' in said()[-1]
taps['yes'] = ['1']; jobs.ring(ask, q); assert not sent, 'the bot\'s own mark, or a stranger, is not a yes'
taps['yes'] = ['1', '42']; taps['no'] = ['42']; assert phone.answer('5') == 'no', 'both means no'
taps['no'] = []; jobs.ring(ask, q); assert len(sent) == 1 and sent[0]['To'] == 'ann@x.com' and sent[0]['Subject'] == 'Hello' and not jobs.questions(run_state, None)
assert jobs.settle(ask, mid, q[mid], 'yes') == {'gone': True} and len(sent) == 1, 'never twice'
hands('send', 'ann@x.com', 'Again', text='x'); q = jobs.questions(run_state, None); [mid] = q
def broken(msg): raise OSError
mail.send = broken
try: jobs.settle(ask, mid, q[mid], 'yes'); assert 0
except OSError: assert mid in jobs.questions(run_state, None), 'a failed one still waits'
jobs.settle(ask, mid, q[mid], 'no'); assert not jobs.questions(run_state, None)
now_is = {'status': 'running', 'approvals': [{'prompt_id': 'p1', 'execution_generation': 3, 'description': 'recursive delete', 'command': 'rm -r x' + 'y' * 2000}]}
taps['yes'] = []; q = jobs.questions(run_state, 'run_c'); assert q['p1']['chat'] and q['p1']['generation'] == 3
jobs.ring(ask, q); jobs._asked['p1']['at'] -= 99; jobs.ring(ask, q); taps['yes'] = ['42']; k = len(state['other']); jobs.ring(ask, q); assert 'answer on the dashboard' in said()[-1] and len(state['other']) == k, 'no yes from the phone to what it cannot show'
jobs.settle(ask, 'p1', q['p1'], 'yes'); assert state['other'][-1][2] == {'request_id': 'p1', 'choice': 'once', 'execution_generation': 3}

# The look around
suite.Kept.work = lambda self: None; heard = []
item = {'kind': 'reply', 'line': 'Ann asks about Monday', 'from': 'Ann', 'by': ''}
suite.MAIL.save({'items': {'1': item}}); t = datetime(2026, 12, 24, 15, 0); log = tmp / 'log.md'
mail.think = lambda p: heard.append(p) or '{"tell": true, "text": "Ann wants an answer today."}'
assert jobs.look(t, log, []) == '' and not heard, 'the first look only learns what is old'
assert jobs.look(t, log, []) == '' and not heard, 'nothing new costs nothing'
suite.MAIL.save({'items': {'1': item, '2': {**item, 'line': 'Interview offer'}, '3': {**item, 'kind': 'know', 'line': 'Sale'}}})
assert jobs.look(t, log, [{'day': '2026-12-24', 'from': '15:30', 'title': 'Lab'}, {'day': '2026-12-24', 'from': '19:00', 'title': 'Dinner'}]) and 'Interview offer' in heard[0] and 'Lab' in heard[0] and 'Ann asks about' not in heard[0] and 'Sale' not in heard[0] and 'Dinner' not in heard[0]
assert said()[-1] == 'Ann wants an answer today.' and 'Told him' in log.read_text()

# Memory
(tmp / 'mem/memories/USER.md').write_text('Likes tea\n§\nFirst year\nengineering'); (tmp / 'Inbox.md').write_text('# Inbox\n- 2026-12-21: dropped clipping (from Octavian)\n- 2026-12-22: mine\n')
assert [m['text'] for m in memory.show()] == ['Likes tea', 'First year\nengineering', '2026-12-21: dropped clipping (from Octavian)'], 'his own lines only'
assert memory.change('you', 'Likes tea', 'Likes coffee') == {'ok': True} and memory.change('you', 'Likes tea', '') == {'gone': True}
memory.change('you', 'Likes coffee', ''); memory.change('inbox', '2026-12-21: dropped clipping (from Octavian)', ''); assert (tmp / 'mem/memories/USER.md').read_text() == 'First year\nengineering' and (tmp / 'Inbox.md').read_text() == '# Inbox\n- 2026-12-22: mine\n'
assert memory.change('../x', 'a', 'b') == {'gone': True} and memory.change('inbox', '2026-12-22: mine', '') == {'gone': True}
# The phone's way in: also when the end of the message never arrives
import socket, speech, subprocess, sys, tempfile
home = Path(tempfile.mkdtemp(dir='/tmp')); (home / '.octavian').mkdir(); speech.hear, speech.speak = (lambda f: f'heard {len(f.read())}'), (lambda t, v: f'{v}: {t}'.encode())
speech.lend(lambda: 'lewis', home / '.octavian/speech.sock'); (home / 'in').write_bytes(b'x' * 200_000)
phone = lambda do: (subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / 'phone_voice.py'), do, str(home / 'in'), str(home / 'out')], env={'HOME': str(home)}, timeout=20, check=True), (home / 'out').read_bytes())[1]
assert phone('hear') == b'heard 200000'; (home / 'in').write_text('Hello.'); assert phone('speak') == b'lewis: Hello.'
with socket.socket(socket.AF_UNIX) as s:
    s.settimeout(5); s.connect(str(home / '.octavian/speech.sock')); s.sendall(b'hear 3\nabc'); assert s.recv(99) == b'okheard 3'

print('jobs ok')
