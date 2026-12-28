"""Run: ~/.octavian/venv/bin/python test_fifth_control.py. A click by place follows the rules of a click by number, deleting is always asked, pages on this Mac stay closed, and work stops with the bar."""
import signal, time, control
signal.alarm(75)
w=dict(pid=1,window_id=2,title='Forum',app_name='Safari',bounds=dict(x=0,y=0,width=500,height=500),is_on_screen=True,layer=0)
items=[dict(element_index=2,element_token='2',role='AXTextArea',value='My draft'),dict(role='AXButton',element_index=1,element_token='1',label='Comment',frame=dict(x=10,y=10,w=90,h=50))]
clicks=[]
def driver(tool,**kw):
    if tool=='click': clicks.append(1); print('clicked',kw.get('element_token','coordinates'))
    return dict(screenshot_width=500,screenshot_height=500,windows=[w],elements=items)
c=control.Control(driver)
c.typed,c.field=set(),{}
c.picture=lambda w:(b'\x89PNG'+bytes(12)+(500).to_bytes(4,'big')*2,'image/png')
def refuse(*args): raise control.No('asked')
c.permit=refuse
for cmd in ['click 1 "Comment"', 'at 30 30 "Comment"']:
    try: c.act({},control.command(cmd),w,items)
    except control.No as e: print(e)
assert not clicks
for label,role,why,address in [('Delete draft.pdf','AXLink','', ''),('OK','AXButton','Open it AND delete it',''),('Edit','AXButton','', 'http://[::1]:9000/')]:
    try: got=control.rule(('click',''),dict(role=role,label=label),dict(w,address=address),why)
    except control.No as e: got=f'NO {e}'
    print(label,why,address,'permission',repr(got)); assert got
class Head:
    def ask(self,*args):
        time.sleep(5)
        yield 'click 1 "Bold"'
        yield 'done "done"'
    def close(self): pass
items[1]['label']='Bold'
c=control.Control(driver,Head)
c.after(0,0)
print('last idle poll, then start and disconnect',flush=True)
c.do(dict(do='start',text='bold'))
c.thread.join(8)
assert not clicks
