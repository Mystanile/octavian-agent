"""Fake screen and driver. No app is opened."""
import control

wrong = []
def check(name, result, want):
    print(name,result,'expected',want)
    if result != want: wrong.append(name)

def play(app, item, command, *others):
    sent = []
    def driver(tool, **kw):
        if tool == 'get_window_state': return dict(elements=[item,*others])
        sent.append(tool)
        return {}
    c = control.Control(driver)
    c.task, c.typed, c.field = {}, set(), {}
    c.ask = lambda *args: (False,'')
    try: c.act({},control.command(command),dict(app_name=app,title='',pid=1,window_id=1),[item,*others])
    except (control.No, RuntimeError): pass
    return sent

def field(role,label): return dict(element_index=1,element_token='1',role=role,label=label,focused=True)
check('hCaptcha', play('Safari',field('AXCheckBox','I am human'),'click 1 "Tick the box"'),[])
check('existing draft',play('Safari',field('AXButton','Comment'),'click 1 "Add comment"',dict(role="AXTextArea",label="Add a comment",value="Looks good",element_index=2)),[])
check('Mail send',play('Mail',field('AXTextArea','Message'),'key cmd+shift+d'),[])
check('Notes newline',play('Notes',field('AXTextArea','Body'),'key return'),['press_key'])
check('website',control.quick('open https://example.vercel.app')[0],'open "https://example.vercel.app"')
assert not wrong,wrong
