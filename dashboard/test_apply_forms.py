"""Run: ~/.octavian/venv/bin/python test_apply_forms.py. Difficult forms, letters and papers, in a hidden Chrome."""
from apply_stand_in import *

apply.facts = lambda: 'facts'
watch = lambda think: lambda p: prompts.append(p) or think(p)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); page = b.new_page()
    # Lists that the site draws itself, one with a second level
    page.set_content('''<button id=b onclick="u.hidden=false">Select One</button><ul id=u hidden><li role=option onclick="b.textContent='Mobile';u.hidden=true">Mobile</li><li role=option>Mobile fax</li></ul>
    <input id=i data-uxi-widget-type=selectinput onclick="w.hidden=false"><ul id=w hidden><li role=option onclick="w.innerHTML='<li role=option onclick=chosen.value=1>Company site</li>'">Website</li></ul><input id=chosen>''')
    box = lambda id, kind: {'frame': page.main_frame, 'in_page': id, 'kind': kind, 'value': '', 'label': '', 'text': ''}
    page.evaluate("for (const e of [b, i]) e.dataset.oct = e.id")
    apply.act(page, {'do': 'pick', 'text': 'Mobile'}, box('b', 'button')); assert page.inner_text('#b') == 'Mobile'
    try: apply.act(page, {'do': 'fill', 'text': 'Company website'}, box('i', 'text')); assert False
    except LookupError: assert page.input_value('#i') == '', 'no words left that are no choice'
    try: apply.act(page, {'do': 'fill', 'text': 'Website'}, box('i', 'text')); assert False
    except LookupError as e: assert str(e) == 'second:Company site', e
    apply.act(page, {'do': 'fill', 'text': 'Company site'}, box('i', 'text')); assert page.input_value('#chosen') == '1'
    # A list that is open already is not closed again, the options are named, and a button can open the file window
    page.set_content('''<button id=b onclick="u.hidden=!u.hidden">Select One</button><ul id=u hidden><li role=option onclick="b.textContent='Yes'">Yes</li><li role=option>No</li></ul><button id=r onclick="f.click()">Upload a Resume</button><input type=file id=f style="display:none">''')
    page.evaluate("for (const e of [b, r]) e.dataset.oct = e.id"); page.click('#b')
    apply.act(page, {'do': 'pick', 'text': 'Yes'}, box('b', 'button')); assert page.inner_text('#b') == 'Yes'
    try: apply.act(page, {'do': 'pick', 'text': 'Maybe'}, box('b', 'button')); assert False
    except LookupError as e: assert str(e) in ('Yes | No', ''), e
    apply.act(page, {'do': 'upload'}, box('r', 'button')); assert page.evaluate('f.files[0].name') == 'resume.pdf'
    assert not no({'do': 'upload'}, c('button', 'Upload a Resume')) and no({'do': 'upload'}, c('button', 'Attach a Cover Letter')) and no({'do': 'upload'}, c('button', '', 'Next')) and not no({'do': 'pick', 'text': 'Yes', 'from': 'TRANSCRIPT'}, c('option', '', 'Yes')) and no({'do': 'pick', 'text': 'Yes', 'from': 'TRANSCRIPT'}, c('select', 'Do you need a visa?'))
    # A page that draws itself anew after each answer
    page.set_content('''<div id=d></div><script>const v={};function draw(){d.innerHTML='<p>Two questions for you</p>'+['One','Two'].map(q=>`<label>${q} <input value="${v[q]||''}" onchange="v['${q}']=this.value;setTimeout(draw)"></label>`).join('')}draw()</script>''')
    boxes = apply.read_page(page)[1]
    for b_, w in zip(boxes, ('first', 'second')): apply.find_again(page, boxes, b_); apply.act(page, {'do': 'fill', 'text': w}, b_); page.keyboard.press('Tab'); page.wait_for_timeout(100)
    assert page.evaluate('JSON.stringify(v)') == '{"One":"first","Two":"second"}'
    # A long question keeps its Yes and No apart, and a box that refuses is not called done
    page.set_content('<p>One question about your work before, please read it well</p><fieldset><legend>' + 'long words ' * 60 + '</legend><label><input type=radio name=a>Yes</label><label><input type=radio name=a>No</label></fieldset><input type=checkbox id=z onclick="return false">')
    assert [b_['label'][-5:] for b_ in apply.read_page(page)[1][:2]] == ['> Yes', ' > No']
    try: apply.tick(page, page.locator('#z'), True); assert False
    except ValueError: pass
    # Numbers of an earlier look are gone: a hidden box never keeps the number of a visible one
    page.set_content('<p>A page with some boxes that come and go while he works on it</p><button id=one>One</button><button id=two>Two</button>'); apply.read_page(page)
    page.evaluate('one.hidden = true'); two = apply.read_page(page)[1][0]; assert two['text'] == 'Two' and page.locator(f"[data-oct=\"{two['in_page']}\"]").count() == 1
    page.set_content('<p>Two upload boxes that look the same to everybody who only reads the label</p><div><b>Resume *</b><label>Drop or select (.pdf)<input type=file></label></div><div><b>Cover letter</b><label>Drop or select (.pdf)<input type=file></label></div>')
    r_, l_ = [b_ for b_ in apply.read_page(page)[1] if b_['kind'] == 'file']; assert not no({'do': 'upload'}, r_) and no({'do': 'upload'}, l_) and not no({'do': 'letter'}, l_) and no({'do': 'letter'}, r_)
    for u, who, ok in (('https://atoz.amazon/x', 'Amazon', 1), ('https://careers.cn.ca/x', 'CN Railway', 1), ('https://cn.ca.evil.com/x', 'CN Railway', 0), ('http://cn.ca/x', 'CN Railway', 0), ('https://amazon-jobs.com/x', 'Amazon', 0), ('https://amazon.xyz/x', 'Amazon', 0), ('https://evil.com/amazon', 'Amazon', 0)): assert bool(apply.same_site('https://other.org/1', u, who)) == bool(ok), u
    sms = c('radio', 'May we send you text messages? > No - I do not consent to receiving text messages'); assert not no({'do': 'pick', 'text': 'yes', 'from': 'decline'}, sms) and no({'do': 'pick', 'text': 'yes', 'from': 'decline'}, c('radio', 'May we send you text messages? > Yes, I consent'))
    # A date in parts, drawn over the real boxes
    page.set_content('<p>Education, please tell us when you started and when you will be done</p><fieldset><legend>From*</legend><div style="width:90px;height:20px"><input role=spinbutton aria-label=Month style="width:0;height:0;border:0;padding:0"><input role=spinbutton aria-label=Year style="width:0;height:0;border:0;padding:0"></div></fieldset>')
    parts = [b_ for b_ in apply.read_page(page)[1] if b_['kind'] == 'spinbutton']; assert [b_['label'] for b_ in parts] == ['From* > Month', 'From* > Year'], parts
    for b_, w in zip(parts, ('09', '2026')): apply.act(page, {'do': 'fill', 'text': w}, b_)
    assert page.evaluate("[...document.querySelectorAll('input')].map(e => e.value).join('/')") == '09/2026'
    assert apply.SEND.search('Submit') and apply.SEND.search('Submit application') and not apply.SEND.search('Submit Resume: Software Intern')
    # His own accounts, one sign-in for all jobs there, and a transcript in a general upload box
    assert all(apply.OWN.search(h) for h in ('login.microsoftonline.com', 'idmsa.apple.com', 'login.ibm.com')) and not any(apply.OWN.search(h) for h in ('nvidia.wd5.myworkdayjobs.com', 'jobs.apple.com', 'notlogin.ibm.com.evil.com', 'apply.careers.microsoft.com'))
    row = lambda **k: {'company': 'Apple', 'state': 'ready', 'at': '2026-01-01', 'fit': 5, **k}
    assert apply.next_job({'jobs': {'a': row(state='waiting', needs='login', why='Sign in once with your own account at apple.com.'), 'b': row(), 'c': row(company='Other', fit=1)}})[0] == 'c'
    assert apply.next_job({'jobs': {'a': row(state='sent'), 'b': row(), 'c': row(company='Other', fit=1)}})[0] == 'b'
    box = {'kind': 'file', 'label': 'Upload a file (5MB max)', 'text': ''}
    assert apply.problem_with({'do': 'transcript'}, box, {}) and not apply.problem_with({'do': 'transcript'}, {**box, 'asks_transcript': True}, {}) and apply.problem_with({'do': 'transcript'}, {**box, 'label': 'Upload photo', 'asks_transcript': True}, {})
    # The truth about work permission is checked by code, for every country
    for place, land in (('Toronto, ON', 'Canada'), ('Calgary AB', 'Canada'), ('Santa Clara, CA, US', 'US'), ('Austin TX', 'US'), ('West Bend / Madison, WI, US', 'US'), ('Munich, Germany', 'Germany'), ('Dundee, UK', 'UK'), ('Singapore', 'Singapore'), ('Remote', ''), ('', '')): assert apply.country(place) == land, (place, apply.country(place))
    may, help_ = 'Are you legally authorized to work in the country where this position is located?', 'Will you require employer support to obtain work authorization?'
    for asked, said, place, ok in ((may, 'Yes', 'Austin TX', 0), (may, 'No', 'Austin TX', 1), (may, 'Yes', 'Toronto ON', 1), (help_, 'No', 'Austin TX', 0), (help_, 'Yes', 'Austin TX', 1), (help_, 'No', 'Toronto ON', 1), (may, 'Yes', 'Munich, Germany', 0), ('Are you authorized to work in the United States?', 'Yes', 'Toronto ON', 0), ('Can you be allowed to work in the US without sponsorship?', 'No', 'Austin TX', 1), ('Do you speak French?', 'Yes', 'Austin TX', 1)):
        assert bool(ok) == (not apply.untrue_about_work(asked, said, place)), (asked, said, place)
    assert 'not true' in apply.problem_with({'do': 'pick', 'text': 'Yes', 'from': 'x'}, {'kind': 'button', 'label': may, 'text': '', 'place': 'Austin TX'}, {'x': 'Yes'})
    assert apply.next_job({'jobs': {'a': row(company='A', place='Berlin, Germany', due='2099-01-01'), 'b': row(company='B', place='Toronto ON')}})[0] == 'b' and apply.next_job({'jobs': {'a': row(place='Berlin, Germany')}}) is None and apply.next_job({'answers': {apply.ABROAD: 'Yes'}, 'jobs': {'a': row(place='Berlin, Germany')}})
    assert not apply.problem_with({'do': 'press'}, {'kind': 'button', 'label': '', 'text': 'Send Reset Link'}, {}) and apply.problem_with({'do': 'press'}, {'kind': 'button', 'label': '', 'text': 'Reset form'}, {})
    assert not apply.problem_with({'do': 'letter'}, {**box, 'asks_letter': True}, {}) and apply.problem_with({'do': 'letter'}, box, {})
    assert apply.may_reset('https://csjobs.ca/login') and not apply.may_reset('https://login.microsoftonline.com/x') and not apply.may_reset('https://notjobsite.com/')
    for sent_, err_, state_ in ((False, 'Page.goto: net::ERR_NAME_NOT_RESOLVED', 'ready'), (True, 'Page.goto: net::ERR_NAME_NOT_RESOLVED', 'failed'), (False, 'ValueError', 'ready')):
        j_ = {'state': 'working', 'pressed': sent_}; apply.broke(j_, Exception(err_)); assert j_['state'] == state_ and bool(j_.get('later')) == (state_ == 'ready' and 'net' in err_), j_
    assert apply.next_job({'jobs': {'a': row(later=9e12)}}) is None
    # Every question once, and an answer for one company stays with that company
    w_ = lambda c_, *q_: {'company': c_, 'role': 'r', 'place': 'Toronto ON', 'state': 'waiting', 'needs': 'answers', 'ask': [{'q': y_, 'options': []} for y_ in q_]}
    keep_ = apply.load(); pay_ = apply.TOPICS[0][0]
    apply.save({'on': False, 'looked': False, 'answers': {}, 'jobs': {'a': w_('A', 'Desired Salary*'), 'b': w_('B', 'What is your annual base pay?', 'Do you meet the requirements?'), 'c': w_('C', 'Do you meet the requirements?'), 'd': {**w_('D'), 'state': 'ready', 'place': 'Singapore'}}})
    asks_ = apply.show()['questions']; assert [(q_['key'], q_['for']) for q_ in asks_] == [(pay_, ['A', 'B']), ('Do you meet the requirements? (asked by B)', ['B']), ('Do you meet the requirements? (asked by C)', ['C']), (apply.ABROAD, ['D'])], asks_
    assert apply.tell({'do': 'answer', 'answers': {pay_: '$28 an hour', 'Do you meet the requirements? (asked by C)': 'Yes', apply.ABROAD: 'No'}}) == {'ok': True}
    assert {i_: j_['state'] for i_, j_ in apply.load()['jobs'].items()} == {'a': 'ready', 'b': 'waiting', 'c': 'ready', 'd': 'dropped'} and [q_['for'] for q_ in apply.show()['questions']] == [['B']]
    apply.save(keep_)
    # Submit on a reset page is no application; one box more and it is
    mail_only = [c('text', 'Email Address:*'), c('button', '', 'Submit')]; assert apply.only_account(mail_only) and apply.only_account([c('password', 'New password'), c('checkbox', 'Remember me')])
    assert apply.only_account([c('text', 'Email Address*'), c('password', 'Password*'), c('text', 'Enter website. This input is for robots only, do not enter if you are human.'), c('button', '', 'Submit')]) and not apply.only_account([c('password', 'Password'), c('file', 'Resume')])
    assert not apply.only_account([]) and not apply.only_account([c('button', '', 'Submit')]) and not any(apply.only_account(mail_only + [e]) for e in (c('text', 'Full name'), c('file', 'Resume'), c('checkbox', 'I certify this is true'), c('radio', 'Email me')))
    # The same click twice on a page that stays the same: he is told, and tries something else
    prompts = []; dead = {'state': 'go', 'moves': [{'do': 'press', 'on': 'Search Jobs'}]}
    s = result(page, job('/odd'), watch(ai(dead, dead, dead, {'state': 'drop', 'why': 'enough'}))); assert 'nothing on the page changed' in prompts[3]
    # A cover letter: refused until a recruiter would read on, then Myst reads it, then it goes along
    good, said = """Dear Hiring Team,

I study engineering and I would like to apply for this role at Acme. You keep presses running that were made before the war, and most repair shops turn those away. The people in this role find out why a machine stopped.

Machines that stop at the worst moment are something I know. I built a real server that friends used all summer. It kept a list of games for our group. Every evening somebody lost their place, because two phones saved at the same moment. I made each phone send only its own change, and wrote tests that act like many phones at once. Since then nobody has lost anything.

I also made a small robot arm for our school team that lifts boxes onto a shelf. My part was the gripper, which I drew, printed and fixed until it stopped dropping things.

Your team keeps old machines running, and finding out why something breaks is what I enjoy most. My code is at github.com/your-name. I am free all summer. I would be happy to talk whenever works for you.

Thank you for your time,
Sam""", []
    Site.do_GET, plain_get = lambda self: self.page(FORM.replace('<label>Year', '<label>Cover letter <input type=file name=letter></label><label>Transcript <input type=file name=marks></label><label>Year')), Site.do_GET; got.clear()
    def writer(steps):
        step, texts = ai(*steps), ['I finished a training module. ' * 30, good]
        return lambda p: (said.append(p), texts[0])[1] if p.startswith(apply.LETTER) else (said.append(p), texts.pop(0))[1] if p.startswith(apply.RECRUITER) else step(p)
    ask = {'state': 'go', 'moves': [{'do': 'letter', 'on': 'Cover letter'}]}
    s = result(page, job('/', letter='', letter_ok=False), writer([ask])); assert s.needs == 'letter' and len(said) == 3 and 'refused' not in said[1] and 'The draft was refused' in said[2] and apply.load()['jobs']['j']['letter'] == good
    apply.change('j', letter=good.replace('real', 'fast'), letter_ok=True, to_grade=False)
    s = result(page, job('/'), writer([{'state': 'go', 'moves': ask['moves'] + [{'do': 'transcript', 'on': 'Transcript'}]}])); assert s.needs == 'transcript'
    assert 'error' in apply.paper('transcript', b'hello') and apply.paper('transcript', b'%PDF-1.4 my marks') == {'ok': True}
    s = result(page, job('/', pressed=False), writer([{'state': 'go', 'moves': ask['moves'] + [{'do': 'transcript', 'on': 'Transcript'}] + fill + [yes]}, send, {'state': 'sent', 'why': 'Received'}]), {Q: 'Yes'}); assert s.state == 'sent' and 'my marks' in got[-1] and 'name="letter"; filename="j.pdf"' in got[-1], s.why
    import pypdf; assert 'I built a fast server' in ' '.join(pypdf.PdfReader(apply.HOME / 'letters/j.pdf').pages[0].extract_text().split())
    Site.do_GET = plain_get; got.clear()
    b.close()

print('apply forms ok')
