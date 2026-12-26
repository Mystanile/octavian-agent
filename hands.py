"""What Octavian does for Myst from any chat, dashboard or Discord. Run it with the brief's Python.

  hands.py event "title" "2026-12-28 14:00" "2026-12-28 15:30" ["place"]    adds it to Google Calendar
  hands.py move  "title" "2026-12-28" "2026-12-29 14:00"                    moves one event: which one, its day, its new start
  hands.py send  "to@example.com" "subject" <<'EOF' ... EOF                 asks Myst, then the dashboard sends it. Text that sounds like a machine comes back.
                                                                            Only for words that Myst wrote or dictated: add "as is"
  hands.py job   "a big task, in full sentences"                            works on it in the background until it is done
  hands.py jobs                                                             how those are going
  hands.py apply status | start | pause                                     the job applications

It never sends mail itself: `send` only puts it in the outbox, and only Myst's yes, on the page or the phone, sends it."""
import base64, json, os, re, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from morning_brief import TZ, USER, secret
from promises import home

STORE = Path(os.environ.get('OCTAVIAN_STORE', home() / '.octavian'))
DAV = os.environ.get('OCTAVIAN_DAV', f'https://www.google.com/calendar/dav/{USER}/events/')


def put(folder, record):
    """One small file, readable only by Myst. The dashboard's server picks it up."""
    place = STORE / folder
    place.mkdir(parents=True, exist_ok=True); place.chmod(0o700)
    id = f'{time.time_ns():x}'
    part = place / f'{id}.part'
    part.touch(0o600); part.write_text(json.dumps({'id': id, 'at': time.time(), **record}, ensure_ascii=False)); part.replace(place / f'{id}.json')
    return id


def when(text): return datetime.strptime(text.strip(), '%Y-%m-%d %H:%M').replace(tzinfo=TZ)


def dav(method, url, body=None, **headers):
    key = base64.b64encode(f"{USER}:{secret('octavian-gmail')}".encode()).decode()
    r = urllib.request.Request(url, method=method, data=body, headers={'Authorization': f'Basic {key}', **{k.replace('_', '-'): v for k, v in headers.items()}})
    try:
        with urllib.request.urlopen(r, timeout=40) as answer: return answer.read()
    except urllib.error.HTTPError as e: sys.exit(f'Google Calendar said no (error {e.code}). Nothing was changed.')


def noted(title, start, end, place='', gone=''):
    """Google can take hours to show a change in the feed the dashboard reads, so it is kept here for two days as well."""
    file = STORE / 'suite/added.json'
    file.parent.mkdir(parents=True, exist_ok=True)
    try: old = [e for e in json.loads(file.read_text()) if e['at'] > time.time() - 172800]
    except (OSError, ValueError, KeyError): old = []
    part = file.with_suffix('.part'); part.touch(0o600)
    part.write_text(json.dumps(old + [{'day': f'{start:%Y-%m-%d}', 'from': f'{start:%H:%M}', 'to': f'{end:%H:%M}', 'title': title, 'place': place, 'calendar': 'Google', 'at': time.time(), 'gone': gone}], ensure_ascii=False)); part.replace(file)


def event(title, start, end, place=''):
    import icalendar
    a, b = when(start), when(end)
    if b <= a: sys.exit('It ends before it starts. Nothing was added.')
    e, cal, uid = icalendar.Event(), icalendar.Calendar(), f'{uuid.uuid4()}@octavian'
    cal.add('prodid', '-//Octavian//'); cal.add('version', '2.0')
    e.add('uid', uid); e.add('summary', title); e.add('dtstart', a); e.add('dtend', b); e.add('dtstamp', datetime.now(TZ))
    if place: e.add('location', place)
    cal.add_component(e)
    dav('PUT', f'{DAV}{uid}.ics', cal.to_ical(), Content_Type='text/calendar; charset=utf-8', If_None_Match='*')
    noted(title, a, b, place)
    print(f'Added "{title}", {a:%A %B %-d, %H:%M} to {b:%H:%M}.')


def move(title, day, start):
    import icalendar
    first, new = datetime.strptime(day, '%Y-%m-%d').replace(tzinfo=TZ), when(start)
    utc = lambda d: d.astimezone(__import__('zoneinfo').ZoneInfo('UTC')).strftime('%Y%m%dT%H%M%SZ')
    found = dav('REPORT', DAV, f'''<?xml version="1.0"?><c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/><c:calendar-data/></d:prop>
<c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"><c:time-range start="{utc(first)}" end="{utc(first + timedelta(days=1))}"/></c:comp-filter></c:comp-filter></c:filter></c:calendar-query>'''.encode(), Depth='1', Content_Type='application/xml')
    hits = []
    for r in ElementTree.fromstring(found).iter('{DAV:}response'):
        data = r.findtext('.//{urn:ietf:params:xml:ns:caldav}calendar-data')
        if not data: continue
        cal = icalendar.Calendar.from_ical(data); events = cal.walk('VEVENT')
        if title.lower() in str(events[0].get('summary', '')).lower(): hits.append((r.findtext('{DAV:}href'), r.findtext('.//{DAV:}getetag'), cal, events))
    if len(hits) != 1: sys.exit(f"{len(hits)} events on {day} match that name. Nothing was changed." + ''.join(f"\n- {h[3][0].get('summary')}" for h in hits))
    href, tag, cal, events = hits[0]
    e = events[0]
    if len(events) > 1 or 'rrule' in e or e.get('attendee'): sys.exit('That one repeats or has other people in it, so Myst has to move it. Nothing was changed.')
    if not isinstance(e['dtstart'].dt, datetime): sys.exit('That is an all-day event. Nothing was changed.')
    long = (e['dtend'].dt - e['dtstart'].dt) if 'dtend' in e else e['duration'].dt if 'duration' in e else timedelta(hours=1)
    for name in ('dtstart', 'dtend', 'duration'): e.pop(name, None)
    e.add('dtstart', new); e.add('dtend', new + long)
    root = re.match(r'https?://[^/]+', DAV)[0]
    dav('PUT', root + href, cal.to_ical(), Content_Type='text/calendar; charset=utf-8', If_Match=tag)
    noted(str(e['summary']), new, new + long, str(e.get('location', '')), day)
    print(f"Moved \"{e['summary']}\" to {new:%A %B %-d, %H:%M}.")


def send(to, subject, words=''):
    body = sys.stdin.read().strip()
    if not re.fullmatch(r'[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+', to): sys.exit('Give one plain email address.')
    if not body or len(body) > 20000 or '\n' in subject: sys.exit('The message is empty, too long, or the subject has more than one line.')
    sys.path.append(str(Path(__file__).resolve().parent / 'dashboard')); import reader
    if words != 'as is' and (bad := reader.slop(body)): sys.exit('Not put in the outbox. ' + '; '.join(bad) + '.\nWrite it again in plain words, or run it through dashboard/reader.py, then send that.')
    put('outbox', {'to': to, 'subject': subject[:300], 'body': body})
    print('It waits for his yes, on the page and on his phone. It is NOT sent yet, so do not say that it is.')


def jobs():
    try: known = json.loads((STORE / 'jobs/jobs.json').read_text())
    except (OSError, ValueError): known = {}
    print('\n'.join(f"- {j['state']}: {j['text'][:120]} | {j.get('last', '')[:300]}" for j in list(known.values())[-10:]) or 'No background jobs.')


def apply(do):
    d = json.loads((STORE / 'apply/jobs.json').read_text())
    if do in ('start', 'pause'): put('apply/ask', {'do': do})
    elif do != 'status': sys.exit(__doc__)
    count = {}
    for j in d['jobs'].values(): count[j['state']] = count.get(j['state'], 0) + 1
    print(f"Switched {'on' if d['on'] else 'off'} until now. " + ', '.join(f'{n} {s}' for s, n in count.items()))
    if len(d['answers']) < 12: print('He cannot start yet: Myst must first answer the questions in Applications on the dashboard, once. Only Myst knows those answers.')
    elif do == 'start': print('Starting. Accounts, forms and sending all happen there by themselves, so do not do them in this chat.')
    print('What only Myst can do, all on the dashboard under Work (say these, never ask for a password in the chat):')
    waits = [j for j in d['jobs'].values() if j['state'] == 'waiting']
    for need, what in (('answers', 'jobs with questions, each question once'), ('human', 'human checks'), ('letter', 'jobs that wait until Myst has scored enough of your cover letters (Work screen)'), ('login', 'sign-ins'), ('transcript', 'transcript needed'), ('look', 'where he is stuck')):
        if of := [j for j in waits if j.get('needs') == need]: print(f"- {len(of)} {what}: " + '; '.join(f"{j['company']}, {j['role']}" for j in of))
    print('Sent: ' + ('; '.join(f"{j['company']}, {j['role']}" for j in d['jobs'].values() if j['state'] == 'sent') or 'none yet'))


if __name__ == '__main__':
    do = {'event': event, 'move': move, 'send': send, 'jobs': jobs, 'apply': apply, 'job': lambda text: (put('jobs/new', {'text': text[:8000]}), print('Started. It shows under Jobs, and Myst hears about it when it is done.'))}
    try: do[sys.argv[1]](*sys.argv[2:])
    except (KeyError, IndexError, TypeError, ValueError) as e: sys.exit(f'{type(e).__name__}: {e}\n\n{__doc__}')
