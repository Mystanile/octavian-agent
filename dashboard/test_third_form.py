"""Hidden browser and local stand-in form only."""
from apply_stand_in import *

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    page.evaluate("""document.querySelector('form').insertAdjacentHTML('beforeend',
       '<p>Verify you are human</p><label><input type=checkbox id=human>I am not a robot</label>')""")
    assert apply.read_page(page)[3]=='human'
    apply.one_step(page,job(),{},'facts','',ai(dict(moves=[dict(do='press',on='not a robot')])))
    ticked = page.is_checked('#human')
    print('clicked human checkbox',ticked,'expected False')

    page.goto(base)
    j = job(review=True)
    try: apply.one_step(page,j,{},'facts','',ai(dict(send,moves=fill[:1]+send['moves'])))
    except apply.Stop as s:
        assert s.needs=='look' and not got and page.input_value('[name=name]')=='Sam'
        apply.change('j',state=s.state,needs=s.needs)
    else: raise AssertionError('no review')
    apply.tell(dict(do='go',id='j'))
    resumed = dict(apply.next_job(apply.load())[1],id='j')
    changed = dict(fill[0],text='Jo')
    try: apply.one_step(page,resumed,{},'facts','',ai(dict(send,moves=[changed]+send['moves'])))
    except apply.Stop: pass
    sent = any('Jo' in post for post in got)
    print('approved Sam, submitted Jo',sent,'expected False')
    b.close()
assert not ticked and not sent
