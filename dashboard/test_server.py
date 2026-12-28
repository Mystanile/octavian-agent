"""Run: python3 test_server.py. Uses a stand-in for Hermes, so it never reaches Octavian."""
import http.client, json, os, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings

tmp = Path(tempfile.mkdtemp())
seen, run = [], 'run_' + 'a' * 32
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        seen.append((self.path, body, self.headers['Authorization']))
        self.send(200, {'run_id': run})
    def do_GET(self):
        if self.path.endswith('/messages'): return self.send(404, {})
        self.send(200, {'status': 'unknown', 'admission_id': 'x', 'execution_generation': 3})
    def send(self, status, d):
        b = json.dumps(d).encode(); self.send_response(status); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
fake = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
threading.Thread(target=fake.serve_forever, daemon=True).start()
(tmp / 'env').write_text('API_SERVER_KEY=the-secret-key\n')
os.environ.update(OCTAVIAN_HERMES=f'http://127.0.0.1:{fake.server_address[1]}', OCTAVIAN_ENV=str(tmp / 'env'), OCTAVIAN_STATE=str(tmp / 'state.json'), OCTAVIAN_QUIET='1', OCTAVIAN_STORE=str(tmp / 'store'), OCTAVIAN_INBOX=str(tmp / 'Inbox.md'), OCTAVIAN_SUITE=str(tmp / 'suite'), OCTAVIAN_READER=str(tmp / 'none'), OCTAVIAN_APPLY=str(tmp / 'apply'))
import suite, mail
suite.Kept.work = lambda self: None              # never the real mail or GitHub
import server
web = ThreadingHTTPServer(('127.0.0.1', 0), server.Page)
threading.Thread(target=web.serve_forever, daemon=True).start()
port = web.server_address[1]

def call(method, path, body=None, token=server.TOKEN, **headers):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    c.request(method, path, None if body is None else json.dumps(body), {'X-Token': token, **headers})
    r = c.getresponse(); return r.status, r.read().decode(), r.headers

status, page, head = call('GET', '/')
assert status == 200 and server.TOKEN in page and 'the-secret-key' not in page and '{{' not in page
assert "frame-ancestors 'none'" in head['Content-Security-Policy']
say = {'text': 'hello'}
assert call('POST', '/api/say', say, token='')[0] == 401
assert call('POST', '/api/say', say, token='wrong')[0] == 401
assert call('GET', '/api/state', token='')[0] == 401
assert call('POST', '/api/say', say, Origin='https://evil.example')[0] == 403
assert call('POST', '/api/say', say, Origin='null')[0] == 403
assert call('GET', '/', Host=f'evil.example:{port}')[0] == 403
for bad in ('/server.py', '/.state.json', '/../SOUL.md', '/%2e%2e/SOUL.md', '/old/main.js', '/vendor/../server.py'): assert call('GET', bad)[0] == 404, bad
# his hands on your screen: only your own page may start them, answer for you, or send a picture
for path in ('/api/control', '/api/control/after', '/api/eyes'):
    assert call('POST', path, {'do': 'answer', 'yes': True}, token='')[0] == 401 and call('POST', path, {'do': 'answer', 'yes': True}, Origin='https://evil.example')[0] == 403, path
assert call('POST', '/api/eyes', {'not': 'a picture'})[0] == 400 and call('POST', '/api/control', {'do': 'answer', 'id': 'made up', 'yes': True})[0] == 409
status, page, _ = call('GET', '/bar'); assert status == 200 and server.TOKEN in page and '{{' not in page
assert not seen, 'nothing refused may reach Hermes'

status, text, _ = call('POST', '/api/say', say, Origin=f'http://127.0.0.1:{port}')
assert status == 200 and json.loads(text) == {'run': run} and 'the-secret-key' not in text
assert seen[-1][0] == '/v1/runs' and seen[-1][1]['input'] == 'hello' and seen[-1][2] == 'Bearer the-secret-key'
assert call('POST', '/api/say', {'text': '  '})[0] == 400
assert call('POST', f'/api/answer/{run}', {'choice': 'always', 'prompt_id': 'p', 'generation': 1})[0] == 400
assert call('POST', '/api/stop/run_x', {})[0] == 404
assert call('POST', '/api/say', {'text': 'x' * 70000})[0] == 413
assert json.loads(call('GET', f'/api/run/{run}')[1])['status'] == 'lost' and seen[-1][0].endswith('/resolve-unknown')
server.speech.hear = lambda sound: f'{len(sound)} bytes'
def failing(text, voice):
    if voice != server.speech.FALLBACK: raise OSError
    return b'mac sound'
server.speech.speak = failing
assert json.loads(call('GET', '/api/voices')[1])['chosen'] == 'bm_lewis'
assert call('POST', '/api/voice', {'voice': 'mac:Eve'})[0] == 400
assert call('POST', '/api/voice', {'voice': 'am_onyx'})[0] == 200 and call('POST', '/api/new', {})[0] == 200
assert json.loads(call('GET', '/api/voices')[1])['chosen'] == 'am_onyx', 'a new conversation keeps the voice'
status, sound, head = call('POST', '/api/speak', {'text': 'hi'})
assert (status, sound) == (200, 'mac sound') and 'Mac voice' in head['X-Note'], 'falls back and says so'
assert call('POST', '/api/speak', {'text': 'hi'}, token='')[0] == 401 and call('POST', '/api/hear', 'ab', token='')[0] == 401
assert json.loads(call('POST', '/api/hear', 'ab')[1])['text'] == '4 bytes'
call('POST', '/api/say', {'text': 'hello', 'spoken': True}); assert 'read out loud' in seen[-1][1]['instructions']
# What is beside the orb, from stand-in files.
import side
from datetime import timedelta
side._calendar.update(at=9e12, events=[], problems=[])
side.promises.FILE, side.LOG, side.PROFILE, side.CODE = tmp / 'promises.md', tmp / 'log.md', tmp, tmp / 'code'
t = side.promises.today()
side.promises.FILE.write_text(f'- [ ] #2 | {t + timedelta(days=3)} | Cone | said {t} | slipped 0\n- [x] #3 | {t} | Done one | said {t} | slipped 0\n- [ ] #1 | {t - timedelta(days=2)} | Lab report | said {t} | slipped 1\nsomething by hand\n')
assert [(p['n'], p['days']) for p in side.promise_list()] == [(1, -2), (2, 3)], 'open ones only, the latest first'
side.LOG.write_text('- 2026-12-21 22:17 Critic answered (x).\n- 2026-12-21 22:20 Critic answered (y).\nnot a line\n- 2026-12-21 23:00 Code build on robot (nav): FAILED, may be half done.\n')
got = side.recent([{'name': 'octavian-morning-brief', 'last_run_at': '2026-12-22T08:34:27', 'last_status': 'error', 'last_error': 'why'}, {'name': 'x', 'last_run_at': '2026-12-22T09:00:00', 'last_status': 'ok'}])
assert [(i['text'], i['bad'], i.get('times')) for i in got] == [('Morning brief did not finish', True, None), ('Code build on robot (nav): FAILED, may be half done.', True, None), ('Got a second opinion from Gemini', False, 2)]
(tmp / 'pending/skills').mkdir(parents=True)
for n, (id, op) in enumerate({'aaaa1111': {'action': 'patch', 'name': 'obsidian'}, 'bbbb2222': {'action': 'create', 'name': 'income-planning', 'content': '---\ndescription: Size targets.\n---'}}.items()):
    (tmp / f'pending/skills/{id}.json').write_text(json.dumps({'id': id, 'subsystem': 'skills', 'created_at': 9 - n, 'payload': {'operations': [op]}}))
(tmp / 'pending/skills/broken.json').write_text('{')
assert [w['what'] for w in side.waiting()] == ['Learn something new: income planning. Size targets.', 'Change how he does obsidian']
status, text, _ = call('GET', '/api/side'); d = json.loads(text)
assert status == 200 and len(d['waiting']) == 2 and d['problems'] == ['His schedule could not be read (KeyError)'], 'one broken part does not hide the rest'
(tmp / 'logs').mkdir()
import sqlite3, time
stamp = lambda ago: time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - ago)) + ',123 INFO approval.gate: '
handed, ended = 'Approval prompt handed to gateway notifier (request_id={}, session={}, surface=gateway)\n', 'Approval wait ended (state=set, resolved=True, choice=deny, request_id={}, session=x)\n'
chat = 'agent:octavian:discord:dm:1'
(tmp / 'logs/agent.log').write_text(stamp(400) + handed.format('a1', chat) + stamp(90) + handed.format('a2', chat) + stamp(80) + ended.format('a2') + stamp(20) + handed.format('a3', 'agent:octavian:api_server:dm:d') + stamp(9) + handed.format('a4', chat))
db = sqlite3.connect(tmp / 'state.db'); db.executescript('create table sessions (id, session_key); create table messages (id integer primary key, session_id, role, tool_calls)')
db.execute('insert into sessions values (?, ?)', ('s', chat)); db.execute('insert into messages values (1, ?, ?, ?)', ('s', 'assistant', json.dumps([{'function': {'arguments': '{"command": "rm -r old"}'}}]))); db.commit()
assert side.asking() == [{'where': 'Discord', 'command': 'rm -r old'}], 'only the open one from another chat'

(tmp / 'config.yaml').write_text('approvals:\n  mode: smart\n  timeout: 3600\ndisplay:\n  timeout: 5\n'); assert side.open_for() == 3600 and len(side.asking()) == 2, 'follows his own setting'
(tmp / 'config.yaml').unlink(); assert side.open_for() == 300
import keeper
from zoneinfo import ZoneInfo
from datetime import datetime
zone = ZoneInfo('America/Toronto')
at = lambda h, m=0, day=22: datetime(2026, 12, day, h, m, tzinfo=zone)
job = {'id': 'j', 'name': 'octavian-morning-brief', 'enabled': True, 'schedule': {'expr': '0 8 * * *'}, 'created_at': at(9, day=20).isoformat(), 'next_run_at': at(8, day=23).isoformat(), 'last_run_at': at(8, 34).isoformat(), 'last_status': 'error'}
assert keeper.missed(job, at(9)) and not keeper.missed(job, at(14)) and not keeper.missed(job, at(8, 4)) and not keeper.missed(job, at(7))
assert not keeper.missed({**job, 'last_status': 'ok'}, at(9)) and keeper.missed({**job, 'last_status': 'ok', 'last_run_at': at(8, day=21).isoformat()}, at(9))
assert not keeper.missed({**job, 'live_execution': {'id': 1}}, at(9)) and not keeper.missed({**job, 'next_run_at': at(9).isoformat()}, at(9)) and not keeper.missed({**job, 'enabled': False}, at(9))
assert not keeper.missed({**job, 'schedule': {'expr': '*/5 * * * *'}}, at(9)) and not keeper.missed({**job, 'created_at': at(8, 30).isoformat()}, at(9))
sent = []
def hermes(method, path, body=None):
    if method == 'POST': sent.append(path)
    return {'jobs': [job]}
look = lambda when, on=True: keeper.check(hermes, tmp / 'tries.json', side.LOG, when, lambda: on)
assert look(at(9), on=False) == [] and not sent, 'never while the screen is off'
assert look(at(9)) == ['octavian-morning-brief'] and look(at(9, 5)) == [] and look(at(9, 30)) == ['octavian-morning-brief'] and look(at(10, 30)) == [] and len(sent) == 2, 'twice a day at most'
assert 'Morning brief was missed' in side.LOG.read_text() and isinstance(keeper.screen_on(), bool)

# Mail, school, career, money
answer = 'Here: [{"n":0,"kind":"reply","area":"career","line":"Ann asks when you can talk","by":"soon","draft":"Hi Ann"},{"n":1,"kind":"rm -rf"},{"n":7,"kind":"do"},{"n":2,"kind":"do","area":"x","line":"Pay","by":"2026-12-30","draft":"no"}]'
got = mail.judged(answer, 3)
assert set(got) == {0, 2} and got[0]['by'] == '' and got[2] == {'kind': 'do', 'area': 'other', 'line': 'Pay', 'by': '2026-12-30', 'draft': ''}, 'only what was asked for'
m = mail.as_item(b'From: Ann <a@x.com>\r\nReply-To: b@x.com\r\nSubject: Your code 482913\r\nMessage-ID: <1@x>\r\n\r\nYour verification code is 482913', b'X-GM-THRID 5 INTERNALDATE "22-Dec-2026 10:00:00 +0000"')
assert '482913' not in json.dumps(m) and m['to'] == 'b@x.com' and m['thread'] == '5', 'codes never reach the AI'
class Box:
    def append(self, *a): Box.got = a; return 'OK', []
    def logout(self): pass
mail.gmail = Box
item = {**m, 'subject': 'Coffee?', 'kind': 'reply', 'area': 'career', 'line': 'x', 'by': '', 'draft': 'Hi'}
suite.MAIL.save({'items': {'11': item, '12': {**item, 'kind': 'skip'}}})
assert [i['id'] for i in suite.mail_now()['items']] == ['11']
assert call('POST', '/api/mail/11', {'do': 'send', 'text': ' '})[0] == 400 and call('POST', '/api/mail/11', {'do': 'draft', 'text': ' '})[0] == 400 and call('POST', '/api/mail/11', {'do': 'draft', 'text': 'x'}, token='')[0] == 401
assert json.loads(call('POST', '/api/mail/11', {'do': 'draft', 'text': 'Hello Ann, caf\u00e9?'})[1]) == {'ok': True} and Box.got[0] == '"[Gmail]/Drafts"'
assert b'Subject: Re: Coffee?' in Box.got[3] and b'To: b@x.com' in Box.got[3] and b'In-Reply-To: <1@x>' in Box.got[3] and suite.mail_now()['items'] == []
alert = {**item, 'kind': 'know', 'thread': '9'}
suite.MAIL.save({'items': {'21': {**alert, 'subject': 'Run failed (ab12)'}, '22': {**alert, 'subject': 'Run failed (cd34)', 'kind': 'do'}, '23': {**alert, 'subject': 'Hi'}}})
assert [(i['id'], i.get('more')) for i in suite.mail_now()['items']] == [('22', 1), ('23', None)] and suite.mail_do('22', 'done', None) == {'ok': True} and [i['id'] for i in suite.mail_now()['items']] == ['23']
ev = lambda day, title, a='', b='', cal='UofT': {'day': day, 'title': title, 'from': a, 'to': b, 'place': '', 'calendar': cal}
from datetime import date
days = [ev('2027-01-24', '\u26a0\ufe0f DEADLINE: last day to add'), ev('2027-01-20', 'MAT187 midterm'), ev('2027-01-20', 'Beta test', cal='home'), ev('2027-01-13', 'Exam period'), ev('2027-01-13', 'Dinner', '17:00', '19:30')]
assert [(s['title'], s['start']) for s in suite.school(days, date(2027, 1, 10))] == [('DEADLINE: last day to add', '2027-01-22'), ('MAT187 midterm', '2027-01-13')]
assert f"{suite.free_slot(days, date(2027, 1, 13), datetime(2027, 1, 13, 12))[0]:%H:%M}" == '19:30' and suite.free_slot(days, date(2027, 1, 13), datetime(2027, 1, 13, 20)) is None
bank = '2026-12-20,TIM HORTONS #1,4.50,,4500****\n2026-12-20,TIM HORTONS #1,4.50,,4500****\n2026-12-21,PAYMENT THANK YOU,300.00,,4500****\n2026-12-21,REFUND,,9.99,4500****\n2026-11-03,"PRESTO, TTC","1,020.10",,4500****\n'
assert json.loads(call('POST', '/api/file', {'text': bank})[1]) == {'text': 'Added 3 new payments.'} and suite.add_file(bank) == {'text': 'Added 0 new payments.'}
assert suite.money(date(2026, 12, 22)) == {'month': 900, 'before': 102010, 'newest': '2026-12-20', 'top': [{'what': 'TIM HORTONS #1', 'cents': 900}]}
assert suite.spending(suite.rows('Date,Description,Amount\n12/20/2026,SHOP,-5.00\n12/20/2026,PAY,900')) == [(date(2026, 12, 20), 'SHOP', 500)] and 'error' in suite.add_file('a,b\n1,2')
assert suite.add_file('date,company,role,status,next_action,deadline\n,Acme,SWE,open,Apply,2026-12-30\n,Globex,SWE,open,Apply,2026-12-30\n,Old,SWE,rejected,,2026-12-30\n,Zed,EE,interview,Prepare,\n,Late,EE,check,Sam: sign,2026-12-01\n,Yours,EE,check,Sam: sign,\n') == {'text': 'Read 6 rows.'}
assert [t['company'] for t in suite.career(date(2026, 12, 22))['todo']] == ['Yours', 'Acme', 'Zed'], 'never Globex, never one that is over'
assert (tmp / 'suite').stat().st_mode & 0o77 == 0 and all(f.stat().st_mode & 0o77 == 0 for f in (tmp / 'suite').iterdir()), 'only Myst can read these'
import subprocess, base64
rsa = subprocess.run(['/usr/bin/openssl', 'genrsa', '2048'], capture_output=True, text=True).stdout
head, claim, sig = suite.pass_for({'client_email': 'r@x', 'private_key': rsa}, 1000).split('.')
(tmp / 'k').write_text(rsa); (tmp / 's').write_bytes(base64.urlsafe_b64decode(sig + '==')); (tmp / 'k').chmod(0o600)
assert b'OK' in subprocess.run(['/usr/bin/openssl', 'dgst', '-sha256', '-prverify', str(tmp / 'k'), '-signature', str(tmp / 's')], input=f'{head}.{claim}'.encode(), capture_output=True).stdout
assert json.loads(base64.urlsafe_b64decode(claim + '=='))['scope'].endswith('spreadsheets.readonly'), 'it may only read'
# A look at the screen
import base64
(tmp / 'env').write_text('API_SERVER_KEY=the-secret-key\n')
jpeg = base64.b64encode(b'\xff\xd8\xff' + b'x' * 90000).decode()
assert call('POST', '/api/say', {'text': 'look', 'look': 'aGk='})[0] == 400 and call('POST', '/api/say', {'text': 'look', 'look': jpeg})[0] == 200
import hashlib
kept = tmp / 'cache/documents/native-inputs' / hashlib.sha256(base64.b64decode(jpeg)).hexdigest(); (kept.parent / 'other').mkdir(parents=True); kept.mkdir(); (kept / 'api.jpg').write_text('x')
server.forget(run, base64.b64decode(jpeg)); assert not kept.exists() and (kept.parent / 'other').exists(), 'only this picture is deleted'
sent_look = next(b for p, b, _ in reversed(seen) if p == '/v1/runs'); assert sent_look['input'][0]['content'][1]['image_url']['url'].endswith(jpeg)
did = []; side.decide = lambda *a: did.append(a) or {'ok': True}
assert call('GET', '/api/side', token='')[0] == 401 and call('POST', '/api/decide/skills/aaaa1111', {'choice': 'yes'}, token='')[0] == 401
assert call('POST', '/api/decide/skills/aaaa1111', {'choice': 'all'})[0] == 400 and call('POST', '/api/decide/skills/all', {'choice': 'yes'})[0] == 404
assert call('POST', '/api/decide/skills/../../x', {'choice': 'yes'})[0] == 404 and not did
assert call('POST', '/api/decide/skills/aaaa1111', {'choice': 'yes'})[0] == 200 and did == [('yes', 'skills', 'aaaa1111')]
import today
from datetime import datetime
now = datetime(2026, 12, 31, 9)
assert today.parse(['- Thu Dec 31 10:00-11:30 | Lab | part 2 @ Room 3 @ Bahen [U of T]', '- Fri Jan 01 all day | New Year [Home]', '- Tue Dec 29 all day | Trip [Home]', '- Wed Dec 30 all day | Trip [Other]', 'odd'], now) == [
    {'day': '2026-12-31', 'from': '10:00', 'to': '11:30', 'title': 'Lab | part 2', 'place': 'Room 3 @ Bahen', 'calendar': 'U of T'},
    {'day': '2027-01-01', 'from': '', 'to': '', 'title': 'New Year', 'place': '', 'calendar': 'Home'},
    {'day': '2026-12-31', 'from': '', 'to': '', 'title': 'Trip', 'place': '', 'calendar': 'Home'}]
# Models, jobs, questions and memory
assert [server.model_name(m) for m in ('claude-opus-5-6', 'gpt-5.6-luna', 'qwen4-35b-a3b')] == ['Claude Opus 5.6', 'GPT 5.6 Luna', 'qwen4 35b a3b'] and sorted(['claude-opus-4-8', 'gemini-helium', 'claude-opus-5-6'], key=server.newest, reverse=True)[:2] == ['gemini-helium', 'claude-opus-5-6']
listed = {'providers': [{'slug': 'codex', 'name': 'ChatGPT', 'authenticated': True, 'models': ['gpt-6-luna', 'gpt-6-tts']}, {'slug': 'off', 'name': 'Off', 'authenticated': False, 'models': ['x']}], 'provider': 'codex', 'model': 'gpt-6-luna'}
true_ask, answered = server.ask, {'status': 'completed', 'output': 'Ready.'}
server.ask = lambda method, path, *a: listed if path.startswith('/api/model/options') else {} if method == 'DELETE' else dict(answered) if method == 'GET' and path.startswith('/v1/runs/') else true_ask(method, path, *a)
d = json.loads(call('GET', '/api/models')[1]); assert [m['name'] for g in d['groups'] for m in g['models']] == ['GPT 6 Luna'] and d['chosen']['model'] == 'gpt-6-luna'
pick = {'provider': 'codex', 'model': 'gpt-6-luna'}
assert call('POST', '/api/model', {'provider': 'codex', 'model': 'evil'})[0] == 400 and call('POST', '/api/model', pick, token='')[0] == 401 and call('POST', '/api/model', {'effort': 'huge'})[0] == 400
answered = {'status': 'failed'}; assert call('POST', '/api/model', pick)[0] == 503 and 'model' not in server.load(), 'a broken model never takes over'
answered = {'status': 'completed', 'output': 'Ready.'}; assert call('POST', '/api/model', pick)[0] == 200 and call('POST', '/api/model', {'effort': 'low'})[0] == 200
call('POST', '/api/new', {}); call('POST', '/api/say', say); assert seen[-1][1]['model'] == 'gpt-6-luna' and seen[-1][1]['model_options'] == {'reasoning': {'effort': 'low'}}, 'a new conversation keeps the model'
id = json.loads(call('POST', '/api/job', {'text': 'big'})[1])['id']; assert call('POST', '/api/job', {'text': ''})[0] == 400 and call('POST', f'/api/job/{id}', {'do': 'stop'})[0] == 200 and server.jobs.load()[id]['state'] == 'stopped'
server.jobs.OUTBOX.mkdir(parents=True); (server.jobs.OUTBOX / 'ab12.json').write_text(json.dumps({'id': 'ab12', 'to': 'a@x.com', 'subject': 's', 'body': 'b'}))
mailed = []; mail.send = mailed.append
assert call('POST', '/api/settle/ab12', {'choice': 'yes'}, token='')[0] == 401 and call('POST', '/api/settle/ab12', {'choice': 'always'})[0] == 400 and not mailed
assert [q['id'] for q in json.loads(call('GET', '/api/side')[1])['questions']] == ['ab12'] and call('POST', '/api/settle/ab12', {'choice': 'yes'})[0] == 200 and len(mailed) == 1
assert call('POST', '/api/memory', {'where': 'inbox'})[0] == 400 and json.loads(call('POST', '/api/memory', {'where': 'inbox', 'old': 'x', 'new': ''})[1]) == {'gone': True}
server.ask = true_ask
call_env = (tmp / 'env').write_text(''); assert call('POST', '/api/say', say)[0] == 503
print('server ok')
