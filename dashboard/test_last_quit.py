"""Run: ~/.octavian/venv/bin/python test_last_quit.py. The app quits or crashes while he works. Without the bar there is no Stop, no Escape and no mouse, so he has to stop too."""
import threading, time
import control
window = dict(app_name='Notes', title='List', pid=1, window_id=2, layer=0, is_on_screen=True, z_index=1, bounds=dict(x=0, y=0, width=500, height=500))
presses = []
def driver(tool, **k):
    if tool == 'click': presses.append(time.time())
    return dict(windows=[window], elements=[dict(element_index=1, element_token='1', role='AXButton', label=f'Bold {len(presses)}', actions=['AXPress'])])
class Head:
    def ask(self, *_): time.sleep(.3); yield 'click 1 "Make it bold"'
    def close(self): pass
c = control.Control(driver, Head); c.do(dict(do='start', text='x'))
seq, end = 0, time.time() + 3
while time.time() < end: seq = c.after(seq, 1)['seq']      # the bar listens, as bar.js does
quit = time.time(); time.sleep(12)                         # and now the app is gone
late = [t for t in presses if t > quit + 6]
print('presses while the bar was there', len([t for t in presses if t <= quit]), '| more than 6 s after the app was gone', len(late), 'expected 0 | still on:', c.show()['on'])
c.do(dict(do='stop'))
assert not late
