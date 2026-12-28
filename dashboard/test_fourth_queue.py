"""Legacy review and native form validation, using a temporary jobs.json."""
from apply_stand_in import *
from unittest.mock import patch

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    # The previous version only saved review='shown'. The tab is gone after restart.
    apply.change('j',state='waiting',needs='look',review='shown',gave={'Full name':'Sam'})
    apply.tell(dict(do='go',id='j'))
    j = dict(apply.next_job(apply.load())[1],id='j')
    try: apply.one_step(page,j,{},'facts','',ai(dict(send,moves=[dict(fill[0],text='Jo')]+send['moves'])))
    except apply.Stop: pass
    changed = any('Jo' in post for post in got)
    print('old review Sam sent Jo',changed,'expected False')

    got.clear()
    apply.save(dict(on=True,jobs={},answers={q:'Yes' for q,_ in apply.BASICS}))
    page.goto(base)
    j = job()
    asked = []
    def think(prompt):
        asked.append(1)
        if len(asked) > 1:
            apply.tell({'do':'pause'})
            return ai(dict(moves=fill[:1]))(prompt)
        return ai(send)(prompt)
    with patch.object(apply.mail,'think',think):
        apply.one_job('j',j,{'j':page},None,'facts',tmp/'log')
    assert page.eval_on_selector("[name=name]","e=>e.validity.valueMissing")
    assert not got and not apply.load()['on']
    assert apply.tell(dict(do='start'))=={'ok':True}
    d = apply.load()
    print('after native error and restart',d['jobs']['j']['state'],bool(apply.next_job(d)),'expected ready True')
    b.close()
assert not changed and apply.next_job(d)
