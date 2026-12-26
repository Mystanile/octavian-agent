"""Run: python3 test_screens.py. A made-up vault, database and Gmail: nothing real is read or changed."""
import os
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
import json, os, sqlite3, tempfile, time
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

tmp = Path(tempfile.mkdtemp()); vault = tmp / 'vault'
for f, t in {'Projects/robot.md': '# Robot\nIt needs a servo.\n', 'Me/about.md': 'hello', 'Lumen/plan.md': 'hers', 'Octavian/SOUL.md': 'his', '.obsidian/x.md': 'no', 'Inbox.md': '# Inbox\n- old\n'}.items(): (vault / f).parent.mkdir(parents=True, exist_ok=True); (vault / f).write_text(t)
(tmp / 'secret.md').write_text('outside'); (vault / 'Me/away.md').symlink_to(tmp / 'secret.md')
os.environ.update(OCTAVIAN_BRAIN=str(vault), OCTAVIAN_INBOX=str(vault / 'Inbox.md'), OCTAVIAN_STORE=str(tmp / 'store'), OCTAVIAN_SUITE=str(tmp / 'suite'), OCTAVIAN_PROFILE=str(tmp / 'profile'), OCTAVIAN_TEST_HOME=str(tmp / 'home'), OCTAVIAN_ENV=str(tmp / 'env'), OCTAVIAN_QUIET='1', OCTAVIAN_STATE=str(tmp / 'state.json'))
(tmp / 'profile/cron/output/abcdef12').mkdir(parents=True)
import mail, screens, side, suite

def refused(act):
    try: act()
    except screens.No: return True

# notes
names = {n['name'] for n in screens.notes()}
assert 'Projects/robot.md' in names and not any(n.startswith('.') for n in names)
for bad in ('../secret.md', '/etc/hosts', str(tmp / 'secret.md'), 'Me/away.md', '.obsidian/x.md', 'Me/about.txt'): assert refused(lambda: screens.note(bad)), bad
n = screens.note('Projects/robot.md')
new = screens.save_note({'name': n['name'], 'text': '# Robot\nDone.\n', 'at': str(n['at'])})
assert new['text'].endswith('Done.\n') and 'servo' in next((tmp / 'store/notes-before').iterdir()).read_text()
assert refused(lambda: screens.save_note({'name': n['name'], 'text': 'late', 'at': str(n['at'])})), 'someone else changed it'
assert refused(lambda: screens.save_note({'name': n['name'], 'text': 'x'})), 'a new note never replaces one'
for his in ('Lumen/plan.md', 'Octavian/SOUL.md', 'LUMEN.md', 'Me/../Lumen/plan.md', 'lumen/plan.md'): assert refused(lambda: screens.save_note({'name': his, 'text': 'x', 'at': str((vault / his).stat().st_mtime_ns if (vault / his).exists() else '')})), his
screens.save_note({'name': 'Ideas/kite.md', 'text': 'fly'}); assert (vault / 'Ideas/kite.md').read_text() == 'fly'
screens.capture('buy\n string'); assert (vault / 'Inbox.md').read_text().endswith(': buy string\n') and '- old' in (vault / 'Inbox.md').read_text()

# past chats and usage
db = sqlite3.connect(tmp / 'profile/state.db')
db.executescript('''create table sessions(id, source, title, started_at, last_activity_at, message_count, hidden default 0, archived default 0);
create table messages(id integer primary key, session_id, role, content); create virtual table messages_fts using fts5(content, tool_name, tool_calls);
create table session_model_usage(session_id, model, input_tokens, output_tokens, reasoning_tokens, cache_read_tokens, estimated_cost_usd, api_call_count);''')
t = time.time()
for id, src, title, hid in (('dashboard-1', 'api_server', 'Kites', 0), ('d2', 'discord', None, 0), ('c3', 'cron', 'Brief', 0), ('h4', 'local', 'Hidden', 1), ('model-check-5', 'api_server', 'x', 0)): db.execute('insert into sessions values(?,?,?,?,?,2,?,0)', (id, src, title, t, t, hid))
for i, (s, r, c) in enumerate((('dashboard-1', 'user', 'how do kites fly'), ('d2', 'user', 'about "robots" and wind'), ('d2', 'tool', 'kites tool output'), ('c3', 'assistant', 'kites today')), 1): db.execute('insert into messages values(?,?,?,?)', (i, s, r, c)); db.execute('insert into messages_fts(rowid, content) values(?,?)', (i, c))
db.execute("insert into session_model_usage values('d2','m',100,20,5,900,0,3)"); db.commit()
assert {c['id'] for c in screens.chats()} == {'dashboard-1', 'd2'} and len(screens.chats(auto=True)) == 3
assert next(c for c in screens.chats() if c['id'] == 'd2')['title'] == 'about "robots" and wind'
assert [c['id'] for c in screens.chats('kites')] == ['dashboard-1'] and [c['id'] for c in screens.chats('robo')] == ['d2']
for odd in ('"', 'NEAR(', 'a OR b*', "x'; drop table sessions; --", '* ^'): screens.chats(odd)
u = screens.usage(); assert u['model'][0]['new'] == 125 and u['days'][-1]['new'] == 125 and len(u['days']) == 14
try: screens.db('delete from sessions'); raise SystemExit('it can write')
except sqlite3.OperationalError: pass

# the last thing a scheduled job said: quiet and failed runs do not count
out = tmp / 'profile/cron/output/abcdef12'
(out / '2026-12-23_08-00-00.md').write_text('## Prompt\nx\n## Response\n\nGood morning.'); (out / '2026-12-24_08-00-00.md').write_text('## Prompt\nx\n## Response\n[SILENT]'); (out / '2026-12-25_08-00-00.md').write_text('## Error\nno')
assert screens.latest('abcdef12') == {'text': 'Good morning.', 'at': '2026-12-23T08:00'} and screens.latest('../../x')['text'] == ''

# promises and events
day = (date.today() + timedelta(days=2)).isoformat()
assert 'Added #1' in screens.promise({'do': 'add', 'text': 'finish it', 'due': day})['text'] and 'Done' in screens.promise({'do': 'done', 'n': 1})['text']
for bad in ({'do': 'add', 'text': 'x'}, {'do': 'done', 'n': '1; ls'}, {}): assert refused(lambda: screens.promise(bad))
ran = []; real, screens.run = screens.run, lambda *a, **k: ran.append(a) or {'text': 'ok'}
screens.event({'title': 'Gym', 'day': day, 'from': '10:00', 'to': '11:00'}); assert ran[-1] == ('hands.py', 'event', 'Gym', f'{day} 10:00', f'{day} 11:00')
screens.event({'title': 'Gym', 'old': day, 'day': day, 'from': '12:00'}); assert ran[-1] == ('hands.py', 'move', 'Gym', day, f'{day} 12:00')
for bad in ({}, {'title': 'x', 'day': day, 'from': '10:00'}, {'title': 'x', 'day': 'soon', 'from': '10:00', 'to': '11:00'}): assert refused(lambda: screens.event(bad))
screens.run = real
suite.write('added.json', json.dumps([{'day': day, 'from': '12:00', 'to': '13:00', 'title': 'Gym', 'place': '', 'calendar': 'Google', 'at': time.time(), 'gone': '2026-01-01'}]))
have = [{'day': '2026-01-01', 'from': '10:00', 'to': '11:00', 'title': 'Gym', 'place': '', 'calendar': 'G'}]
assert [e['day'] for e in side.with_added(have)] == [day] and len(side.with_added(side.with_added(have))) == 1 and side.with_added(None) is None

# mail
m = EmailMessage(); m['From'] = 'Ann <ann@x.org>'; m['To'] = 'me@x.org'; m['Subject'] = 'Plan'; m['Message-ID'] = '<a@x>'
m.set_content('<style>x</style><p>Hi&nbsp;there</p><script>bad()</script><a href="https://x.org/go">Open</a>', subtype='html'); m.add_attachment(b'1', maintype='application', subtype='pdf', filename='plan.pdf')
class Box:
    log = []
    def select(self, name, readonly=False): self.log.append((name, readonly))
    def logout(self): pass
    def uid(self, what, *a):
        self.log.append((what, *a))
        if what == 'SEARCH': return 'OK', [b'7']
        if what == 'STORE': return 'OK', [b'']
        return 'OK', [(b'1 (UID 7 X-GM-THRID 55 X-GM-MSGID 66 INTERNALDATE "24-Dec-2026 10:00:00 -0500" BODY[] {9}', m.as_bytes()), b' FLAGS ())']
mail.gmail = Box; mail.brief = type('B', (), {'TZ': side.now().tzinfo, 'USER': 'me@x.org'})
row = screens.inbox()[0]; assert row['thread'] == '55' and row['new'] and row['subject'] == 'Plan' and Box.log[0] == ('INBOX', True)
screens.inbox('from:ann\r\nLOGOUT'); assert Box.log[-3][0] == '"[Gmail]/All Mail"' and all('LOGOUT' not in str(x) for x in Box.log), 'a search goes as data, never as a command'
one = screens.thread('55')['mails'][0]; assert 'Hi there' in one['text'] and 'bad()' not in one['text'] and 'https://x.org/go' in one['text'] and one['files'] == ['plan.pdf'] and 'PEEK' in str(Box.log)
screens.archive('55'); assert Box.log[-1][2].startswith('-') and all('Deleted' not in str(x) for x in Box.log)
sent = []; mail.send, mail.draft = (lambda x: sent.append(('send', x))), (lambda x: sent.append(('draft', x)))
screens.write_mail({'do': 'send', 'to': 'ann@x.org', 'subject': 'Hi', 'text': 'Yes'})
assert sent[-1][0] == 'send' and sent[-1][1]['To'] == 'ann@x.org' and sent[-1][1]['Subject'] == 'Hi', dict(sent[-1][1])
screens.write_mail({'do': 'draft', 'to': 'ann@x.org', 'subject': 'Plan', 'text': 'Ok', 'message': '<a@x>'}); assert sent[-1][0] == 'draft' and sent[-1][1]['In-Reply-To'] == '<a@x>' and sent[-1][1]['Subject'] == 'Re: Plan'
for bad in ({'do': 'send', 'to': 'ann', 'text': 'x'}, {'do': 'send', 'to': 'a@b.c\nBcc: d@e.f', 'text': 'x'}, {'do': 'send', 'to': 'a@b.c', 'text': ' '}, {'to': 'a@b.c', 'text': 'x'}): assert refused(lambda: screens.write_mail(bad)), bad

# files, and search in everything
f = screens.keep_file('../../a b;.pdf', b'x'); assert Path(f['path']).parent == tmp / 'store/files' and Path(f['path']).stat().st_mode & 0o777 == 0o600
assert {x['kind'] for x in screens.find('kite', [{'title': 'Kite day', 'day': day, 'from': ''}])} == {'event', 'note', 'chat'} and screens.find('k', []) == []
# Files in an email: only what Myst gave to the page
kept = screens.keep_file('my notes.txt', b'hello')['path']; mailed = []; screens.mail.send = mailed.append
screens.write_mail({'do': 'send', 'to': 'a@b.co', 'subject': 's', 'text': 'x', 'files': [kept]}); part = next(mailed[0].iter_attachments()); assert part.get_filename() == 'my notes.txt' and 'hello' in part.get_content()
for bad in (['/etc/hosts'], [str(screens.STORE / 'files/../apply/jobs.json')], 'x'):
    try: screens.write_mail({'do': 'send', 'to': 'a@b.co', 'subject': 's', 'text': 'x', 'files': bad}); raise SystemExit('a file went out that should not')
    except screens.No: pass
assert len(mailed) == 1
print('screens ok')
