"""Run: ~/.octavian/venv/bin/python test_speed2_title.py. A window without a title does not stop the work."""
import control, signal, time
signal.alarm(90)
window = dict(app_name='Forms',pid=1,window_id=2,layer=0,is_on_screen=True,
              bounds=dict(x=0,y=0,width=500,height=500))
def driver(tool, **k):
    if tool=='list_windows': return dict(windows=[window])
    return dict(elements=[])
class Head:
    def ask(self,text,picture):
        return ['wait 0'] if 'Myst says' in text else ['done "ok"']
    def close(self): pass
c = control.Control(driver, Head)
c.task = dict(text='x',began=time.time(),window=None,on=True,last='')
c.run(c.task)
print(c.task['last']); assert c.task['last'] == 'ok'
