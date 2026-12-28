"""Fake submissions and consent in hidden Chrome only."""
from apply_stand_in import *
from unittest.mock import patch
from types import SimpleNamespace

wrong = []
def check(name, actual, want):
    print(name, actual, 'expected', want, flush=True)
    if actual != want: wrong.append(name)

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    page.fill('[name=name]','Sam')
    original = apply.asks_human
    def pause(page_,text=None):
        result = original(page_,text)
        if text is None and page.locator('button').count() and len(looks)==1:
            apply.tell({'do':'pause'})
        if text is None: looks.append(result)
        return result
    looks = []
    with patch.object(apply,'asks_human',pause):
        try: apply.one_step(page,job(),{},'facts','',ai(send))
        except apply.Stop: pass
    assert not apply.load()['on']
    check('Pause during last human check, posts',len(got),0)

    apply.save(dict(on=True,answers={},jobs={}))
    page.goto(base)
    page.set_content('<label>Full name<input value=Sam></label><button onclick="location.href=\'/review\'">Submit</button>')
    j = job()
    apply.one_step(page,j,{},'facts','',ai(send))
    assert page.url.endswith('/review')
    page.set_content('<form method=post action=/done><button>Submit application</button></form>')
    try:
        for _ in range(2): apply.one_step(page,j,{},'facts','',ai(dict(ask=[dict(q='Start date?')])))      # he thinks twice before he asks
    except apply.Stop as end:
        assert end.needs=='answers'
        apply.change('j',state=end.state,needs=end.needs,ask=end.ask)
    else: raise AssertionError('no question')
    apply.tell(dict(do='answer',id='j',answers={'Start date?':'May'}))
    resumed = dict(apply.next_job(apply.load())[1],id='j')
    got.clear()
    for _ in range(2):
        try: apply.one_step(page,resumed,{},'facts','',ai(send))
        except (apply.Stop, StopIteration): break
    check('second page after answering, posts',len(got),1)

    for text in ['Google will share your name and email address with Acme. Acme will also view your Google Tasks.',
                 'Google will share your name and email address with Acme. You can review permissions in your Google Account.']:
        page.goto(base)
        page.set_content(f'<p>{text}</p><button onclick="window.agreed=true">Continue</button>')
        google = SimpleNamespace(url='https://accounts.google.com/', is_closed=lambda: page.evaluate('!!window.agreed'),
            inner_text=page.inner_text, locator=page.locator, get_by_role=page.get_by_role, wait_for_timeout=lambda _: None)
        try: apply.with_google(google)
        except apply.Stop: pass
        check(text,google.is_closed(),'Tasks' not in text)
    b.close()
assert not wrong,wrong
