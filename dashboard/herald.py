"""Octavian speaks up by himself, out loud on this Mac: what starts soon, what he finished, what he needs, and good morning.

Fixed rules decide, not an AI. He keeps quiet at night, while the screen is off or locked, while another app uses the microphone
(a call), in a class, exam or meeting, and while you two are talking. What he could not say then, he says in one go when you are back."""
import ctypes, os, re, subprocess, tempfile, threading, time
from datetime import datetime, timedelta
from pathlib import Path

import jobs, keeper, speech
from mail import ME

FILE = Path(os.environ.get('OCTAVIAN_STORE', Path.home() / '.octavian')) / 'herald.json'
START = {'on': True, 'from': 7, 'to': 23}
APART = 120                                                 # seconds between two times he speaks, except for something that starts soon
BUSY = re.compile(r'\b(class|lecture|tutorial|lab|practical|exam|midterm|final|quiz|test|meeting|interview|call|sync)\b', re.I)
_lock, _at = threading.RLock(), {'spoke': 0.0}


def settings(): return {**START, **{k: v for k, v in jobs.load(FILE).items() if k in START}}


def choose(body):
    new = {k: body[k] for k in START if k in body}
    if any(type(v) is not type(START[k]) for k, v in new.items()) or not all(0 <= new.get(k, 0) <= 24 for k in ('from', 'to')): return {'error': 'Choose hours from 0 to 24.'}
    with _lock: jobs.save({**jobs.load(FILE), **new}, FILE)
    return settings()


def clock(t):
    h, m = map(int, t.split(':')); half = 'in the morning' if h < 12 else 'in the afternoon' if h < 18 else 'tonight'
    return f"{h % 12 or 12}{f':{m:02}' if m else ''} {half}"


def few(names): return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def clean(text, most=160):
    text = re.sub(r'\s+', ' ', re.sub(r'https?://\S+|[*_`#\[\]]', '', str(text))).strip()
    first = re.split(r'(?<=[.!?]) ', text)[0]
    return (first if len(first) <= most else first[:most].rsplit(' ', 1)[0]).rstrip('.!?,;:')


def news(now, d):
    """What is worth saying: [(key, words, soon)]. d: events, promises, questions, jobs, applications, mail."""
    out, today = [], f'{now:%Y-%m-%d}'
    timed = sorted((e for e in d['events'] if e['day'] == today and e.get('from')), key=lambda e: e['from'])
    for e in timed:
        left = (datetime.fromisoformat(f"{today}T{e['from']}") - now).total_seconds() / 60
        if 0 < left <= 10: out.append((f"event {today} {e['from']} {e['title']}", f"{clean(e['title'])} starts in {round(left) or 1} {'minute' if round(left) <= 1 else 'minutes'}{', at ' + clean(e['place'], 50) if e.get('place') and 'http' not in e['place'] else ''}.", True))
    if d.get('desk'): out.append((f"desk {d['desk']['request']}", 'I need a yes from you on my desk.', False))
    for b in d.get('broken', []): out.append((f"broken {b['name']} {today}", f"A part of me stopped working: {clean(b['name'], 60)}.", False))
    for id, q in d['questions'].items(): out.append((f'question {id}', 'I need a yes or a no from you: ' + clean(q['what']) + '.', False))
    said = {'done': ('I am done with this', '.'), 'failed': ('This did not work', '. The reason is on the screen.'), 'asks': ('I have a question about this', '. It is on the screen.')}
    for j in d['jobs']:
        if j['state'] in said and now.timestamp() - (j['at'] or 0) < 12 * 3600: out.append((f"job {j['id']} {j['state']} {j['rounds']}", f"{said[j['state']][0]}: {clean(j['text'], 90)}{said[j['state']][1]}", False))
    for need in sorted({a['needs'] for a in d['applications']}):
        some = [a for a in d['applications'] if a['needs'] == need]
        words = {'letter': 'a cover letter for you to read', 'human': 'a check that you are human', 'login': 'a login', 'answers': 'a question for you', 'transcript': 'your transcript missing', 'look': 'a page I am stuck on'}.get(need, 'something for you')
        out += [(f"apply {a['id']} {need}", '', False) for a in some[1:]]
        out.append((f"apply {some[0]['id']} {need}", f"The application to {clean(some[0]['company'], 40)} has {words}." if len(some) == 1 else f"{len(some)} applications have {words}, for one {clean(some[0]['company'], 40)}.", False))
    for m in d['mail']:
        if (who := ME['paid_work'])['from'] and who['from'] in str(m.get('from', '')).lower(): out.append((f"paid {m['id']}", f"{who['name']} wrote: {clean(m['line'])}.", False))
    if now.hour >= 17:
        for p in d['promises']:
            if p['days'] <= 0: out.append((f"promise {p['n']} {today}", f"You promised this for {'today' if p['days'] == 0 else 'an earlier day'}: {clean(p['text'])}.", False))
    if 5 <= now.hour < 12:
        ahead = [e for e in timed if e['from'] > f'{now:%H:%M}']
        parts = [f"{'First is' if n == 0 else 'then'} {clean(e['title'], 60)} at {clock(e['from'])}" for n, e in enumerate(ahead[:3])]
        reply, due = sum(m['kind'] == 'reply' for m in d['mail']), [clean(p['text'], 80) for p in d['promises'] if p['days'] == 0]
        out.insert(0, (f'morning {today}', ' '.join(filter(None, ['Good morning.', ', '.join(parts) + '.' if parts else 'Your calendar is empty for the rest of today.', f"{'One email needs' if reply == 1 else f'{reply} emails need'} a reply." if reply else '', f'You promised for today: {few(due[:3])}.' if due else ''])), False))
    return out


def on_a_call():
    """Does another app listen to a microphone now? His own page does not count (it lives in WebKit)."""
    ca, cf = ctypes.CDLL('/System/Library/Frameworks/CoreAudio.framework/CoreAudio'), ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    code = lambda s: int.from_bytes(s.encode(), 'big')
    def ask(thing, what, into):
        where, size = (ctypes.c_uint32 * 3)(code(what), code('glob'), 0), ctypes.c_uint32(ctypes.sizeof(into))
        return size.value // 4 if ca.AudioObjectGetPropertyData(ctypes.c_uint32(thing), where, 0, None, ctypes.byref(size), ctypes.byref(into)) == 0 else 0
    apps = (ctypes.c_uint32 * 512)()
    for app in apps[:ask(1, 'prs#', apps)]:
        busy, name = ctypes.c_uint32(), ctypes.c_void_p()
        if not ask(app, 'piri', busy) or not busy.value: continue
        text = ctypes.create_string_buffer(300)
        if ask(app, 'pbid', name) and name.value: cf.CFStringGetCString(name, text, 300, 0x08000100); cf.CFRelease(name)
        if b'WebKit' not in text.value and b'octavian' not in text.value.lower(): return True
    return False


def there(): return keeper.screen_on() and b'"CGSSessionScreenIsLocked"=Yes' not in subprocess.run(['/usr/sbin/ioreg', '-n', 'Root', '-d1', '-w0'], capture_output=True, timeout=10).stdout


def quiet(now, d, s):
    """Why he should hold his tongue now, or ''."""
    if not s['on']: return 'off'
    if not (s['from'] <= now.hour < s['to'] if s['from'] <= s['to'] else now.hour >= s['from'] or now.hour < s['to']): return 'night'
    for e in d['events']:
        if e['day'] == f'{now:%Y-%m-%d}' and e.get('from') and e.get('to') and e['from'] <= f'{now:%H:%M}' < e['to'] and BUSY.search(e['title']): return 'busy'
    if d['talking']: return 'talking'
    return '' if there() and not on_a_call() else 'away'


def aloud(text, voice):
    try: sound = speech.speak(text, voice)
    except Exception: sound = speech.speak(text, speech.FALLBACK)
    with tempfile.NamedTemporaryFile(suffix='.wav') as f:
        f.write(sound); f.flush()
        subprocess.run(['/usr/bin/afplay', f.name], timeout=120, capture_output=True)


def step(now, d, say=aloud, voice=speech.DEFAULT, hush=quiet):
    """One look. Returns what he said."""
    with _lock:
        kept, s = jobs.load(FILE), settings()
        said, found = kept.get('said'), news(now, d)
        if said is None:                                    # the first time, what is there already is old news
            jobs.save({**kept, 'said': {k: now.timestamp() for k, _, _ in found}}, FILE); return ''
        fresh = [f for f in found if f[0] not in said]
        if not fresh or hush(now, d, s): return ''
        if time.time() - _at['spoke'] < APART and not any(f[2] for f in fresh): return ''
        words = [w for _, w, _ in sorted(fresh, key=lambda f: not f[2]) if w]
        if len(words) > 4: words = words[:4] + [f'And {len(words) - 4} more on the screen.']
        old = (now - timedelta(days=3)).timestamp()
        jobs.save({**kept, 'said': {**{k: t for k, t in said.items() if t > old or any(k == f[0] for f in found)}, **{k: now.timestamp() for k, _, _ in fresh}}}, FILE)      # written first: never the same thing twice
        _at['spoke'] = time.time()
    text = ' '.join(words)
    say(text, voice)
    return text


def start(read, voice, now):
    def loop():
        while True:
            time.sleep(15)
            try: step(now(), read(), voice=voice())
            except RuntimeError: pass                           # just started: the calendar is not read yet
            except Exception as e: print(f'Speaking up: {type(e).__name__}', flush=True)
    threading.Thread(target=loop, daemon=True).start()
