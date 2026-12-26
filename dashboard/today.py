"""The next six weeks from Myst's calendars, as JSON. Reads them exactly as the morning brief does. Run with the brief's Python."""
import json, re, sys
from datetime import datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
LINE = re.compile(r'- (\w{3} \w{3} \d\d) (?:(all day)|(\d\d:\d\d)-(\d\d:\d\d)) \| (.*) \[(.*?)\]', re.S)


AHEAD = 45


def parse(lines, now):
    days = {f'{d:%a %b %d}': f'{d:%Y-%m-%d}' for d in (now + timedelta(days=i) for i in range(AHEAD))}
    out = []
    for line in lines:
        m = LINE.fullmatch(line)
        if not m: continue
        title, _, place = m[5].partition(' @ ')
        # One that began before today is still going on, so it belongs to today.
        event = {'day': days.get(m[1], f'{now:%Y-%m-%d}'), 'from': m[3] or '', 'to': m[4] or '', 'title': title.strip()[:200],
                    'place': ' '.join(place.split())[:200], 'calendar': m[6][:80]}
        same = ('day', 'from', 'to', 'title')      # two calendars can hold the same event
        if not any(all(e[k] == event[k] for k in same) for e in out): out.append(event)
    return out


if __name__ == '__main__':
    import morning_brief
    morning_brief.DAYS = AHEAD
    now = datetime.now(morning_brief.TZ)
    try:
        lines, problems = morning_brief.events(now)
        print(json.dumps({'events': parse(lines, now), 'unread': sum(not LINE.fullmatch(l) for l in lines), 'problems': problems}))
    except Exception as e:                     # never the message: it could hold a calendar address, which is a secret
        print(json.dumps({'events': [], 'unread': 0, 'problems': [f'the calendars could not be read ({type(e).__name__})']}))
