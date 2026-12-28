"""Run with hidden Chrome and a loopback stand-in only."""
from apply_stand_in import *

wrong = []
def check(case, want):
    print(case, got, 'expected', want, flush=True)
    if got != want: wrong.append(case)

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    def reset(html, **opts):
        got.clear()
        apply.save(dict(on=True, jobs={}, answers={}))
        page.goto(base)
        page.set_content(html)
        return job(**opts)
    def step(move=send):
        try: return apply.one_step(page,j,{},'facts','',ai(move))
        except apply.Stop as s: return s.needs

    j = reset('<form action=/done method=post><label>Full name<input name=name value=Sam></label><label>Email<input type=email value=sam@example.org></label><button>Apply now</button></form>',preview=True)
    apply.tell(dict(do='pause'))
    step(dict(state='send',moves=[dict(do='press',on='Apply now')]))
    check('paused quick apply',[])

    j = reset('''<form method=post action=/done><x-field></x-field><input type=hidden name=name>
        <button>Submit application</button></form><script>
        document.querySelector('x-field').attachShadow({mode:'open'}).innerHTML='<label>Full name<input value=Sam></label>';
        document.querySelector('form').onsubmit=e=>e.target.elements.name.value=document.querySelector('x-field').shadowRoot.querySelector('input').value
        </script>''',review=True)
    assert step()=='look'
    apply.change('j',state='waiting',needs='look')
    apply.tell(dict(do='go',id='j'))
    j = dict(apply.next_job(apply.load())[1],id='j')
    step(dict(send,moves=[dict(fill[0],text='Jo')]+send['moves']))
    check('approved Sam in web component',[])

    for message in ('Please wait…','Saving…'):
        j = reset('''<label>Full name<input value=Sam></label><button onclick="fetch('/done',{method:'POST',body:'Sam'});statusLine.innerText=''' + "'" + message + "'" + '''">Submit application</button><div role=alert id=statusLine></div>''')
        step()
        step()
        check(message,['Sam'])
    b.close()
assert not wrong, wrong
