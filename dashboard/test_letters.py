"""Run: ~/.octavian/venv/bin/python test_letters.py. How he learns to write cover letters. Stand-in answers, no browser, a second or two."""
import json, os, tempfile
from pathlib import Path
os.environ['OCTAVIAN_ME'] = str(Path(__file__).resolve().parent.parent / 'me.example.json')      # nobody's own settings
base = 'http://127.0.0.1:9'; os.environ.update(OCTAVIAN_APPLY=tempfile.mkdtemp(), OCTAVIAN_TEST_SITE=base)
import apply
apply.facts = lambda: 'FACTS'
good = """Dear Hiring Team,

I study engineering and I would like to apply for this role. You keep presses running that were made before the war, and most repair shops turn those away. The people in this role find out why a machine stopped.

Machines that stop at the worst moment are something I know. I built a real server that friends used all summer. It kept a list of games for our group. Every evening somebody lost their place, because two phones saved at the same moment. I made each phone send only its own change, and wrote tests that act like many phones at once. Since then nobody has lost anything.

I also made a small robot arm for our school team that lifts boxes onto a shelf. My part was the gripper, which I drew, printed and fixed until it stopped dropping things.

Your team keeps old machines running, and finding out why something breaks is what I enjoy most. My code is at github.com/your-name. I am free all summer. I would be happy to talk whenever works for you.

Thank you for your time,
Sam"""

assert not apply.repeats('We won first place there.') and 'twice' in apply.repeats('I won first place last year. ' * 2) and 'copied' in apply.repeats('Help us keep all the old machines running today', 'You help us keep all the old machines running') and not apply.repeats(good, 'Nothing alike') and not apply.repeats('I apply for the Big Long Role Name In Sales Now job', 'the Big Long Role Name In Sales Now job is', ('Big Long Role Name In Sales Now',))
# What Myst said a million times: no projects in the first paragraph. A model cannot talk its way around these
old_ = good.replace('You keep presses running that were made before the war, and most repair shops turn those away.', 'I built Robot Diary, a safety app.')
for text_, why_ in ((old_, 'his own work ("I built")'), (good.replace('The people in this role find', 'With FIRST Robotics people find'), 'his own work'), (good.replace(' The people in this role find out why a machine stopped.', ''), 'more than one sentence'), (good.replace('a real server', 'Untitled App'), 'no such name'), (good.replace('nobody has lost', '203 automated tests found nobody has lost'), 'nobody cares'), (good.replace('My code is at github.com/your-name. ', ''), 'link')): assert why_ in apply.not_his_shape(text_), (why_, apply.not_his_shape(text_))
assert not apply.not_his_shape(good, 'Engineering Ltd') and 'does not name' in apply.not_his_shape(good, 'Zorbo Inc') and not apply.not_his_shape(good.replace('this role. You', 'the Robotics & Automation role. You'))
# His last note: no formula, and no opinion on what the company decided. And no letter that is an older one with other names in it
for said_ in ('I would most like to work on presses.', 'I think that was the right choice.', 'I also think you were right to do that.', 'I like that you kept them.', 'I was impressed by it.', 'What draws me most is the oil.'): assert 'formula' in apply.not_his_shape(good.replace('You keep presses', said_ + ' You keep presses')), said_
for said_ in ('I would like to find the right part.', 'It is hard to decide what is right.'): assert not apply.not_his_shape(good.replace('You keep presses', said_ + ' You keep presses')), said_
other_ = good.replace('You keep presses running that were made before the war, and most repair shops turn those away. The people in this role find out why a machine stopped.', 'A crane waits for nobody. Its log has to be right.')
assert 'older letter' in apply.same_again(good, [good]) and not apply.same_again(good, []) and 'machines that stop at' in apply.same_again(other_, [good]) and not apply.same_again(other_.replace('Machines that stop', 'Things that stop').replace('I also made', 'We made').replace('Your team keeps', 'You keep'), [good])
# What any student says is no template (this stopped every letter on Dec 27)
usual_ = [good.replace('You keep presses', f'{x_} You keep presses') for x_ in ('I would like to learn how it is done.', 'I want to do this work in the summer.')]
assert not apply.same_again(other_.replace('A crane waits', 'I would like to learn how. I want to do this work. A crane waits').replace('Machines that stop', 'Things that stop').replace('I also made', 'We made').replace('Your team keeps', 'You keep'), usual_)
for prompt_ in (apply.LETTER, apply.RECRUITER): assert not apply.STANCE.search(prompt_), 'the brief must not contain what he is tired of'
for firm_, said_ in (('Royal Bank of Canada', 'RBC'), ('The Home Depot', 'Home Depot'), ('J.D. Irving, Limited', 'Irving')): assert not apply.not_his_shape(good.replace('this role.', f'this role at {said_}.'), firm_), firm_
# Every note is held against the letter, but only with a real quote from it
says_ = lambda quote_: lambda p_: json.dumps([{'note': 'Too stiff', 'quote': quote_, 'fix': 'Loosen it'}])
assert 'Too stiff' in apply.ignored(good, ['Too stiff'], says_('I study engineering')) and not apply.ignored(good, ['Too stiff'], says_('not in there')) and not apply.ignored(good, [], None) and not apply.ignored(good, ['x'], lambda p_: 'no idea')
assert 'made up' in apply.ignored(good, [], lambda p_: json.dumps([{'note': 'made up', 'quote': 'I am free all summer'}]), 'FACTS') and not apply.repeats('It is late and I would like to go. It is far, and I would like to stay.')
# Claude writes them. When it does not answer, that shows, and the next answer clears it
import mail
class Out_: returncode, stdout, stderr = 1, 'Usage limit reached', ''
real_, mail.subprocess.run = mail.subprocess.run, lambda *a_, **k_: Out_
try: mail.write('x'); raise SystemExit('it should have failed')
except RuntimeError: assert 'Usage limit' in mail.PEN['bad']
Out_.returncode, Out_.stdout = 0, 'Dear Hiring Team'; assert mail.write('x') == 'Dear Hiring Team' and not mail.PEN['bad']; mail.subprocess.run = real_
# Training: a score, a note that becomes a rule, a better version, and a pass after five first drafts in a row
L_ = lambda **k_: {'company': 'Engineering', 'role': 'r', 'place': 'Toronto ON', 'link': base, 'state': 'waiting', 'needs': 'letter', **k_}
apply.save({'on': False, 'looked': True, 'answers': {}, 'grades': [], 'taste': [], 'jobs': {'a': L_(letter='old'), 'b': L_(fit=1), 'c': L_(state='ready', needs='', fit=9), 'd': L_(state='ready', needs='', fit=2), 'h': L_(needs='human')}})
heard = []; pen = lambda p_: heard.append(p_) or good
# A second version is held against the first one too
two = apply.load(); two['grades'] = [{'id': 'a', 'letter': good, 'round': 1, 'score': 60, 'note': ''}]; apply.save(two)
try: apply.write_letter({'id': 'a', 'company': 'Engineering', 'role': 'r'}, 'The public page', 'FACTS', lambda p_: good); raise SystemExit('the same letter again was taken')
except apply.Stop as e_: assert 'older letter' in e_.why
two['grades'] = []; apply.save(two)
same_, apply.same_again = apply.same_again, lambda *a_: ''      # the stand-in writes one letter for all
for _ in range(3): assert apply.practise(pen, lambda j_: 'The public page')
assert not apply.practise(pen, lambda j_: 'x') and [l_['id'] for l_ in apply.show()['letters']['show']] == ['a', 'b', 'c'] and apply.load()['jobs']['a']['letter'] == good, 'three at a time, waiting ones first, and new ones with the new rules'
assert 'error' in apply.tell({'do': 'grade', 'id': 'a', 'score': 101}) and 'error' in apply.tell({'do': 'grade', 'id': 'a', 'score': '90'})
assert apply.tell({'do': 'grade', 'id': 'a', 'score': 60, 'note': 'Too stiff'}) == {'ok': True} and apply.tell({'do': 'grade', 'id': 'a', 'score': 99}) == {'gone': True}
heard.clear(); assert apply.practise(pen, None) and 'gave it 60 of 100 and said: Too stiff' in heard[0] and '- Too stiff' in heard[1]
a_ = apply.load()['jobs']['a']; assert a_['round'] == 2 and a_['to_grade'] and not a_['letter_ok'] and apply.show()['letters']['show'][0]['before'] == {'score': 60, 'note': 'Too stiff'}
apply.tell({'do': 'grade', 'id': 'a', 'score': 95}); assert apply.load()['jobs']['a']['state'] == 'ready' and apply.in_a_row(apply.load()) == 0, 'a second version proves nothing'
two = apply.load(); two['grades'] += [{**two['grades'][0], 'round': 1, 'score': 90}] * 3; apply.save(two)
apply.tell({'do': 'grade', 'id': 'b', 'score': 89}); assert apply.in_a_row(apply.load()) == 0 and not apply.load().get('trained')
two = apply.load(); two['grades'] += [{**two['grades'][0], 'round': 1, 'score': 90}] * 4; apply.save(two)
apply.tell({'do': 'grade', 'id': 'c', 'score': 90, 'note': ''}); end_ = apply.load(); assert end_['trained'] and not end_['jobs']['b']['letter'] and end_['jobs']['c']['letter'] and end_['jobs']['b']['state'] == 'ready' and end_['jobs']['h']['state'] == 'waiting' and not apply.practise(pen, None)

# A letter that stays bad is not shown and gets three chances in all, after the other jobs. A page that cannot be read is not asked for again
apply.save({'on': False, 'looked': True, 'answers': {}, 'jobs': {'a': L_(), 'b': L_(state='ready', needs='')}})
assert apply.practise(lambda p_: 'I am a beginner. ' * 30, lambda j_: 'x' if j_['id'] == 'a' else '') and apply.load()['jobs']['a']['misses'] == 1 and apply.practise(None, lambda j_: '') and apply.load()['jobs']['b']['no_posting']
told_ = []
for _ in range(2): assert apply.show()['letters']['left'] and apply.practise(lambda p_: told_.append(p_) or ('I am a beginner. ' * 30 if len(told_) % 2 else 'I am a novice, no experience. ' * 20), None)
assert not apply.show()['letters']['left'] and not apply.practise(None, None) and told_[4].count('\n- ') > told_[2].count('\n- '), 'he hears every reason so far, and stops after three times'
# So does a second version that fails
apply.save({'on': False, 'looked': True, 'answers': {}, 'grades': [{'id': 'a', 'letter': good, 'round': 1, 'score': 60, 'note': ''}], 'taste': [], 'jobs': {'a': L_(letter='old', posting='x', graded=True, redo=True)}})
for more_ in (True, True, False): assert apply.practise(lambda p_: 'I am a beginner. ' * 30, None) and bool(apply.load()['jobs']['a']['redo']) == more_
assert not apply.practise(None, None)
print('letters ok')
