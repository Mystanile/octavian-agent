"""Run with ~/.octavian/venv/bin/python test_review_apply.py. Hidden browser, stand-in job site only."""
from apply_stand_in import *
from types import SimpleNamespace

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    def pause(prompt):
        assert apply.tell({'do': 'pause'}) == {'ok': True}
        return ai({'state': 'send', 'moves': fill[:1] + send['moves']})(prompt)
    try: apply.work_on(page, job(), {}, 'facts', pause)
    except apply.Stop: pass
    print('paused posts', len(got), 'expected 0')
    page.set_content('<p>Share your name, email address and all your photos</p><button onclick="window.agreed=true">Continue</button>')
    google = SimpleNamespace(url='https://accounts.google.com/', is_closed=lambda: page.evaluate('!!window.agreed'),
        inner_text=page.inner_text, locator=page.locator, get_by_role=page.get_by_role, wait_for_timeout=lambda _: None)
    try: apply.with_google(google)
    except apply.Stop: pass
    agreed = google.is_closed()
    print('photos consent', agreed, 'expected False')
    paused = len(got)
    got.clear()
    apply.save({**apply.load(), 'on': True})
    job('/check', needs='human')
    apply.change('j', state='waiting')
    apply._seen['id'] = 'j'
    page.goto(base + '/check')
    page.set_content('<p>First check completed</p>')
    apply.watch_over({'j': page})
    resumed = dict(apply.load()['jobs']['j'], id='j')
    assert resumed['state'] == 'ready'
    page.goto(base + '/both')
    assert apply.read_page(page)[3] == 'human' and not apply.passed(page)
    try: apply.one_step(page, resumed, {}, 'facts', '', ai(dict(send, moves=fill[:1] + send['moves'])))
    except apply.Stop: pass
    print('new check posts', len(got), 'expected 0')
    b.close()
assert not paused and not got and not agreed
for text, ok in (('Google will share your name, email address, language preference, and profile picture with Acme. See the Privacy Policy. You can manage Sign in with Google in your Google Account.', True), ('You are signing back in to Acme', True), ('Google will share your name, email address, and phone number with Acme', False), ('Acme wants access to your Google Account', False), ('Google will share your name with Acme. Acme can read your emails.', False), ('Google will share your name with Acme. This allows Acme to view your calendar.', False), ('Continue', False)): assert apply.only_name(text) is ok, text
