"""Run: ~/.octavian/venv/bin/python test_speed2_pause.py. After a pause he looks again before he presses anything."""
import control, signal, time, threading
signal.alarm(90)
w = dict(pid=1,window_id=2,app_name='Forms',title='Form',layer=0,is_on_screen=True,
         bounds=dict(x=0,y=0,width=500,height=500))
label, reads = 'Preview', 0
def resume():
    global label
    label = 'Delete'
    c.do(dict(do='go'))
def driver(tool, **k):
    global reads
    if tool=='list_windows': return dict(windows=[w])
    if tool=='get_window_state':
        if k.get('include_accessibility_tree') is False: return dict(screenshot_width=500,screenshot_height=500)
        reads += 1
        if reads==4:
            c.do(dict(do='pause'))
            threading.Timer(.1,resume).start()
        return dict(elements=[dict(role='AXButton',label=label,element_index=1,element_token='t',
                                   frame=dict(x=0,y=0,w=50,h=50))])
    if tool=='click': print('clicked',label)
    return {}
class Head:
    def ask(self,text,picture):
        if reads==1: return ['look']
        if picture: return ['wait 0']
        return ['at 20 20 "Preview"', 'done "ok"'] if 'Preview' in text else ['done "changed"']
c = control.Control(driver,Head)
c.ask = lambda *a: (print('asked') or False,'')
c.picture = lambda w: (b'\x89PNG'+bytes(12)+(500).to_bytes(4,'big')*2,'image/png')
c.task = dict(text='x',began=time.time(),window=None,on=True,last='')
said = c.work(c.task); print(said); assert said == 'changed'
