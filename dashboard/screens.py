"""What the screens beside the orb need: past chats, schedules, the calendar, all mail, notes, files, search, usage and a health check.
It reads Hermes's database but never writes to it: every change to a chat or a schedule goes through Hermes itself."""
import concurrent.futures, email, email.policy, email.utils, html, json, os, re, shutil, sqlite3, subprocess, sys, threading, time
from datetime import date, datetime, timedelta
from pathlib import Path

import mail, phone, side, suite

BRAIN = Path(os.environ.get('OCTAVIAN_BRAIN', side.HOME / 'Brain'))
STORE = Path(os.environ.get('OCTAVIAN_STORE', side.HOME / '.octavian'))
PY = os.environ.get('OCTAVIAN_PY', str(side.HOME / '.hermes/profiles/octavian/brief-venv/bin/python'))
SHOWN = "s.hidden = 0 and s.archived = 0 and s.message_count > 0 and s.id not like 'model-check-%'"
_lock = threading.Lock()


class No(Exception):
    """Something Myst should read, in plain words."""


# ---- past chats
def db(sql, args=()):
    with sqlite3.connect(f'file:{side.PROFILE}/state.db?mode=ro', uri=True, timeout=5) as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute(sql, args)]


def words(q): return ' '.join('"' + w.replace('"', '""') + '"' for w in re.findall(r'\w+', q))      # as plain words, so nothing in it is read as a search command


def chats(q='', auto=False, most=80):
    """Newest first. `auto`: also the ones nobody typed, such as the brief."""
    where = SHOWN + ('' if auto else " and s.source not in ('cron', 'oneshot') and s.id not like 'job-%'")
    pick = f"select s.id, s.source, s.title, s.started_at at, coalesce(s.last_activity_at, s.started_at) last, s.message_count n"
    if words(q):
        rows = db(f"""{pick}, snippet(messages_fts, 0, '', '', '…', 14) hit from messages_fts join messages m on m.id = messages_fts.rowid join sessions s on s.id = m.session_id
                      where messages_fts match ? and m.role in ('user', 'assistant') and {where} order by m.id desc limit 400""", (words(q) + '*',))
        seen = {r['id'] for r in rows}
        rows += [r for r in db(f'{pick} from sessions s where {where} and s.title like ? order by last desc limit 50', (f'%{q}%',)) if r['id'] not in seen]
    else: rows = db(f'{pick} from sessions s where {where} order by last desc limit ?', (most,))
    out = {}
    for r in rows: out.setdefault(r['id'], {**r, 'title': r['title'] or first_words(r['id'])})
    return list(out.values())[:most]


def first_words(id):
    r = db("select content from messages where session_id = ? and role = 'user' order by id limit 1", (id,))
    text = r[0]['content'] if r and isinstance(r[0]['content'], str) else ''
    return re.sub(r'\s+', ' ', text)[:80] or 'No name'


# ---- schedules
def latest(job):
    """The last thing a scheduled job said."""
    if not re.fullmatch(r'[0-9a-f]{6,32}', job): return {'text': ''}
    for file in sorted((side.PROFILE / 'cron/output' / job).glob('*.md'), reverse=True)[:60]:
        text = file.read_text(errors='replace').rpartition('\n## Response\n')[2].strip() if '\n## Response\n' in file.read_text(errors='replace') else ''
        if text and '[SILENT]' not in text: return {'text': text[:8000], 'at': re.sub(r'_(\d\d)-(\d\d)-\d\d$', r'T\1:\2', file.stem)}
    return {'text': ''}


# ---- calendar
def run(script, *args, text=''):
    out = subprocess.run([PY if script == 'hands.py' else sys.executable, str(side.HERE.parent / script), *args], input=text, capture_output=True, text=True, timeout=90)
    if out.returncode: raise No((out.stderr or out.stdout).strip().splitlines()[0][:300] if (out.stderr or out.stdout).strip() else 'That did not work.')
    return {'text': out.stdout.strip()[:500]}


DAY, CLOCK = r'\d{4}-\d\d-\d\d', r'\d\d:\d\d'
def event(b):
    title, day, start, end = (str(b.get(k) or '').strip() for k in ('title', 'day', 'from', 'to'))
    if not title or not re.fullmatch(DAY, day) or not re.fullmatch(CLOCK, start): raise No('Give it a name, a day and a start time.')
    if b.get('old'):
        if not re.fullmatch(DAY, str(b['old'])): raise No('Which day is it on now?')
        done = run('hands.py', 'move', title, b['old'], f'{day} {start}')
    else:
        if not re.fullmatch(CLOCK, end): raise No('Give it an end time.')
        done = run('hands.py', 'event', title, f'{day} {start}', f'{day} {end}', *[str(b['place']).strip()] if str(b.get('place') or '').strip() else [])
    side._calendar['at'] = 0
    return done


def promise(b):
    do, n, due = b.get('do'), str(b.get('n') or ''), str(b.get('due') or '')
    if do == 'add' and str(b.get('text') or '').strip() and re.fullmatch(DAY, due): return run('promises.py', 'add', str(b['text']).strip()[:300], due)
    if do in ('done', 'drop') and n.isdigit(): return run('promises.py', do, n)
    if do == 'move' and n.isdigit() and re.fullmatch(DAY, due): return run('promises.py', 'move', n, due)
    raise No('Say what, and by which day.')


# ---- all mail. Reading marks nothing as read, and the AI is not involved.
HEAD = '(UID FLAGS INTERNALDATE X-GM-THRID X-GM-MSGID BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT)])'


def parts(answer):
    """The fetched messages as (everything about it, its bytes)."""
    found = []
    for p in answer:
        if isinstance(p, tuple): found.append([p[0], p[1]])
        elif found and isinstance(p, bytes): found[-1][0] += b' ' + p
    return found


def stamp(meta):
    t = mail.imaplib.Internaldate2tuple(meta)
    return datetime.fromtimestamp(time.mktime(t) if t else time.time(), mail.brief.TZ).isoformat()


def number(name, meta): return re.search(name.encode() + rb' (\d+)', meta)[1].decode()


def inbox(q='', most=60):
    box = mail.gmail()
    try:
        box.select('"[Gmail]/All Mail"' if q else 'INBOX', readonly=True)
        if q: box.literal = q.encode(); uids = box.uid('SEARCH', 'CHARSET', 'UTF-8', 'X-GM-RAW')[1][0].split()
        else: uids = box.uid('SEARCH', None, 'ALL')[1][0].split()
        rows = parts(box.uid('FETCH', b','.join(uids[-most:]), HEAD)[1]) if uids else []
    finally: box.logout()
    talks = {}
    for meta, head in reversed(rows):
        m, thread = email.message_from_bytes(head, policy=email.policy.default), number('X-GM-THRID', meta)
        t = talks.setdefault(thread, {'thread': thread, 'at': stamp(meta), 'from': mail.one_line(m['from'])[:200], 'subject': mail.one_line(m['subject'])[:300] or '(no subject)', 'n': 0, 'new': False})
        t['n'] += 1; t['new'] |= rb'\Seen' not in meta
    return sorted(talks.values(), key=lambda t: t['at'], reverse=True)


def as_text(msg):
    part = msg.get_body(preferencelist=('plain', 'html'))
    if part is None: return ''
    try: text = part.get_content()
    except Exception: return '(This part could not be read.)'
    if part.get_content_type() == 'text/html':
        text = re.sub(r'(?is)<(style|script|head|title).*?</\1>', ' ', text)
        text = re.sub(r'(?is)<a\s[^>]*?href="(https?://[^"]{1,300})"[^>]*>(.*?)</a>', lambda m: f'{m[2]} ({m[1]})' if len(m[1]) < 120 else m[2], text)
        text = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'(?i)<(br|/p|/div|/tr|/li|/h\d)[^>]*>', '\n', re.sub(r'\s+', ' ', text))))
    text = re.sub(r'[\u200b\u200c\u034f\u00ad\ufeff]', '', text.replace('\r', '')).replace('\u00a0', ' ')
    return re.sub(r'\n\s*\n\s*\n+', '\n\n', re.sub(r'[ \t]+', ' ', text)).strip()[:40000]


def thread(id):
    box = mail.gmail()
    try:
        box.select('"[Gmail]/All Mail"', readonly=True)
        uids = box.uid('SEARCH', None, 'X-GM-THRID', id)[1][0].split()[-15:]
        rows = parts(box.uid('FETCH', b','.join(uids), '(UID FLAGS INTERNALDATE BODY.PEEK[]<0.3000000>)')[1]) if uids else []
    finally: box.logout()
    out = []
    for meta, raw in rows:
        m = email.message_from_bytes(raw, policy=email.policy.default)
        out.append({'at': stamp(meta), 'from': mail.one_line(m['from'])[:200], 'to': mail.one_line(m['to'])[:300], 'answer': mail.one_line(m['reply-to'] or m['from'])[:300], 'subject': mail.one_line(m['subject'])[:300],
                    'text': as_text(m), 'files': [mail.one_line(a.get_filename())[:120] for a in m.iter_attachments() if a.get_filename()], 'message': mail.one_line(m['message-id'])[:500], 'refs': mail.one_line(m['references'])[-2000:]})
    return {'mails': out, 'mine': mail.brief.USER}


def archive(id, back=False):
    """Out of the inbox, or back in it. Nothing is deleted."""
    box = mail.gmail()
    try:
        box.select('"[Gmail]/All Mail"')
        uids = box.uid('SEARCH', None, 'X-GM-THRID', id)[1][0].split()
        if not uids or box.uid('STORE', b','.join(uids), '+X-GM-LABELS' if back else '-X-GM-LABELS', r'(\Inbox)')[0] != 'OK': raise No('Gmail did not do that.')
    finally: box.logout()
    return {'ok': True}


def attached(paths):
    """Only files that Myst just gave to the page, never any other file of this Mac."""
    place, out = (STORE / 'files').resolve(), []
    if not isinstance(paths or [], list): raise No('Those are not files.')
    for p in paths or []:
        file = Path(str(p)).resolve()
        if file.parent != place or not file.is_file(): raise No('That file is not here any more. Attach it again.')
        out.append((re.sub(r'^\d{8}-\d{6}-', '', file.name), file.read_bytes()))
    if sum(len(d) for _, d in out) > 18_000_000: raise No('Gmail takes at most about 18 MB of files.')
    return out


def write_mail(b):
    """Myst wrote it and pressed the button. That is the yes."""
    to, subject, text = (str(b.get(k) or '').strip() for k in ('to', 'subject', 'text'))
    if b.get('do') not in ('send', 'draft'): raise No('Nothing to do.')
    if not text: raise No('The message is empty.')
    if '\n' in to + subject or not any('@' in a for _, a in email.utils.getaddresses([to])): raise No('That is not an email address.')
    msg = mail.reply({'to': to, 'subject': subject or '(no subject)', 'message': mail.one_line(b.get('message')), 'refs': mail.one_line(b.get('refs')), 'new': not b.get('message')}, text, attached(b.get('files')))
    (mail.draft if b.get('do') == 'draft' else mail.send)(msg)
    return {'ok': True}


# ---- notes: the Markdown files of the vault. Octavian's own folder is code, and Lumen's files are hers.
def note_file(name, change=False):
    file = (BRAIN / name).resolve()
    inside = file.is_relative_to(BRAIN.resolve()) and file.suffix == '.md' and not any(p.startswith('.') for p in file.relative_to(BRAIN.resolve()).parts)
    if not inside: raise No('That is not one of your notes.')
    if change and hers(file.relative_to(BRAIN.resolve())): raise No('Those are not yours to change here.')
    return file


def hers(name): return bool(re.match(r'(Lumen/|LUMEN\.md$|Octavian/)', str(name), re.I))


def notes():
    out = []
    for f in BRAIN.rglob('*.md'):
        name = f.relative_to(BRAIN)
        if any(p.startswith('.') or p == 'node_modules' for p in name.parts): continue
        out.append({'name': str(name), 'at': int(f.stat().st_mtime), 'fixed': hers(name)})
    return sorted(out, key=lambda n: n['at'], reverse=True)


def note(name):
    f = note_file(name)
    if not f.exists(): raise No('That note is gone.')
    return {'name': name, 'text': f.read_text(errors='replace'), 'at': str(f.stat().st_mtime_ns), 'fixed': hers(name)}


def save_note(b):
    name, text = str(b.get('name') or '').strip(), b.get('text')
    if not isinstance(text, str) or not name: raise No('Nothing to save.')
    f = note_file(name, change=True)
    with _lock:
        if f.exists():
            if str(b.get('at')) != str(f.stat().st_mtime_ns): raise No('This note changed somewhere else since you opened it. Copy your text, open it again, and add it.')
            keep = STORE / 'notes-before'; keep.mkdir(parents=True, exist_ok=True); keep.chmod(0o700)
            shutil.copy2(f, keep / f"{name.replace('/', ' - ')}.{time.time_ns():x}")
            for old in sorted(keep.iterdir(), key=lambda p: p.stat().st_mtime)[:-200]: old.unlink()
        elif b.get('at'): raise No('That note is gone.')
        f.parent.mkdir(parents=True, exist_ok=True)
        part = f.with_name(f'.{f.name}.part'); part.write_text(text)
        if f.exists(): part.chmod(f.stat().st_mode & 0o777)
        part.replace(f)
    return note(name)


def capture(text):
    """One line for the Inbox note."""
    text = re.sub(r'\s+', ' ', str(text or '')).strip()[:2000]
    if not text: raise No('Nothing to keep.')
    file = Path(os.environ.get('OCTAVIAN_INBOX', BRAIN / 'Inbox.md'))
    with _lock:
        old = file.read_text() if file.exists() else '# Inbox\n'
        part = file.with_name('.Inbox.part'); part.write_text(f"{old.rstrip()}\n- {side.promises.today()}: {text}\n")
        if file.exists(): part.chmod(file.stat().st_mode & 0o777)
        part.replace(file)
    return {'ok': True}


# ---- a file for him
def keep_file(name, data):
    if not data: raise No('That file is empty.')
    place = STORE / 'files'; place.mkdir(parents=True, exist_ok=True); place.chmod(0o700)
    file = place / f"{datetime.now():%Y%m%d-%H%M%S}-{re.sub(r'[^A-Za-z0-9._ -]+', '_', Path(name).name).strip('. ')[-100:] or 'file'}"
    file.touch(0o600); file.write_bytes(data)
    return {'path': str(file), 'name': Path(name).name[:100]}


# ---- search in everything at once
def find(q, events):
    q = q.strip()
    if len(q) < 2: return []
    small, out = q.lower(), []
    for e in events or []:
        if small in e['title'].lower(): out.append({'kind': 'event', 'text': e['title'], 'more': f"{e['day']} {e['from']}".strip(), 'id': e['day']})
    out = out[:5]
    for m in ((suite.MAIL.load() or {}).get('items') or {}).values():
        if small in f"{m['subject']} {m['from']} {m.get('line', '')}".lower(): out.append({'kind': 'mail', 'text': m['subject'], 'more': m['from'], 'id': m['thread']})
    named, inside = [], []
    for n in notes():
        if n['name'].startswith('Octavian/dashboard'): continue
        if small in n['name'].lower(): named.append({'kind': 'note', 'text': n['name'].removesuffix('.md'), 'more': '', 'id': n['name']}); continue
        text = (BRAIN / n['name']).read_text(errors='replace'); at = text.lower().find(small)
        if at >= 0: inside.append({'kind': 'note', 'text': n['name'].removesuffix('.md'), 'more': re.sub(r'\s+', ' ', text[max(0, at - 30):at + 70]), 'id': n['name']})
    out = out[:12] + (named + inside)[:10]
    try: out += [{'kind': 'chat', 'text': c['title'], 'more': c.get('hit') or '', 'id': c['id']} for c in chats(q, most=6)]
    except sqlite3.Error: pass
    return out


# ---- how much he used, and is everything connected
def usage(days=14):
    since = time.time() - days * 86400
    rows = db("""select date(s.started_at, 'unixepoch', 'localtime') day, u.model, s.source, sum(u.input_tokens + u.output_tokens + u.reasoning_tokens) new, sum(u.cache_read_tokens) again, sum(u.estimated_cost_usd) cost, sum(u.api_call_count) calls
                 from session_model_usage u join sessions s on s.id = u.session_id where s.started_at > ? group by 1, 2, 3""", (since,))
    first = date.today() - timedelta(days=days - 1)
    return {'days': [{'day': (d := (first + timedelta(days=i)).isoformat()), 'new': sum(r['new'] or 0 for r in rows if r['day'] == d)} for i in range(days)],
            **{k: sorted(({'name': n, 'new': sum(r['new'] or 0 for r in rows if r[k] == n), 'calls': sum(r['calls'] or 0 for r in rows if r[k] == n)} for n in {r[k] for r in rows}), key=lambda x: -x['new']) for k in ('model', 'source')}, 'cost': round(sum(r['cost'] or 0 for r in rows), 2)}


def health(ask):
    def gateway():
        h = ask('GET', '/health/detailed')
        off = [k.replace('octavian:', 'his ') for k, v in h.get('platforms', {}).items() if v.get('state') != 'connected']
        return f"{', '.join(off)} is not connected" if off else ''
    def gmail(): mail.gmail().logout(); return ''
    def discord(): phone.call('GET', '/users/@me'); return ''
    def github():
        return '' if subprocess.run([suite.GH, 'auth', 'status'], capture_output=True, timeout=20).returncode == 0 else 'not logged in'
    def calendars(): return '; '.join(side._calendar['problems']) or ('' if side._calendar['events'] is not None else 'still reading')
    def disk():
        left = shutil.disk_usage(side.HOME).free / 1e9
        return f'only {left:.0f} GB left' if left < 15 else ''
    def voice():
        import speech
        return '' if speech.ready() else 'only the Mac voice'
    checks = {'Claude, for his letters': lambda: mail.PEN['bad'], 'Hermes, his engine': gateway, 'Gmail': gmail, 'Calendars': calendars, 'Your phone, over Discord': discord, 'GitHub': github, 'Internship sheet': lambda: suite.TRACKER.problem if suite.KEY.exists() else 'no key', 'His voice and hearing': voice, 'Space on this Mac': disk}
    def one(x):
        try: return {'name': x[0], 'bad': x[1]()}
        except Exception as e: return {'name': x[0], 'bad': getattr(e, 'text', '') or f'does not answer ({type(e).__name__})'}
    with concurrent.futures.ThreadPoolExecutor(8) as pool: return list(pool.map(one, checks.items()))
