"""A slow autocomplete on a stand-in job site."""
from apply_stand_in import *
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    page.set_content('''<input role=combobox aria-label=City onclick="console.log('opened')">''')
    page.on('console',lambda msg: apply.tell(dict(do='pause')) if msg.text=='opened' else None)
    try: apply.one_step(page,job(),{},'facts','',ai(dict(moves=[dict(do='fill',on='City',text='Toronto',**{'from':'facts'})])))
    except apply.Stop: pass
    assert not apply.load()['on']
    value = page.input_value('input')
    print('city typed after Pause',repr(value),"expected ''")
    b.close()
assert not value
