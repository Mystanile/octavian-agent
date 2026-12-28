"""Run: ~/.octavian/venv/bin/python test_fifth_letter.py. Another file with the same name is not what Myst saw. The same letter, printed again, is."""
import os,signal,tempfile
signal.alarm(80)
from apply_stand_in import *
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page()
    page.goto(base)
    page.set_content('''<form action=/done method=post enctype=multipart/form-data>
    <label>Cover letter<input type=file name=letter></label><button>Submit application</button></form>''')
    def step(j,content):
        page.set_input_files('input',dict(name='letter.pdf',mimeType='application/pdf',buffer=content))
        try: apply.one_step(page,j,{},'facts','',ai(send))
        except apply.Stop as s: return s.needs
    assert step(job(review=True),b'%PDF-1.4 reviewed')=='look'
    apply.change('j',state='waiting',needs='look')
    apply.tell(dict(do='go',id='j'))
    step(dict(apply.next_job(apply.load())[1],id='j'),b'%PDF-1.4 replaced')
    print('reviewed letter.pdf, received replacement:',any('replaced' in body for body in got))
    assert not any('replaced' in body for body in got)
    prints = []
    for n in range(2): f = apply.letter_file({'id': 'j'}, 'Hello.\n\nThis is a letter.'); page.goto('about:blank'); page.set_content('<input type=file name=letter>'); page.set_input_files('input', f); prints.append(apply.filled(page)); page.wait_for_timeout(1100)
    print('the same letter printed twice counts as the same:', prints[0] == prints[1]); assert prints[0] == prints[1]
    b.close()
