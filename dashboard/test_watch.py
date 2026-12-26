"""Run: python3 test_watch.py. The backup and the warnings, in a throwaway folder. A second."""
import os
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
import sqlite3, tempfile, zipfile
from datetime import datetime
from pathlib import Path
import watch

t = Path(tempfile.mkdtemp()); his, eng = t / '.his', t / 'engine'
for f in ('apply/jobs.json', 'apply/chrome/Cookies', 'google-reader.json', 'suite/a.csv', 'suite/my_token.json'): (his / f).parent.mkdir(parents=True, exist_ok=True); (his / f).write_text('x')
for f in ('.env', 'SOUL.md', 'skills/one/SKILL.md', 'skills/one/.env.local', 'auth.json'): (eng / f).parent.mkdir(parents=True, exist_ok=True); (eng / f).write_text('x')
db = sqlite3.connect(eng / 'state.db'); db.execute('create table m(a)'); db.execute('insert into m values(7)'); db.commit()
make = lambda day: watch.backup(t / 'backups', [(his, ['apply/jobs.json', 'google-reader.json', 'suite', 'gone']), (eng, ['.'])], eng / 'state.db', datetime(2026, 12, day))
one = make(1); names = set(zipfile.ZipFile(one).namelist())
assert {'his/apply/jobs.json', 'his/suite/a.csv', 'engine/SOUL.md', 'engine/skills/one/SKILL.md', 'octavian/chats.db'} <= names and not any(w in n for n in names for w in ('.env', 'auth', 'token', 'reader', 'Cookies')), names
zipfile.ZipFile(one).extract('octavian/chats.db', t); assert sqlite3.connect(t / 'octavian/chats.db').execute('select a from m').fetchone() == (7,)
assert oct(one.stat().st_mode)[-3:] == '600' and watch.newest(t / 'backups') > 0 and watch.newest(t / 'no') == 0
for day in range(2, 18): make(day)
left = sorted(f.name for f in (t / 'backups').iterdir()); assert len(left) == 14 and left[0].startswith('2026-12-04'), left
bad = [{'name': 'Gmail', 'bad': 'does not answer'}, {'name': 'GitHub', 'bad': ''}]
assert watch.look(bad) == [] and watch.look(bad) == [{'name': 'Gmail', 'bad': 'does not answer'}] and watch.broken() and watch.look([]) == [] and not watch.broken()
print('watch ok')
