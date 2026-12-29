"""Run: ~/.octavian/venv/bin/python test_silent.py. When Claude says nothing, a fresh one goes on, and it knows what is done and what Myst answered. No real Claude."""
import os, stat, tempfile, time
from pathlib import Path
import control
control.SILENCE = 1
folder = tempfile.TemporaryDirectory(); f = Path(folder.name)
(f / 'claude').write_text(f'''#!{os.sys.executable}
import json, sys, time
from pathlib import Path
f = Path({str(f)!r}); me = len(list(f.glob('life*'))); (f / f'life{{me}}').touch(); n = 0
def say(t): print(json.dumps(dict(type='stream_event', event=dict(type='content_block_delta', delta=dict(type='text_delta', text=t)))), flush=True)
for line in sys.stdin:
    (f / 'heard').open('a').write(f'{{me}} ' + json.loads(line)['message']['content'][0]['text'].replace(chr(10), ' / ') + chr(10)); n += 1; always = (f / 'always').exists()
    if not always and me == 0 and n == 1: say('click 1 "Make it bold"\\nask "Which colour?"\\n')
    elif always or me == 0: time.sleep(60)
    else: say('done "It is bold."\\n')
    print(json.dumps(dict(type='result')), flush=True)
'''); (f / 'claude').chmod(0o700); os.environ['OCTAVIAN_CLAUDE'] = str(f / 'claude')
window = dict(app_name='Forms', title='Form', pid=1, window_id=2, layer=0, is_on_screen=True, z_index=1, bounds=dict(x=0, y=0, width=500, height=500)); did = []
def driver(tool, **k):
    if tool == 'click': did.append(tool)
    return dict(windows=[window], elements=[dict(element_index=1, element_token='1', role='AXButton', label='Bold', actions=['AXPress'])])
def run(c):
    c.do(dict(do='start', text='Make it bold')); end = time.time() + 20
    while c.task['on'] and time.time() < end:
        if q := c.question: c.do(dict(do='answer', id=q['id'], yes=True, text='Red'))
        time.sleep(.02)
    return c.task['last']
last = run(control.Control(driver)); again = (f / 'heard').read_text().splitlines()[-1]; print(last, '|', again[:260])
assert last == 'It is bold.' and did == ['click'], (last, did)
assert again.startswith('1 Myst says: Make it bold') and 'Done: click 1 "Make it bold"' in again and 'Myst answered: Red' in again, again
(f / 'always').touch(); began = time.time(); last = run(control.Control(driver)); print(last, round(time.time() - began, 1), 's')
assert last == 'Claude does not answer.' and time.time() - began < 12, last
print('silent ok'); folder.cleanup()
