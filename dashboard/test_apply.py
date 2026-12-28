"""Run: ~/.octavian/venv/bin/python test_apply.py. The fence, accounts and a whole application, on the stand-in site, in a hidden Chrome. test_apply_forms.py and test_apply_run.py do the rest: run the three at the same time."""
from apply_stand_in import *

# Which rows are his
table = suite.rows('company,role,status,next_action,deadline,link,location,reason_or_notes\nAcme,Firmware,check,Sam: log in,2026-12-30,https://a.com/1,TO,\nRen Co,SWE,check,Verify,,https://a.com/2,,\nGlobex,SWE,check,Sam: log in,,https://a.com/3,,\nLate,SWE,check,Sam: log in,2026-12-01,https://a.com/4,,\nDone,SWE,applied,Sam: rest,,https://a.com/5,,\n')
assert list(apply.waiting_rows(table, date(2026, 12, 22))) == ['acme-firmware', 'ren-co-swe']

# The fence
assert no({'do': 'fill', 'text': 'x', 'from': 'facts'}, c('password')) and no({'do': 'fill', 'text': 'x', 'from': 'facts'}, c(label='Verification code')) and no({'do': 'fill', 'from': 'facts'}, c(label='SIN number'))
assert no({'do': 'pick', 'text': 'Yes', 'from': 'facts'}, c('radio', 'Are you authorized to work here? > Yes')) and not no({'do': 'pick', 'text': 'Yes', 'from': Q}, c('radio', 'Are you authorized to work here? > Yes'))
# Typed answers are judged by the question, not by the answer's own words
for q in ('Do you need visa sponsorship?', 'What is your gender?', 'Expected salary', 'Are you authorized to work here?'): assert no({'do': 'fill', 'text': 'No', 'from': 'facts'}, c(label=q)), q
assert no({'do': 'pick', 'text': 'No', 'from': 'usual'}, c('select', 'Will you need visa sponsorship?')) and not no({'do': 'pick', 'text': 'Mobile', 'from': 'usual'}, c('select', 'Phone device type'))
assert not no({'do': 'fill', 'text': 'Yes', 'from': Q}, c(label='Are you authorized to work here?')) and not no({'do': 'fill', 'text': 'Toronto', 'from': 'facts'}, c(label='City'))
K = 'Do you consent that we retain your data for future opportunities?'
assert not no({'do': 'pick', 'text': 'No', 'from': 'decline'}, c('select', K)) and no({'do': 'pick', 'text': 'Yes', 'from': 'decline'}, c('select', K)) and no({'do': 'pick', 'text': 'No', 'from': 'decline'}, c('select', 'Do you need visa sponsorship?'))
assert not no({'do': 'press'}, c('option', '', 'No'), 'keep') and no({'do': 'press'}, c('option', '', 'Yes'), 'keep') and no({'do': 'press'}, c('option', '', 'No'), True)
assert no({'do': 'press', 'ref': 1}, c('button', 'Will you need visa sponsorship?', 'No')) and no({'do': 'press', 'from': 'made up'}, c('button', 'Do you need a visa?', 'No'))
assert no({'do': 'pick', 'text': 'Man', 'from': 'decline'}, c('select', 'Gender')) and not no({'do': 'pick', 'text': 'Prefer not to say', 'from': 'decline'}, c('select', 'Gender'))
assert no({'do': 'press'}, c('option', '', 'Woman'), True) and not no({'do': 'press'}, c('option', '', 'I do not wish to answer'), True)
assert not no({'do': 'press'}, c('button', '', 'Create Account')) and not no({'do': 'press'}, c('a', '', 'Forgot password?')) and no({'do': 'press'}, c('button', '', 'Reset form')) and no({'do': 'password'}, c('text', 'Name')) and not no({'do': 'password'}, c('password', 'Password')) and no({'do': 'password'}, c('password', 'SIN number')) and no({'do': 'code'}, c('text', 'Name')) and not no({'do': 'press'}, c('button', '', 'Save and Continue')) and no({'do': 'upload'}, c('file', 'Transcript')) and no({'do': 'run'}, c())
assert apply.same_site('https://acme.com/j', 'https://acme.wd3.myworkdayjobs.com/x') and not apply.same_site('https://acme.com/j', 'https://evil.com/') and not apply.same_site('https://acme.com', 'https://myworkdayjobs.com.evil.com/')

assert not no({'do': 'letter'}, c('file', 'Cover letter')) and not no({'do': 'letter'}, c('textarea', 'Cover letter')) and no({'do': 'letter'}, c('text', 'Name')) and no({'do': 'letter'}, c('file', 'Resume')) and no({'do': 'transcript'}, c('file', 'Resume')) and not no({'do': 'transcript'}, c('file', 'Unofficial transcript'))
# He reads it like a recruiter
for bad in ('I completed the C++ training module.', 'I am onboarding to the mapping team', 'Although I lack experience', 'I am still learning C', 'Fast \u2014 and good'): assert no({'do': 'fill', 'text': bad, 'from': 'facts'}, c('textarea', 'Why you?')), bad
assert not no({'do': 'fill', 'text': 'I built the server for a safety app that won first place at a hackathon.', 'from': 'facts'}, c('textarea', 'Why you?'))

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); page = b.new_page()
    assert result(page, job('/check'), None).needs == 'human', 'the AI is not even asked'
    # He makes an account: the password and the code never pass through the AI
    prompts = []; watch = lambda think: lambda p: prompts.append(p) or think(p)
    apply.recent_mail = lambda since: [('shop@evil.com', 'Your code', 'code 999999', []), ('no-reply@acme.com', 'Verify your email', 'Your verification code is 482913.', ['https://evil.com/verify'])]
    mail_box = {'do': 'fill', 'on': 'Email', 'text': apply.mail.brief.USER, 'from': 'facts'}
    s = result(page, {**job('/new'), 'began': 0}, watch(ai({'state': 'go', 'moves': [mail_box, {'do': 'password', 'on': 'Password'}, {'do': 'password', 'on': 'Repeat password'}, {'do': 'press', 'on': 'Create account'}]}, {'state': 'go', 'moves': [{'do': 'code', 'on': 'Verification code'}, {'do': 'press', 'on': 'Continue'}]}, {'state': 'stuck', 'why': 'x'}, {'state': 'stuck', 'why': 'x'})))
    key = apply.password('127.0.0.1'); from urllib.parse import parse_qs
    made = parse_qs(got[0]); assert len(key) > 14 and made['pw'] == made['pw2'] == [key] and '482913' in got[1] and page.input_value('[name=name]') == '', (got, 'the form comes after the account')
    assert key not in ''.join(prompts) and '482913' not in ''.join(prompts) and 'HAS PASSWORD: no' in prompts[0] and 'HAS PASSWORD: chosen just now' in prompts[1]
    job_ = {'link': 'https://acme.com/j', 'company': 'Acme'}; assert apply.confirmation(job_, 0, 'link', 0) == '', 'never a link to another site'
    assert result(page, job('/login'), ai({'state': 'login', 'why': 'x'}, {'state': 'login', 'why': 'x'})).needs == 'look'; got.clear()
    # He resets a password himself: only after he asked for it, only on a job site, only with a link to this site
    code_mail = apply.recent_mail
    apply.recent_mail = lambda since: [('no-reply@acme.com', 'Reset your password', 'Press the link', ['https://evil.com/reset?token=1', base + '/reset?token=1'])]
    assert apply.confirmation({'link': base, 'company': 'Acme'}, 0, 'link', 0) == '', 'a password email that he did not ask for stays closed'
    s = result(page, {**job('/login'), 'began': 0}, ai({'state': 'go', 'moves': [{'do': 'press', 'on': 'Forgot your password'}]}, {'state': 'go', 'moves': [{'do': 'open_mail', 'on': ''}]}, {'state': 'go', 'moves': [{'do': 'password', 'on': 'New password'}, {'do': 'press', 'on': 'Continue'}]}, {'state': 'go', 'moves': [{'do': 'open_job', 'on': ''}]}, {'state': 'drop', 'why': 'enough'}))
    assert s.why == 'enough' and parse_qs(got[0])['new'] == [apply.password('127.0.0.1')] and page.url.endswith('/login'), (s.why, got); got.clear()
    apply.recent_mail = code_mail
    for u, ok in (('https://rbc.wd3.myworkdayjobs.com/x', 1), ('https://career17.sapsf.com/a', 1), ('https://jobs.opg.com/a', 1), ('https://www.amazon.jobs/x', 1), ('https://login.live.com/x', 0), ('https://login.ibm.com/x', 0), ('https://accounts.google.com', 0), ('https://login.nvidia.com', 0)): assert apply.may_reset(u) == bool(ok), u
    s = result(page, job(), ai({'state': 'go', 'moves': fill + [yes]}, {'state': 'go', 'moves': [yes]}))
    assert s.needs == 'answers' and 'authorized to work in Canada' in s.ask[0]['q'] and not got, 'a legal question waits for Myst'
    yes['from'] = Q
    # Account links, late and hidden buttons, and a form in a new tab
    page.goto(base + '/odd'); page.wait_for_timeout(2500); names = [c['text'] for c in apply.read_page(page)[1]]
    assert 'Create an account' in names and 'Apply Now' in names and 'Twin' not in names and 'About us' not in names, names
    s = result(page, job('/odd'), ai({'state': 'go', 'moves': [{'do': 'press', 'on': 'Apply Now'}]}, {'state': 'go', 'moves': fill[:1]}, {'state': 'drop', 'why': 'enough'})); assert s.why == 'enough' and page.input_value('[name=name]') == 'Sam' and len(page.context.pages) == 1
    s = result(page, job('/both'), ai({'state': 'go', 'moves': fill + [yes]}, send), {Q: 'Yes'}); assert s.needs == 'human' and not got and page.input_value('[name=name]') == 'Sam', 'the form is filled in before Myst is called'
    s = result(page, job(), ai({**send, 'moves': [fill[2]] + send['moves']}, {'state': 'stuck', 'why': 'x'}, {'state': 'stuck', 'why': 'x'}), {Q: 'Yes'}); assert s.needs == 'look' and not got, 'one wrong move stops the sending'
    s = result(page, {**job(), 'review': 'yes'}, ai({'state': 'go', 'moves': fill + [yes]}, send), {Q: 'Yes'}); assert s.needs == 'look' and 'not sent' in s.why and not got, 'Myst looks first'
    apply.tell({'do': 'go', 'id': 'j'}); assert not apply.load()['jobs']['j']['review']
    s = result(page, job(), ai({'state': 'go', 'moves': fill + [yes]}, send, {'state': 'sent', 'why': 'Received'}), {Q: 'Yes'}); assert s.state == 'sent' and len(got) == 1 and apply.load()['jobs']['j']['pressed']
    assert 'Sam' in got[0] and 'the resume' in got[0] and 'First year' in got[0] and 'name="auth"\r\n\r\ny' in got[0] and 'name="hint"\r\n\r\n\r\n' in got[0], 'filled in truly, and the password box left alone'
    # Small things are his own, he thinks twice before he asks, and a code goes into six boxes
    got.clear(); prompts = []; small = {'do': 'pick', 'on': 'Phone type', 'text': 'Mobile', 'from': 'usual'}
    s = result(page, job('/small', pressed=False, approved=None), watch(ai({'state': 'stuck', 'moves': fill + [yes], 'ask': [{'q': 'Phone type'}]}, {'state': 'go', 'moves': [small, {'do': 'press', 'on': 'Read and accept'}]}, send, {'state': 'sent', 'why': 'Received'})), {Q: 'Yes'})
    assert s.state == 'sent' and 'Mobile' in got[0] and 'name="ok"\r\n\r\n1' in got[0] and 'You wanted to ask' in prompts[1], (s.why, s.ask)
    hard = {'state': 'go', 'moves': [], 'ask': [{'q': 'Your student number'}]}; s = result(page, job('/small', pressed=False, approved=None), ai(hard, hard)); assert s.needs == 'answers' and s.ask[0]['q'] == 'Your student number', 'a real fact still goes to Myst'
    s = result(page, {**job('/six'), 'began': 0}, watch(ai({'state': 'go', 'moves': [{'do': 'open_mail', 'on': ''}]}, {'state': 'go', 'moves': [{'do': 'code', 'on': 'digit 0'}]}, {'state': 'drop', 'why': 'enough'}))); assert 'holds a code' in prompts[-1] and ''.join(e.input_value() for e in page.locator('.d').all()) == '482913', s.why
    b.close()

print('apply ok')
