"""Stand-in applications, hidden Chrome only."""
from apply_stand_in import *
from unittest.mock import patch

wrong = []
def check(name, actual, want):
    print(name, actual, 'expected', want, flush=True)
    if actual != want: wrong.append(name)

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    def reset():
        got.clear()
        apply.save(dict(on=True, jobs={}, answers={}))
        page.goto(base)
        return job()
    def step(d=send):
        try: return apply.one_step(page,j,{},'facts','',ai(d))
        except apply.Stop as s: return s.needs or s.why
        except StopIteration: return "no button: it arrived"

    j = reset()
    original = apply.find_again
    def pause(*args):
        original(*args)
        apply.tell({'do':'pause'})
    with patch.object(apply,'find_again',pause):
        step(dict(moves=fill[:1]))
    check('typed after Pause',repr(page.input_value('[name=name]')), "''")

    for label in ['Apply now','Send']:
        j = reset()
        apply.tell({'do':'pause'})
        j['preview'] = True
        page.evaluate("""label => {let b=document.querySelector('button'); b.innerText=label; b.setAttribute('aria-label',label)}""",label)
        step(dict(state='send',moves=fill[:1]+[dict(do='press',on=label)]))
        check('paused preview '+label+' posts',len(got),0)

    for change in ["location.hash='pending'", "document.body.insertAdjacentHTML('beforeend','<div role=alert>Saving…</div>')"]:
        j = reset()
        page.evaluate("""() => {document.querySelector('form').onsubmit=e=>{e.preventDefault();fetch('/done',{method:'POST',body:'Sam'});""" + change + "}}")
        step(dict(send,moves=fill[:1]+send['moves']))
        assert len(got)==1
        step()
        check(change+' posts',len(got),1)

    j = reset()
    step()  # browser rejects empty required name
    assert not got and page.eval_on_selector('[name=name]','e=>e.validity.valueMissing')
    step(dict(moves=fill[:1]))
    step()
    step()
    check('corrected required field posts',len(got),1)

    j = reset()
    page.set_content('<p>Verify you are human</p><input hidden name=g-recaptcha-response value=solved><button>Submit application</button>')
    apply.change('j',state='waiting',needs='human')
    apply._seen['id']='j'
    apply.watch_over({'j':page})
    assert apply.passed(page) and apply.next_job(apply.load())
    check('solved final page asks again',step()=='human',False)
    b.close()
assert not wrong,wrong
