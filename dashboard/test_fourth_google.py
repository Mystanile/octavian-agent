"""Fake Google chooser and consent screen. No Google connection."""
from apply_stand_in import *
from types import SimpleNamespace

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    page.set_content('''<button id=account onclick="this.remove();consent.hidden=false;console.log('chosen')">Sam</button>
        <section hidden id=consent>Google will share your name and email address with Acme.
        <button onclick="window.agreed=true">Continue</button></section>''')
    page.eval_on_selector('#account','(e,email)=>e.dataset.email=email',apply.mail.brief.USER)
    page.on('console',lambda msg: apply.tell(dict(do='pause')) if msg.text=='chosen' else None)
    google = SimpleNamespace(url='https://accounts.google.com/',is_closed=lambda:page.evaluate('!!window.agreed'),
        inner_text=page.inner_text,locator=page.locator,get_by_role=page.get_by_role,wait_for_timeout=page.wait_for_timeout)
    try: apply.one_step(google,job(google=True),{},'facts','',ai())
    except apply.Stop: pass
    assert not apply.load()['on']
    clicked = google.is_closed()
    print('Google Continue after Pause',clicked,'expected False')
    b.close()
assert not clicked
