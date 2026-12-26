"""Myst's paid online work: hours, pay, the end of the day's timer and what is still unpaid.

Octavian keeps the books. He never does the tasks: they pay for Myst's own judgment, and a task done by an AI could cost the account."""
import json, os, re, threading, time
from datetime import datetime, timedelta
from pathlib import Path

from mail import ME

FILE = Path(os.environ.get('OCTAVIAN_STORE', Path.home() / '.octavian')) / 'suite/paid.json'
LONGEST = 10 * 3600                                         # a timer that ran longer was forgotten
_lock = threading.RLock()


def load():
    try: return json.loads(FILE.read_text())
    except (OSError, ValueError): return {'work': [], 'running': None}


def save(d):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    part = FILE.with_suffix('.part'); part.touch(0o600); part.write_text(json.dumps(d, ensure_ascii=False)); part.replace(FILE)


def show(now):
    d = load(); week = (now - timedelta(days=now.weekday())).strftime('%Y-%m-%d')
    cents = lambda rows: round(sum(w['minutes'] / 60 * w['rate'] * 100 for w in rows))
    this = [w for w in d['work'] if w['day'] >= week]
    return {'name': ME['paid_work']['name'], 'link': ME['paid_work']['link'], 'running': d['running'], 'week': {'minutes': sum(w['minutes'] for w in this), 'cents': cents(this)}, 'unpaid': cents(w for w in d['work'] if not w['paid']),
            'all': cents(d['work']), 'work': d['work'][::-1][:60], 'projects': list({w['project']: w['rate'] for w in d['work']}.items())[-8:][::-1]}


def do(b, now):
    what, project = b.get('do'), re.sub(r'\s+', ' ', str(b.get('project') or '')).strip()[:120]
    with _lock:
        d = load()
        try: rate, minutes = float(b.get('rate') or 0), float(b.get('minutes') or 0)
        except (TypeError, ValueError): return {'error': 'Type the pay and the time as numbers.'}
        if not 0 <= rate <= 500 or not 0 <= minutes <= 900: return {'error': 'That pay or time cannot be right.'}
        if what == 'start':
            if d['running']: return {'error': 'The timer runs already.'}
            if not project or not rate: return {'error': 'Name the project and its pay for one hour.'}
            d['running'] = {'project': project, 'rate': rate, 'at': time.time()}
        elif what == 'stop':
            if not d['running']: return {'error': 'No timer runs.'}
            r, long = d['running'], time.time() - d['running']['at']
            if long > LONGEST and not minutes: return {'error': 'That timer ran more than ten hours. Type how many minutes you really worked.', 'ask': True}
            d['work'].append({'id': f'{time.time_ns():x}', 'day': datetime.fromtimestamp(r['at']).strftime('%Y-%m-%d'), 'project': r['project'], 'rate': r['rate'], 'minutes': round(minutes or long / 60, 1), 'paid': False}); d['running'] = None
        elif what == 'add':
            if not project or not rate or not minutes: return {'error': 'Give the project, its pay for one hour and the minutes.'}
            d['work'].append({'id': f'{time.time_ns():x}', 'day': f'{now:%Y-%m-%d}', 'project': project, 'rate': rate, 'minutes': minutes, 'paid': False})
        elif what == 'paid':
            for w in d['work']: w['paid'] = True
        elif what == 'drop': d['work'] = [w for w in d['work'] if w['id'] != b.get('id')]
        else: return {'error': 'Nothing to do.'}
        save(d)
    return {'ok': True, **show(now)}


if __name__ == '__main__':
    import tempfile
    FILE = Path(tempfile.mkdtemp()) / 'suite/paid.json'; now = datetime(2026, 12, 24, 12)
    assert 'error' in do({'do': 'start', 'project': 'x'}, now) and 'error' in do({'do': 'add', 'project': 'x', 'rate': 'a'}, now) and 'error' in do({'do': 'stop'}, now)
    assert do({'do': 'add', 'project': 'Chess code', 'rate': 40, 'minutes': 90}, now)['unpaid'] == 6000
    assert do({'do': 'start', 'project': 'B', 'rate': 25}, now)['running']['project'] == 'B' and 'error' in do({'do': 'start', 'project': 'C', 'rate': 25}, now)
    d = load(); d['running']['at'] -= 3600; save(d); s = do({'do': 'stop'}, now); assert s['running'] is None and s['unpaid'] == 8500, s
    do({'do': 'start', 'project': 'B', 'rate': 25}, now); d = load(); d['running']['at'] -= 11 * 3600; save(d)
    assert do({'do': 'stop'}, now)['ask'] and do({'do': 'stop', 'minutes': 60}, now)['unpaid'] == 11000 and do({'do': 'paid'}, now)['unpaid'] == 0 and show(now)['all'] == 11000
    print('paid ok')
