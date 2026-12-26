"""What the page shows beside the orb: today, promises, what waits for a yes, and what Octavian did lately.
It only reads. The one exception is decide(), which runs when Myst clicks yes or no."""
import json, os, re, sqlite3, subprocess, sys, threading, time
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.append(str(HERE.parent))
import promises, suite, watch

HOME = promises.home()
PROFILE = Path(os.environ.get('OCTAVIAN_PROFILE', HOME / '.hermes/profiles/octavian'))
LOG = Path(os.environ.get('OCTAVIAN_LOG', HERE.parent / 'log.md'))
CODE = Path(os.environ.get('OCTAVIAN_CODE', HOME / 'Octavian-code'))
FRESH = 600                                    # read the calendars again after ten minutes
_calendar, _reading = {'at': 0, 'events': None, 'problems': []}, threading.Lock()


def read_calendar():
    """Takes about ten seconds, so it runs in the background. If it fails, the last good answer stays, with the problem beside it."""
    if not _reading.acquire(blocking=False): return
    try:
        out = subprocess.run([str(HOME / '.hermes/profiles/octavian/brief-venv/bin/python'), str(HERE / 'today.py')], capture_output=True, text=True, timeout=150)
        d = json.loads(out.stdout)
        if d['unread']: d['problems'].append(f"{d['unread']} events could not be read")
        _calendar['events'] = with_added(d['events'] if d['events'] or not d['problems'] else _calendar['events'])
        _calendar['problems'] = d['problems']
    except (OSError, ValueError, KeyError, subprocess.SubprocessError): _calendar['problems'] = ['the calendars could not be read']
    finally:
        _calendar['at'] = time.time()
        _reading.release()


def with_added(events):
    """The events, plus what was added or moved from here in the last two days and is not in Google's feed yet."""
    try: added = json.loads((suite.STORE / 'added.json').read_text())
    except (OSError, ValueError): return events
    for a in added if events is not None else []:
        if time.time() - a['at'] > 172800: continue
        if a['gone']: events = [e for e in events if (e['day'], e['title']) != (a['gone'], a['title'])]
        if not any((e['day'], e['from'], e['title']) == (a['day'], a['from'], a['title']) for e in events): events = events + [{k: a[k] for k in ('day', 'from', 'to', 'title', 'place', 'calendar')}]
    return events and sorted(events, key=lambda e: (e['day'], e['from']))


def calendar():
    if time.time() - _calendar['at'] > FRESH: threading.Thread(target=read_calendar, daemon=True).start()
    near = {(promises.today() + timedelta(days=i)).isoformat() for i in range(3)}
    return {'events': _calendar['events'] and [e for e in _calendar['events'] if e['day'] in near], 'problems': _calendar['problems']}


def promise_list():
    today = promises.today()
    rows = [m for _, m in promises.read()[1].values() if m[1] == ' ']
    return [{'n': int(m[2]), 'due': m[3], 'text': m[4], 'said': m[5], 'slipped': int(m[6]),
             'days': (datetime.fromisoformat(m[3]).date() - today).days} for m in sorted(rows, key=lambda m: m[3])]


def about(record):
    """One line in plain words for a change he wants to make."""
    payload = record.get('payload') or {}
    first = (payload.get('operations') or [payload])[0]
    name = str(first.get('name') or '').replace('-', ' ')
    if record.get('subsystem') == 'memory' or not name: return str(record.get('summary') or 'A change to his notes')[:200]
    if first.get('action') == 'create':
        why = re.search(r'^description: *(.+)$', str(first.get('content') or ''), re.M)
        return f"Learn something new: {name}" + (f". {why[1].strip()}" if why else '')
    return f"{'Forget' if first.get('action') == 'delete' else 'Change'} how he does {name}"


def waiting():
    found = []
    for kind in ('memory', 'skills'):
        for file in (PROFILE / 'pending' / kind).glob('*.json'):
            try: r = json.loads(file.read_text())
            except (OSError, ValueError): continue
            if re.fullmatch(r'[0-9a-f]{4,32}', str(r.get('id'))): found.append({'kind': kind, 'id': r['id'], 'what': about(r), 'at': r.get('created_at') or 0})
    return sorted(found, key=lambda r: r['at'])          # oldest first: a later change can depend on an earlier one


def open_for():
    """How many seconds Hermes waits for an answer (approvals.timeout in his config, 300 when it is not set)."""
    try: m = re.search(r'^approvals:\n(?:[ ]+.*\n)*?[ ]+timeout: (\d+)', (PROFILE / 'config.yaml').read_text(), re.M)
    except OSError: m = None
    return int(m[1]) if m else 300


def asking():
    """Permission questions open in another chat, such as Discord. Hermes keeps them in memory, but logs when one opens and when it ends.
    If a Hermes update changes those two log lines, this shows nothing. Only for reading: the answer still goes in that chat."""
    log = PROFILE / 'logs/agent.log'
    if not log.exists(): return []
    with log.open('rb') as f:
        f.seek(max(0, log.stat().st_size - 400_000))
        text = f.read().decode(errors='replace')
    opened = {}
    for m in re.finditer(r'^([\d-]{10} [\d:]{8}).*?(?:Approval prompt handed to gateway notifier \(request_id=(\w+), session=([^,\s]+)|Approval wait ended \(.*?request_id=(\w+))', text, re.M):
        if m[2]: opened[m[2]] = (m[1], m[3])
        else: opened.pop(m[4], None)
    found = []
    for at, session in opened.values():
        where = (session.split(':') + ['', '', ''])[2]
        age = time.time() - time.mktime(time.strptime(at, '%Y-%m-%d %H:%M:%S'))
        if where == 'api_server' or age > open_for() + 30: continue      # this page shows its own
        found.append({'where': where.capitalize(), 'command': last_command(session)})
    return found


def last_command(session):
    try:
        with sqlite3.connect(f'file:{PROFILE}/state.db?mode=ro', uri=True, timeout=2) as db:
            row = db.execute("select m.tool_calls from messages m join sessions s on s.id = m.session_id where s.session_key = ? "
                             "and m.role = 'assistant' and m.tool_calls is not null order by m.id desc limit 1", (session,)).fetchone()
        args = json.loads(json.loads(row[0])[-1]['function']['arguments'])
        return str(args.get('command') or args.get('code') or json.dumps(args))[:1500]
    except (sqlite3.Error, TypeError, ValueError, KeyError, IndexError, AttributeError): return ''


def decide(do, kind, item):
    """Hands one change to Hermes's own approve or reject code. See pending.py."""
    facts = next((HOME / '.hermes/installs').glob('*/facts.json'))
    python = json.loads(facts.read_text())['packages']['venv']['environment'] + '/bin/python'
    hermes = str(HOME / '.hermes/hermes-agent')
    out = subprocess.run([python, '-P', str(HERE / 'pending.py'), do, kind, item], capture_output=True, text=True, timeout=60, cwd=hermes,
                         env={**os.environ, 'HERMES_HOME': str(PROFILE), 'PYTHONPATH': hermes, 'PYTHONDONTWRITEBYTECODE': '1'})
    return json.loads(out.stdout.strip().splitlines()[-1])


def job_name(job): return str(job.get('name') or 'A job').removeprefix('octavian-').replace('-', ' ').capitalize()


def recent(jobs):
    items = []
    for line in (LOG.read_text(errors='replace').splitlines() if LOG.exists() else [])[-60:]:
        m = re.match(r'- (\d{4}-\d\d-\d\d) (\d\d:\d\d) (.+)', line)
        if not m: continue
        text = re.sub(r'^Critic answered.*', 'Got a second opinion from Gemini', m[3])
        items.append({'at': f'{m[1]}T{m[2]}', 'text': text[:300], 'bad': bool(re.search(r'\bfail', text, re.I))})
    for job in jobs:
        if job.get('last_run_at') and job.get('last_status') not in (None, 'ok'):
            items.append({'at': job['last_run_at'][:16], 'text': f'{job_name(job)} did not finish', 'why': str(job.get('last_error') or '')[:300], 'bad': True})
    items.sort(key=lambda i: i['at'], reverse=True)
    out = []
    for i in items:                            # the same thing several times in a row is one line
        if out and (out[-1]['text'], out[-1]['at'][:10]) == (i['text'], i['at'][:10]): out[-1]['times'] = out[-1].get('times', 1) + 1
        else: out.append(i)
    return out[:12]


def coding():
    tasks = []
    for file in sorted(CODE.glob('*/*.json')):
        try: d = json.loads(file.read_text())
        except (OSError, ValueError): continue
        tasks.append({'name': f'{file.parent.name}: {file.stem.replace("-", " ")}', 'state': str(d.get('state', 'unknown'))[:100], 'says': str(d.get('says', ''))[:1500],
                      'bad': 'FAILED' in str(d.get('state'))})
    return tasks


def now(): return datetime.now(promises.ZoneInfo('America/Toronto')).replace(tzinfo=None)


def decided():
    import apply
    since = (now() - timedelta(days=4)).isoformat()
    return [{**{k: c[k] for k in ('id', 'what', 'why', 'at')}, 'undo': True} for c in reversed(apply.load().get('decided', [])) if c['at'] > since]


def everything(ask):
    problems = []
    def safely(what, read, otherwise):
        try: return read()
        except Exception as e: problems.append(f'{what} could not be read ({type(e).__name__})'); return otherwise
    jobs = safely('His schedule', lambda: ask('GET', '/api/jobs')['jobs'], [])
    return {'calendar': calendar(), 'suite': safely('Mail, school and projects', lambda: suite.everything(_calendar['events'], now()), None), 'promises': safely('Your promises', promise_list, []), 'waiting': safely('What waits for you', waiting, []),
            'asking': safely('Questions in other chats', asking, []),
            'broken': watch.broken(),
            'decided': safely('What he decided', decided, []),
            'recent': safely('What he did', lambda: recent(jobs), []), 'coding': safely('His coding tasks', coding, []),
            'schedules': [{'id': j['id'], 'name': job_name(j), 'on': bool(j.get('enabled')), 'when': str(j.get('schedule_display') or (j.get('schedule') or {}).get('expr') or ''), 'next': j.get('next_run_at') or '', 'last': j.get('last_run_at') or '', 'bad': str(j.get('last_error') or 'It failed')[:300] if j.get('last_status') not in (None, 'ok') else '', 'now': bool(j.get('live_execution'))} for j in jobs],
            'next': [{'name': job_name(j), 'at': j['next_run_at'], 'often': str((j.get('schedule') or {}).get('expr', '')).startswith('*/'), 'ok': j.get('last_status') != 'error'}
                     for j in jobs if j.get('enabled') and j.get('next_run_at')], 'problems': problems}
