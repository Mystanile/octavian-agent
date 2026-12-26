"""Run: ~/.octavian/venv/bin/python test_finder.py. Questions that he settles himself, with stand-in answers. A second or two."""
import os
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
import json, os, tempfile
os.environ.update(OCTAVIAN_APPLY=tempfile.mkdtemp(), OCTAVIAN_TEST_SITE='http://127.0.0.1:9')
import apply, finder

ok = lambda q, options=(), page='page', **got: finder.allowed(q, list(options), got, 'He speaks English and Arabic both fluent. Built a server.', page)
YN = ['Yes', 'No']
assert ok('Are you bilingual in English and French?', YN, answer='no', how='known', quote='English and Arabic both fluent') == 'No'
assert not ok('Are you bilingual?', YN, answer='No', how='known', quote='speaks no French at all'), 'a quote that is nowhere counts for nothing'
assert not ok('Which city?', ['Toronto', 'Ottawa'], answer='Paris', how='nearest') and ok('Which city?', ['Toronto', 'Ottawa'], answer='toronto', how='nearest') == 'Toronto'
assert ok('Have you ever interviewed with us?', YN, answer='No', how='nothing found') == 'No' and not ok('Have you ever interviewed with us?', YN, answer='Yes', how='nothing found') and not ok('Have you ever worked here?', YN, answer='No', how='nearest')
assert ok('Desired salary', answer='$28 an hour', how='nearest') and not ok('Desired salary', answer='Open', how='nearest')
assert not ok('Do you meet the basic requirements?', YN, page='', answer='Yes', how='known', quote='Built a server') and ok('Do you meet the basic requirements?', YN, answer='Yes', how='known', quote='Built a server')
for q in ('Are you a citizen of Cuba?', 'Have you ever been convicted of a crime?', 'Do you agree to a background check?', 'Are you related to a government official?', 'Do you have a second job?', 'Do you need visa sponsorship?', 'Do you have a disability?', 'I certify that this is true'):
    for how in ('known', 'nearest', 'nothing found'): assert not ok(q, YN, answer='No', how=how, quote='English and Arabic both fluent'), q

# From the open question to the answer on the form, and back again
apply.facts = lambda: 'RESUME Built a server for friends'
W = lambda c, *q: {'company': c, 'role': 'r', 'place': 'Toronto ON', 'link': 'x', 'state': 'waiting', 'needs': 'answers', 'ask': [{'q': x, 'options': YN} for x in q]}
A, B = 'Have you ever interviewed with us?', 'Are you a citizen of Cuba?'
apply.save({'on': False, 'looked': True, 'answers': {}, 'jobs': {'a': W('Acme', A), 'b': W('Bolt', A, B), 'c': {**W('Acme', A), 'state': 'sent'}}})
heard = []; think = lambda p: heard.append(p) or 'Sure: ' + json.dumps([{'n': 0, 'answer': 'No', 'how': 'nothing found', 'why': 'No mail from them'}, {'n': 7}])
around = lambda j: ([{'at': '2026-12-01T10', 'from': 'x@y.z', 'subject': 'Hi'}], ['Acme | r'])
assert apply.find_out(think, around, lambda j: 'the page') and apply.find_out(think, around, lambda j: 1 / 0) and not apply.find_out(think, around)
d = apply.load(); assert d['jobs']['a']['state'] == 'ready' and d['jobs']['b']['state'] == 'waiting' and d['answers'] == {f'{A} (asked by Acme)': 'No', f'{A} (asked by Bolt)': 'No'}, d
assert 'the page' in heard[0] and '2026-12-01' in heard[0] and B not in heard[1] and [q['q'] for q in apply.open_questions(d)] == [next(n for n, r, _ in apply.TOPICS if r.search(B))]
one = d['decided'][0]; assert one['what'] == 'Acme: No' and 'No mail from them' in one['why']
assert apply.undo(one['id']) == {'ok': True, 'sent': True} and apply.undo(one['id']) == {'gone': True}
d = apply.load(); assert d['jobs']['a']['needs'] == 'answers' and d['jobs']['c']['state'] == 'sent' and f'{A} (asked by Acme)' not in d['answers'] and not apply.find_out(think, around), 'what Myst took back, he does not decide again'
print('finder ok')
