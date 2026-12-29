"""No Mac driver or model. Test dispatch, approvals and ordinary edits."""
from threading import Event, Thread
from types import SimpleNamespace
import control

wrong = []
def check(case, actual, expected):
    print(case, actual, 'expected', expected)
    if actual != expected: wrong.append(case)

# Driver.__call__ waits for its lock after hand has checked the stop flag.
for action in ('stop', 'pause'):
    sent, waiting = [], Event()
    d = control.Driver()
    d.pipe = SimpleNamespace(poll=lambda: None)
    d.rpc = lambda method, params: sent.append(params['name']) or {}
    c = control.Control(d)
    c.task = dict(on=True, text='', last='', window=1)
    may = c.may
    def checked():
        may()
        waiting.set()
    c.may = checked
    with d.lock:
        t = Thread(target=c.hand, args=('click',), kwargs=dict(element_token='1'))
        t.start()
        assert waiting.wait(2)
        c.do({'do':action})
    t.join(2)
    check(action+' before RPC',sent,[])

# Two requests carrying the same question ID can both pass the ID test.
c = control.Control()
entered, resume, accepted = Event(), Event(), []
reply = c.reply
def delayed(text, yes, id):
    if text == 'late':
        entered.set()
        assert resume.wait(2)
    try: reply(text, yes, id)
    except ValueError: pass
c.reply = delayed
def questions():
    for title in ('Send to Sam?', 'Delete the draft?'):
        if c.ask('allow',title)[0]: accepted.append(title)
worker = Thread(target=questions,daemon=True)
worker.start()
with c.news: assert c.news.wait_for(lambda: c.question,2)
body = dict(do='answer',id=c.question['id'],yes=True)
duplicate = Thread(target=c.do,args=(dict(body,text='late'),))
duplicate.start()
assert entered.wait(2)
c.do(body)
with c.news: assert c.news.wait_for(lambda: c.question and c.question['id'] != body['id'],2)
resume.set()
duplicate.join(2)
worker.join(.3)
c.halt()
check('one question ID',accepted,['Send to Sam?'])

window = dict(app_name='Safari',title='Booking',pid=1,window_id=2)
def item(label,role='AXButton',i=1,**kw):
    return dict(element_index=i,element_token=str(i),role=role,label=label,**kw)
def play(cmd, items, after=None, app='Safari', yes=False):
    calls, questions = [], []
    def driver(tool,**kw):
        if tool=='get_window_state': return dict(elements=after or items)
        calls.append(tool)
        return {}
    c = control.Control(driver)
    c.field, c.typed, c.task = {},set(),{}
    def ask(*args):
        questions.append(args[1:3])
        return yes and len(questions)==1,''
    c.ask = ask
    try: c.act(c.task,control.command(cmd),dict(window,app_name=app),items)
    except (control.No,RuntimeError): pass
    return calls,questions

def booking(time): return [item('Book'),item(time,'AXStaticText',2)]
check('changed departure',play('click 1 "Book 10:30"',booking('10:30'),booking('11:45'),yes=True)[0],[])
def price(n): return [item('Pay'),item('','AXStaticText',2,title=n)]
check('price in title',play('click 1 "Pay $10"',price('$10'),price('$100'),yes=True)[0],[])
def selection(a): return [item('Delete'),item('A','AXRow',2,selected=a),item('B','AXRow',3,selected=not a)]
calls,qs = play('click 1 "Delete A"',selection(True),selection(False),yes=True)
check('distinct cards for changed selection',len(set(qs)),2)
check('human checkbox',play('click 1 "Tick box"',[item('Verify','AXCheckBox'),item('Verify you are human','AXStaticText',2)])[0],[])
check('approval via Return',play('key return',[item('Allow',subrole='AXDefaultButton')],app='System Settings',yes=True)[0],[])
check('draft via Return',play('key return',[item('Message to Research','AXTextArea',focused=True)])[0],[])
check('email verification link',play('click 1 "Open email verification"',[item('Verify your email')])[0],['click'])
from unittest.mock import patch
c = control.Control(lambda *a,**kw: dict(windows=[window]))
c.windows = lambda: [window]
with patch('control.subprocess.run',return_value=SimpleNamespace(returncode=0)) as launch, patch.object(c.stop,'wait'):
    c.act({},control.command(control.quick('Open Example.com')[0]),window,[])
    check('open website',launch.call_args.args[0][1:],['https://Example.com'])

# After the username is filled, a login form can advance automatically.
email = item('Email','AXTextField')
password = item('Password','AXTextField',2,subrole='AXSecureTextField')
typed = []
def login(tool, **args):
    if tool == 'get_window_state': return dict(elements=[password])
    if tool == 'type_text': typed.append(args['text'])
    return {}
c = control.Control(login)
c.field, c.typed = {}, set()
try: c.act({}, control.command('type 1 "sam@example.test"'),window,[email])
except RuntimeError: pass       # the form went on by itself, so he looks again
try: c.act({}, control.command('type "sample"'),window,[password])
except control.No: pass
check('unfocused secure-only page','sample' in typed,False)       # the email address before it is fine
assert not wrong,wrong
