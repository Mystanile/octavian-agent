"""No real driver, model, windows or clock."""
import control
from types import SimpleNamespace
from unittest.mock import patch

wrong = []
def check(name, got, want):
    print(name, got, 'expected', want)
    if got != want: wrong.append(name)

def play(cmd, items, after=None, app='Safari', yes=False):
    sent, asked = [], []
    def driver(tool, **kw):
        if tool == 'get_window_state': return dict(elements=after or items)
        sent.append(tool)
        return {}
    c = control.Control(driver)
    c.task, c.typed, c.field = {}, set(), {}
    def answer(*a):
        asked.append(a[1])
        return yes and len(asked)==1,''
    c.ask = answer
    try: c.act({},control.command(cmd),dict(app_name=app,title='Window',pid=1,window_id=7),items)
    except (RuntimeError,control.No): pass
    return sent

def button(s,**kw): return dict(element_index=1,element_token='1',label=s,role='AXButton',**kw)
def booking(t): return [button('Book'),dict(role='AXStaticText',label='Departure '+t)]
with patch.object(control.time,'localtime',return_value=SimpleNamespace(tm_hour=9,tm_min=30)):
    check('changed AM to PM',play('click 1 "Book 9:30 AM"',booking('9:30 AM'),booking('9:30 PM'),yes=True),[])
check('changed recipient in help',play('click 1 "Send to Sam"',[button('Send',help='Send to Sam')],[button('Send',help='Send to Jo')],yes=True),[])
check('human check',play('click 1 "Verify"',[button('Verify'),dict(role='AXStaticText',label='Verify you are human')]),[])
check('approval button',play('click 1 "Continue"',[button('Yes, proceed'),dict(role='AXStaticText',label='Run this command?')],app='T3 Code',yes=True),[])

# Safari smart search field and the actual dashboard title and approval label.
items = [dict(role='AXTextField',label='Smart Search Field',value='http://localhost:9999'),button('Yes, once')]
sent = []
def safari(tool,**kw):
    if tool == 'get_window_state': return dict(elements=items,window_title='Octavian')
    sent.append(tool)
    return {}
c = control.Control(safari)
c.task, c.field, c.typed = {},{},set()
c.ask = lambda *args: (True,'')
window,items = c.read(dict(app_name='Safari',pid=1,window_id=7))
try: c.act({},control.command('click 1 "Continue"'),window,items)
except control.No: pass
check('dashboard approval',sent,[])

for what in ('pause','stop'):
    sent = []
    driver = control.Driver()
    c = control.Control(driver)
    c.task = dict(on=True,text='',last='',window=1)
    driver.begin = lambda: c.do(dict(do=what))  # driver is restarting before click RPC
    driver.rpc = lambda method,params: sent.append(params['name']) or {}
    try: c.hand('click',element_token='1')
    except (control.Stopped,RuntimeError): pass
    check(what+' during driver restart',sent,[])
assert not wrong,wrong
