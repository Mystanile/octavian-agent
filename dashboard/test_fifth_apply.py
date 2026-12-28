"""Run: ~/.octavian/venv/bin/python test_fifth_apply.py. What goes out: nothing in a preview, the same form once, and only the answers that Myst saw. Hidden browser, stand-in only."""
import signal, tempfile, os
signal.alarm(85)
from apply_stand_in import *
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    def step(j, button):
        try: apply.one_step(page,j,{},'facts','',ai(dict(state='send',moves=[dict(do='press',on=button)])))
        except apply.Stop as s: print('stopped',s.why)
    def form(fields,button,extra=''):
        got.clear()
        page.set_content(f'''<form>{fields}<button>{button}</button></form>{extra}
        <script>document.forms[0].onsubmit=e=>{{e.preventDefault();fetch('/done',{{method:'POST',body:new URLSearchParams(new FormData(e.target)).toString()}});}}</script>''')
        return job(pressed=False,review='',approved=None,preview=False)
    fields='<label>Full name<input name=name value=Sam></label><label>Location<input name=city value=Toronto></label><label>Preferred location<input name=area value=West></label>'
    j=form(fields,'Apply now')
    j['preview']=True
    step(j,'Apply now')
    print('preview',got); assert not got
    fields+='<label>Phone<input name=phone value=123></label>'
    j=form(fields,'Submit application')
    step(j,'Submit application')
    page.locator('button').evaluate("e=>e.textContent='Submit'")
    step(j,'Submit')
    print('renamed',got); assert len(got) == 1
    j=form(fields,'Confirm','<button>Next</button>')
    j['review']=True
    step(j,'Confirm')
    j=job(review='',approved=apply.load()['jobs']['j'].get('approved'))
    page.fill('[name=name]','Changed')
    step(j,'Confirm')
    print('after approval',got); assert not got
    j=form(fields+'<label>Skills<select multiple name=skills><option selected>A</option><option>B</option></select></label>','Submit')
    j['review']=True
    step(j,'Submit')
    j=job(review='',approved=apply.load()['jobs']['j'].get('approved'))
    page.select_option('select',['A','B'])
    step(j,'Submit')
    print('multi-select',got); assert not got
    b.close()
