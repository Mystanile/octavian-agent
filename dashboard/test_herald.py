"""Run: python3 test_herald.py. Makes no sound."""
import os
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
import os, tempfile
os.environ['OCTAVIAN_STORE'] = tempfile.mkdtemp()
from datetime import datetime
import herald
at = lambda t: datetime.fromisoformat(f'2026-12-24T{t}')
base = {'events': [{'day': '2026-12-24', 'from': '14:00', 'to': '15:00', 'title': 'Call with Sam', 'place': 'Robarts'}, {'day': '2026-12-24', 'from': '', 'to': '', 'title': 'Holiday', 'place': ''}], 'promises': [{'n': 1, 'days': 0, 'text': 'Send the form'}],
        'questions': {}, 'jobs': [], 'applications': [], 'mail': [{'kind': 'reply'}], 'talking': False}
heard, free = [], lambda *_: ''
go = lambda t, hush=free, **more: (herald._at.update(spoke=0), herald.step(at(t), {**base, **more}, say=lambda text, voice: heard.append(text), hush=hush))[1]
assert go('12:30') == '' and go('12:31') == '', 'the first time, everything is old news'
assert go('13:51') == 'Call with Sam starts in 9 minutes, at Robarts.' and go('13:52') == '', 'once'
job = {'id': 'a', 'state': 'done', 'rounds': 1, 'text': 'Compare **three** laptops. Then more', 'at': at('13:52').timestamp()}
assert go('13:53', lambda *_: 'away', jobs=[job]) == '' and go('13:58', jobs=[job]) == 'I am done with this: Compare three laptops.', 'he keeps it until you are back'
apps = [{'id': str(n), 'needs': 'letter', 'company': 'Acme'} for n in range(3)]
assert go('15:00', applications=apps) == '3 applications have a cover letter for you to read, for one Acme.' and go('15:01', applications=apps) == ''
assert go('17:01') == 'You promised this for today: Send the form.'
assert go('07:10') == 'Good morning. First is Call with Sam at 2 in the afternoon. One email needs a reply. You promised for today: Send the form.' and go('07:11') == ''
herald._at['spoke'] = herald.time.time(); assert herald.step(at('17:05'), {**base, 'questions': {'q': {'what': 'Delete it?'}}}, say=lambda *a: heard.append(a), hush=free) == '', 'not twice in two minutes'
s = {'on': True, 'from': 7, 'to': 23}; herald.there, herald.on_a_call = lambda: True, lambda: False
assert herald.quiet(at('23:30'), base, s) == 'night' and herald.quiet(at('14:20'), base, s) == 'busy' and herald.quiet(at('16:00'), {**base, 'talking': True}, s) == 'talking' and herald.quiet(at('16:00'), base, s) == '' and herald.quiet(at('16:00'), base, {**s, 'on': False}) == 'off'
herald.on_a_call = lambda: True; assert herald.quiet(at('16:00'), base, s) == 'away'
assert 'error' in herald.choose({'from': 99}) and 'error' in herald.choose({'on': 'yes'}) and herald.choose({'on': False})['on'] is False and herald.settings()['from'] == 7
print('herald ok')
