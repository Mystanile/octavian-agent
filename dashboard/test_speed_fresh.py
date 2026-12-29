"""Run: ~/.octavian/venv/bin/python test_speed_fresh.py. A page that became private since the last look is not photographed."""
import signal, time, control
signal.alarm(90)
window = dict(app_name='Safari', title='Form', pid=1, window_id=2, layer=0, is_on_screen=True, z_index=1, bounds=dict(x=0,y=0,width=500,height=500))
lists = 0
def driver(tool, **k):
    global lists
    if tool == 'list_windows':
        lists += 1
        if lists == 2: window['title'] = 'Octavian'
        return dict(windows=[window.copy()])
    if k.get('include_accessibility_tree') is False:
        return dict(content=[dict(type='image',data='cHJpdmF0ZQ==')])
    return dict(window_title=window['title'],elements=[dict(role='AXButton',label='View',element_index=1,element_token='t')])
class Head:
    def ask(self,text,picture):
        if lists == 1: return ['wait 0','look']
        print('actual title',window['title'],'picture sent to fake head',picture)
        assert picture is None; return ['done "ok"']
c = control.Control(driver,Head)
c.work(dict(text='x',began=time.time(),window=None))
