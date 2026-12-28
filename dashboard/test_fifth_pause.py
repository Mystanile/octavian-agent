"""Run: ~/.octavian/venv/bin/python test_fifth_pause.py. Enter in a box that searches a list never sends the form, also not when you press Pause at that moment."""
import os, tempfile, signal
signal.alarm(85)
from apply_stand_in import *
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page()
    page.goto(base)
    page.set_content('''<form><input name=city role=combobox aria-label=City oninput="if(value==='Toronto') console.log('pause')"><button>Submit application</button></form>
    <script>document.forms[0].onsubmit=e=>{e.preventDefault();fetch('/done',{method:'POST',body:e.target.city.value})}</script>''')
    def pause(msg):
        if msg.text=='pause':
            apply.tell(dict(do='pause'))
            print('paused',not apply.load()['on'],'posts',got)
    page.on('console',pause)
    try: apply.one_step(page,job(),{},'facts','',ai(dict(moves=[{'do':'fill','on':'City','text':'Toronto','from':'facts'}])))
    except apply.Stop: pass
    print('still paused',not apply.load()['on'],'posts',got); assert not got
    apply.save({**apply.load(), 'on': True}); page.remove_listener('console', pause); page.fill('input', '')
    apply.one_step(page,job(),{},'facts','',ai(dict(moves=[{'do':'fill','on':'City','text':'Toronto','from':'facts'}]))); print('running, posts', got); assert not got
    b.close()
