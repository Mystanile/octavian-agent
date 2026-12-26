"""Looks after Octavian: a backup every day, and a warning when a part of him stops working. Used by server.py.

A backup is one zip in ~/.octavian/backups, 14 are kept. It holds what cannot be downloaded again: who he is, his settings, his chats,
his skills, the applications with their answers, and the notes. No keys, no passwords: after a new start you make those anew."""
import os, re, sqlite3, tempfile, threading, time, zipfile
from datetime import datetime
from pathlib import Path

HOME = Path.home()
HIS, ENGINE, NOTES = HOME / '.octavian', HOME / '.hermes/profiles/octavian', HOME / 'Brain'
KEEP, EVERY, LOOK = 14, 20 * 3600, 600
SECRET = re.compile(r'(^|/)(\.env.*|auth\.(json|lock)|google-reader\.json|\.state.*|.*\.(key|pem|sock|lock)|.*token.*|.*secret.*|\.git|node_modules|__pycache__|vault|\.DS_Store)(/|$)', re.I)
PARTS = [(HIS, ['apply/jobs.json', 'apply/resume.pdf', 'apply/transcript.pdf', 'apply/before', 'apply/sent', 'jobs', 'herald.json', 'desk.yaml', 'suite']), (ENGINE, ['config.yaml', 'profile.yaml', 'SOUL.md', 'skills', 'cron', 'scripts', 'plugins', 'memories']), (NOTES, ['.'])]
_bad, _broken = {}, []


def backup(folder=HIS / 'backups', parts=PARTS, chats=ENGINE / 'state.db', now=None):
    """Makes one, checks that it opens, and only then drops the oldest."""
    folder.mkdir(mode=0o700, exist_ok=True); new = folder / f'{now or datetime.now():%Y-%m-%d-%H%M}.zip'; half = new.with_suffix('.half')
    half.unlink(missing_ok=True); half.touch(0o600)
    with zipfile.ZipFile(half, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, names in parts:
            for name in names:
                top = root / name
                for f in [top] if top.is_file() else sorted(top.rglob('*')) if top.is_dir() else []:
                    inside = f.relative_to(root).as_posix()
                    if f.is_file() and not SECRET.search(inside) and f.stat().st_size < 50e6: z.write(f, f'{"hermes" if root == ENGINE else root.name.strip(".")}/{inside}')
        if chats.exists():
            with tempfile.TemporaryDirectory() as t:         # a copy made by SQLite itself is whole, also while he is talking
                old, copy = sqlite3.connect(f'file:{chats}?mode=ro', uri=True), sqlite3.connect(f'{t}/chats.db')
                old.backup(copy); old.close(); fine = copy.execute('PRAGMA quick_check').fetchone()[0]; copy.close()
                if fine != 'ok': raise ValueError('the chats could not be copied whole')
                z.write(f'{t}/chats.db', 'octavian/chats.db')
    with zipfile.ZipFile(half) as z:
        if z.testzip() or len(z.namelist()) < 2: raise ValueError('the backup does not open')
    half.rename(new)
    for f in sorted(folder.glob('????-??-??-????.zip'))[:-KEEP]: f.unlink()
    return new


def newest(folder=HIS / 'backups'):
    return max((f.stat().st_mtime for f in folder.glob('????-??-??-????.zip')), default=0) if folder.exists() else 0


def look(checks):
    """Two looks in a row must find the same part broken, so that one lost moment of Wi-Fi is no alarm. All of them at once means there is no internet."""
    bad = {c['name']: c['bad'] for c in checks if c['bad']}
    lasting = [{'name': n, 'bad': b} for n, b in bad.items() if n in _bad]
    _bad.clear(); _bad.update(bad); _broken[:] = lasting
    return lasting


def broken(): return list(_broken)


def start(health):
    def loop():
        time.sleep(90)                                       # Hermes and the calendar need a moment after a start
        while True:
            checks = []
            try: checks = health()
            except Exception as e: checks = [{'name': 'The checks', 'bad': type(e).__name__}]
            try:
                if time.time() - newest() > EVERY: backup()
            except Exception as e: checks.append({'name': 'The daily backup', 'bad': f'did not work ({type(e).__name__}: {str(e)[:80]})'}); print(f'Backup: {type(e).__name__}: {str(e)[:90]!r}', flush=True)
            look(checks); time.sleep(LOOK)
    threading.Thread(target=loop, daemon=True).start()
