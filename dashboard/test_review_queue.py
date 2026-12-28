"""Run with ~/.octavian/venv/bin/python test_review_queue.py. Stand-in application store."""
from apply_stand_in import *

apply.resume_problem = lambda: ''
apply.save(dict(on=False, answers={q:'Yes' for q, _ in apply.BASICS}, jobs={}))
job(); apply.change('j', state='waiting', needs='paused')
assert apply.tell({'do':'start'}) == {'ok':True}
d = apply.load()
picked = apply.next_job(d)
print('after Start', d['jobs']['j']['state'], d['jobs']['j']['needs'], picked, 'expected ready and selectable')
apply.change('j', state='working', needs='', pressed=True, again=False)
end = apply.by_himself('j', apply.Stop('waiting', 'No confirmation', 'look'))
apply.change('j', state=end.state, needs=end.needs, later=0)
print('after submit', end.state, apply.next_job(apply.load()), 'expected visible failure or review')
assert picked and end.state != 'ready'
