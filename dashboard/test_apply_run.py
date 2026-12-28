"""Run: ~/.octavian/venv/bin/python test_apply_run.py. What Myst clicks, and the worker from start to end."""
from apply_stand_in import *
yes['from'] = Q

# Two for each company, where the tracker says so
J = lambda c, fit, **k: {'company': c, 'fit': fit, 'state': 'ready', 'link': 'https://rbc.wd3.myworkdayjobs.com/x', **k}
three = {'a': J('RBC', 5), 'b': J('Royal Bank of Canada', 7, next='pick 2 RBC roles'), 'c': J('RBC', 6), 'd': {**J('NVIDIA', 1), 'link': 'https://n.com'}, 'e': {**J('NVIDIA', 1), 'link': 'https://n.com'}, 'f': {**J('NVIDIA', 1), 'link': 'https://n.com'}}
assert apply.too_many(three) == {'a'} and apply.too_many({**three, 'c': J('RBC', 6, state='sent')}) == {'a'} and apply.too_many({**three, 'c': J('RBC', 6, state='sent'), 'a': J('RBC', 5, state='sent')}) == {'b'}
assert apply.too_many({**three, 'a': J('RBC', 5, kept=True)}) == {'c'}, 'what Myst brings back stays'

# What Myst clicks
d = apply.load(); d['jobs']['j'].update(again=False, pressed=True); assert apply.next_job({**d, 'jobs': {'j': {**d['jobs']['j'], 'state': 'ready'}}}) is None, 'never sends the same one twice'
apply.save({'on': False, 'looked': True, 'answers': {}, 'jobs': {'a': {'state': 'waiting', 'needs': 'answers', 'ask': [{'q': 'Exact date?'}], 'at': '1'}, 'b': {'state': 'waiting', 'needs': 'answers', 'ask': [{'q': 'exact DATE'}], 'at': '1'}}})
assert 'error' in apply.tell({'do': 'start'}) and 'error' in apply.tell({'do': 'answer', 'id': 'a', 'answers': {'Your password': 'x'}})
assert apply.tell({'do': 'answer', 'id': 'a', 'answers': {'Exact date?': 'May 2030'}}) == {'ok': True} and apply.show()['ready'] == 2, 'one answer frees both'
assert apply.tell({'do': 'basics', 'answers': {q: 'x' for q, _ in apply.BASICS}}) == {'ok': True} and apply.show()['on'] and (apply.HOME / 'jobs.json').stat().st_mode & 0o77 == 0

# The worker from start to end: one is sent, one can not log in and is tried again later
import time
got.clear()
row = lambda path: {'company': path, 'role': 'Firmware', 'link': base + path, 'due': '', 'fit': 5}
apply.save({'on': True, 'looked': True, 'answers': {Q: 'Yes'}, 'jobs': {'one': {**row('/'), 'state': 'ready', 'at': '1'}, 'two': {**row('/login'), 'state': 'ready', 'at': '1'}, 'gone': {**row('/x'), 'state': 'ready', 'at': '1', 'fit': 9}}})
apply.facts, apply.suite.TRACKER.work, apply.sort_new = lambda: 'facts', lambda: None, lambda about: {'one': 1, 'two': 1}
def think(prompt):
    if 'we received your application' in prompt: return '{"state": "sent", "why": "Received"}'
    if 'Sign in' in prompt.split('PAGE ')[-1]: return '{"state": "login", "why": "known"}'
    return ai({'state': 'send', 'moves': fill[:2] + fill[3:] + [yes] + send['moves']})(prompt)
apply.mail.think = think
threading.Thread(target=apply.run, args=(tmp / 'log.md',), daemon=True).start()
def until(ok):
    end = time.time() + 40
    while time.time() < end and not ok(apply.load()['jobs']): time.sleep(.3)
    assert ok(apply.load()['jobs']), apply.load()['jobs']
until(lambda j: j['one']['state'] == 'sent' and j['two'].get('looks') == 1 and j['gone']['state'] == 'dropped')
assert len(got) == 1 and 'Applied to /: Firmware' in (tmp / 'log.md').read_text() and list((apply.HOME / 'sent').glob('*.png'))
login = Site.do_GET; Site.do_GET = lambda self: self.page(FORM)          # Myst logged in, in his window
apply.tell({'do': 'show', 'id': 'nobody'}); d = apply.load(); d['jobs']['two']['state'] = 'waiting'; apply.save(d); apply.tell({'do': 'drop', 'id': 'two'}); time.sleep(1); apply.tell({'do': 'back', 'id': 'two'})
until(lambda j: j['two']['state'] == 'sent'); time.sleep(6); assert len(got) == 2, 'each one is sent once'
apply.tell({'do': 'pause'})

# What Myst can do nothing about, he tries again by himself, and gives up after three times. A form that is ready for a look stays
assert apply.by_himself('two', apply.Stop('waiting', 'x', 'look')).state == 'failed', 'he pressed send already, so never again by himself'; apply.change('two', pressed=False)
for n, state in enumerate(('ready', 'ready', 'failed')): s_ = apply.by_himself('two', apply.Stop('waiting', 'No control', 'look')); assert s_.state == state and apply.load()['jobs']['two']['looks'] == n + 1
apply.change('two', review='shown'); assert apply.by_himself('two', apply.Stop('waiting', 'x', 'look')).needs == 'look' and apply.by_himself('two', apply.Stop('waiting', 'x', 'human')).needs == 'human'
print('apply run ok')
