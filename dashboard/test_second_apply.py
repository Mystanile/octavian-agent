"""Hidden browser, stand-in forms only. Run from dashboard."""
from apply_stand_in import *
from types import SimpleNamespace

wrong = []
def check(case, actual, expected):
    print(case, actual, 'expected', expected)
    if actual != expected: wrong.append(case)

submit = dict(send, moves=fill[:1] + send['moves'])
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    def reset(path='/'):
        got.clear()
        apply.save(dict(on=True, jobs={}, answers={}))
        page.goto(base + path)
        return job(path)
    def step(j, think):
        try: apply.one_step(page, j, {}, 'facts', '', think)
        except apply.Stop as s: return s

    j = reset()
    def pause(prompt):
        apply.tell({'do':'pause'})
        return ai(submit)(prompt)
    step(j, pause)
    check('name after Pause', repr(page.input_value('[name=name]')), "''")

    j = reset()
    original = apply.find_again
    def pause_before_click(*args):
        original(*args)
        if args[2]['kind'] == 'button':
            assert apply.tell({'do':'pause'}) == {'ok':True}
    apply.find_again = pause_before_click
    try: step(j, ai(submit))
    finally: apply.find_again = original
    check('Pause during final lookup, posts', len(got), 0)

    j = reset()
    def late(prompt):
        page.evaluate("document.body.insertAdjacentHTML('beforeend','<p>Verify you are human</p>')")
        assert apply.read_page(page)[3] == 'human' and not apply.passed(page)
        return ai(submit)(prompt)
    step(j, late)
    check('check appeared during thinking, posts', len(got), 0)

    j = reset('/both')
    end = step(j, ai(submit))
    assert end.needs == 'human'
    apply.change('j', state=end.state, needs=end.needs)
    apply._seen['id'] = 'j'
    page.evaluate("document.body.insertAdjacentHTML('beforeend','<input hidden name=g-recaptcha-response value=solved>')")
    apply.watch_over({'j':page})
    page.evaluate("document.querySelector('[name=g-recaptcha-response]').value=''")
    assert not apply.passed(page)
    step(dict(apply.next_job(apply.load())[1], id='j'), ai(send))
    check('expired check, posts', len(got), 0)

    j = reset()
    page.evaluate("""() => {document.querySelector('form').onsubmit=e=>{e.preventDefault();fetch('/done',{method:'POST',body:'Sam'})}}""")
    step(j, ai(submit))
    assert len(got) == 1 and apply.load()['jobs']['j']['pressed']
    step(j, ai(send))
    check('same application, posts', len(got), 1)

    j = reset()
    apply.tell({'do':'pause'})
    page.evaluate("document.querySelector('button').textContent='Send your application'")
    step(dict(j,preview=True), ai(dict(send,moves=fill[:1]+[dict(send['moves'][0],on='Send your application')])))
    check('paused preview, posts',len(got),0)

    for text, want in [('Google will share your name, email address, and profile picture with Acme. Signed in as sam@gmail.com', True),
                       ('Google will share your name, email address, and profile picture with Acme. Acme will also receive your phone number.', False)]:
        page.goto(base)
        page.set_content(f'<p>{text}</p><button onclick="window.agreed=true">Continue</button>')
        google = SimpleNamespace(url='https://accounts.google.com/', is_closed=lambda: page.evaluate('!!window.agreed'),
            inner_text=page.inner_text, locator=page.locator, get_by_role=page.get_by_role, wait_for_timeout=lambda _: None)
        try: apply.with_google(google)
        except apply.Stop: pass
        check('Google '+text.split('Acme. ')[1],google.is_closed(),want)
    b.close()
assert not wrong, wrong
