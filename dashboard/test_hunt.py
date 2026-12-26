"""Run: ~/.octavian/venv/bin/python test_hunt.py. Looking for new jobs, with stand-in lists. A second."""
import json, os, tempfile
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
os.environ.update(OCTAVIAN_APPLY=tempfile.mkdtemp(), OCTAVIAN_TEST_SITE='http://127.0.0.1:9')
import apply, hunt, suite

J = lambda c, r='Software Engineer Intern', p='Toronto, ON', **k: {'company_name': c, 'title': r, 'locations': [p], 'url': f'https://{c.lower().replace(" ", "")}.com/{len(r)}', 'active': True, 'is_visible': True, 'terms': ['Summer 2027'], 'sponsorship': 'Other', 'date_posted': 1, **k}
many = [J('Acme'), J('Closed', active=False), J('Late', terms=['Fall 2027']), J('Doctor', degrees=['PhD']), J('Nurse', 'Nursing Intern'), J('Citizen', p='Austin, TX', sponsorship='U.S. Citizenship is Required'), J('NoVisa', p='Austin, TX', sponsorship='Does Not Offer Sponsorship'),
        J('Homegrown', sponsorship='Does Not Offer Sponsorship'), J('Abroad', p='Berlin, Germany'), J('Desert', p='Dubai, UAE'), J('Known', 'Data Intern - Summer 2027'), J('Bad', url='javascript:1'), J('Globex'), *(J('Giant', f'{t} Intern') for t in ('Data', 'Robotics', 'Firmware'))]
table = '''| Company | Role | Location | Apply | Date Posted |
|---|---|---|:-:|---|
| **Maple** | Firmware Intern | Ottawa, ON | [![Apply](https://img.shields.io/x)](https://maple.ca/1) | Dec 18, 2026 |
| ↳ | Robotics Intern | Ottawa, ON | <a href="https://maple.ca/2"><img src="https://i.imgur.com/a.png"></a> | 2d |
| Shut | Nurse | Ottawa, ON | closed | 2d |
| ↳ | Nurse Intern | Ottawa, ON | [x](https://shut.ca/9) | 2d |
| Same | Web Intern | Ottawa, ON | [x](https://known.com/old) | 3d |
'''
assert [o['company'] for o in hunt.read('two', table)] == ['Maple', 'Maple', 'Shut', 'Same'], 'a closed job without a link still names the company for the rows under it'
hunt.LISTS = [('one', 'one'), ('two', 'two'), ('gone', 'gone')]
get = lambda u: {'one': json.dumps(many), 'two': table}[u]
suite.STORE = Path(tempfile.mkdtemp()); (suite.STORE / 'tracker.csv').write_text('company,role,link,status\nKnown,Data Intern,,applied\nOther,x,https://www.known.com/old/,applied\n')

found, wrong = hunt.new_ones(hunt.rows(), {}, [], apply.country, get); names = [o['company'] for _, o in found]
assert set(names) == {'Acme', 'Homegrown', 'Abroad', 'Desert', 'Giant', 'Maple'} and names.count('Maple') == 2 and names[-1] == 'Abroad' and wrong == ['gone: KeyError'], (names, wrong)
taken = hunt.by_firm([{'company': 'Eaton Corp', 'role': 'Software Engineering Intern - Research'}])
assert hunt.alike('Eaton', 'Software Engineer Intern (Summer 2027)', taken) and not hunt.alike('Eaton', 'Data Science Intern', taken) and not hunt.alike('Other', 'Software Engineering Intern', taken)
assert not hunt.GULF.search('Iasi, Romania') and [o['company'] for _, o in hunt.pick(found, {})].count('Giant') == 2

# One round: scored, the poor ones out, and nobody is looked at twice
apply.save({'on': False, 'looked': True, 'answers': {}, 'jobs': {}}); asked = []
def think(p):
    rows = [l for l in p.split('JOBS\n')[1].split('\n')]; asked.extend(rows)
    return json.dumps([{'n': n, 'fit': 3 if 'Abroad' in l else 8, 'drop': 'closed' if 'Acme' in l else ''} for n, l in enumerate(rows) if 'Homegrown' not in l])
apply.mail.think = think
assert apply.search('facts', get, lambda l: 'https://maple.ca/1' if l == 'https://maple.ca/2' else l) == 4      # Desert, two of Giant, one of Maple: the other leads to the same page
state = {j['company']: j['state'] for j in apply.load()['jobs'].values()}
assert state == {'Acme': 'dropped', 'Abroad': 'dropped', 'Desert': 'ready', 'Giant': 'ready', 'Maple': 'ready'} and len(asked) == 7, (state, asked)
assert apply.search('facts', get, lambda l: l) == 0 and not any('Homegrown' in l or 'Acme' in l for l in asked[7:])
hunt.ROOM = 4; assert apply.search('facts', get, lambda l: l) is None
print('hunt ok')
