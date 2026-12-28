"""Run: ~/.octavian/venv/bin/python test_apply_show.py. Show me: the page comes up at the check, Myst does it, and nothing is sent while he is paused."""
from apply_stand_in import *
import time
yes['from'] = Q; got.clear()
row = lambda path: {'company': path, 'role': 'Firmware', 'link': base + path, 'due': '', 'fit': 5, 'state': 'waiting', 'needs': 'human', 'letter_ok': True, 'at': '1'}
CHECK = FORM.replace('<button>Submit', '<textarea name=g-recaptcha-response hidden></textarea><iframe src="/recaptcha/api2" width=304 height=78></iframe><button>Submit') + '<script>setTimeout(() => { window.dim = !!document.getElementById("octavian-spot"); document.querySelector("[name=g-recaptcha-response]").value = "Myst did it" }, 9000)</script>'
Site.do_GET = lambda self: self.page('<title>c</title>' if 'recaptcha' in self.path else CHECK if self.path == '/check' else FORM)
apply.save({'on': False, 'looked': True, 'answers': {Q: 'Yes'}, 'jobs': {'check': row('/check'), 'plain': row('/plain')}})
apply.facts, apply.suite.TRACKER.work, apply.sort_new = lambda: 'facts', lambda: None, lambda about: {}
apply.mail.think = lambda prompt: ai({'state': 'send', 'moves': fill[:2] + fill[3:] + [yes] + send['moves']})(prompt)
threading.Thread(target=apply.run, args=(tmp / 'log.md',), daemon=True).start()
def until(ok):
    end = time.time() + 40
    while time.time() < end and not ok(apply.load()['jobs']): time.sleep(.2)
    assert ok(apply.load()['jobs']), apply.load()['jobs']
seen = []; spot = apply.spotlight; apply.spotlight = lambda page: (spot(page), seen.append(page.evaluate("() => [!!document.getElementById('octavian-spot'), document.querySelector('iframe').getBoundingClientRect().top < innerHeight]")))
assert 'paused' in apply.tell({'do': 'show', 'id': 'check'})['say']
until(lambda j: j['check']['state'] == 'waiting' and 'Only the' in j['check'].get('why', '') and j['check']['show'] is False)
assert apply._seen['id'] == 'check' and seen == [[True, True]], 'the filled form is in front, the check is in view and the rest is dimmed'
until(lambda j: j['check']['state'] == 'ready'); assert not got and not apply._seen['id'], 'he saw that Myst did the check, and sent nothing'
apply.tell({'do': 'show', 'id': 'plain'}); until(lambda j: j['plain']['needs'] == 'paused'); assert not got, 'without a check he stops before the button'
print('apply show ok')
