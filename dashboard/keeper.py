"""Runs a daily job again when it was missed or failed because the Mac was asleep. Used by server.py.

The Mac wakes for a few seconds at a time while it sleeps, so a brief that starts then dies halfway. This waits until
the screen is really on, runs the job once more through Hermes, and keeps the Mac from dozing off while it works."""
import ctypes, json, re, subprocess, time
from datetime import datetime, timedelta

LATE, TRIES, APART = timedelta(minutes=5), 2, 1200       # wait a little first, at most twice a day, 20 minutes apart
WINDOW = timedelta(hours=5)                              # a morning brief is no use in the evening


def screen_on():
    cg = ctypes.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
    count = ctypes.c_uint32()
    cg.CGGetOnlineDisplayList(0, None, ctypes.byref(count))
    return count.value > 0 and not cg.CGDisplayIsAsleep(cg.CGMainDisplayID())


def missed(job, now):
    """Did this once-a-day job miss today's time? `now` has a time zone."""
    m = re.fullmatch(r'(\d+) (\d+) \* \* \*', str((job.get('schedule') or {}).get('expr', '')))
    if not m or not job.get('enabled') or job.get('live_execution'): return False
    due = now.replace(hour=int(m[2]), minute=int(m[1]), second=0, microsecond=0)
    if not due + LATE < now < due + WINDOW: return False
    if job.get('created_at') and datetime.fromisoformat(job['created_at']) > due: return False       # it did not exist yet
    if job.get('next_run_at') and datetime.fromisoformat(job['next_run_at']) <= now + timedelta(minutes=2): return False      # about to start
    last = job.get('last_run_at')
    return not (last and datetime.fromisoformat(last) >= due and job.get('last_status') == 'ok')


def check(ask, file, log, now, on=screen_on):
    """One look. Returns the names of the jobs it started again."""
    jobs = ask('GET', '/api/jobs')['jobs']
    for job in jobs:                                     # a daily job is working now: no dozing off for the next two minutes
        if job.get('live_execution') and str((job.get('schedule') or {}).get('expr', '')).endswith(' * * *') and '/' not in job['schedule']['expr'] and on():
            subprocess.Popen(['/usr/bin/caffeinate', '-i', '-t', '120'])
    late = [j for j in jobs if missed(j, now)]
    if not late or not on(): return []
    try: tried = json.loads(file.read_text())
    except (OSError, ValueError): tried = {}
    started, today = [], f'{now:%Y-%m-%d}'
    for job in late:
        times = [t for t in tried.get(job['id'], []) if datetime.fromtimestamp(t, now.tzinfo).strftime('%Y-%m-%d') == today]
        if len(times) >= TRIES or (times and now.timestamp() - times[-1] < APART): continue
        tried[job['id']] = times + [now.timestamp()]
        file.write_text(json.dumps(tried)); file.chmod(0o600)            # written first, so a crash cannot make it repeat
        ask('POST', f"/api/jobs/{job['id']}/run", {})
        started.append(job['name'])
        with log.open('a') as f: f.write(f"- {now:%Y-%m-%d %H:%M} {job['name'].removeprefix('octavian-').replace('-', ' ').capitalize()} was missed while the Mac slept, so it ran again.\n")
    return started


def keep(ask, file, log, zone):
    while True:
        time.sleep(60)
        try: check(ask, file, log, datetime.now(zone))
        except Exception as e: print(f'Could not check the daily jobs: {type(e).__name__}', flush=True)
