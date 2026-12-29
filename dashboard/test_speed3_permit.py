"""Run: ~/.octavian/venv/bin/python test_speed3_permit.py. When the recipient changed during a question, the message for the first one is not written."""
import signal, subprocess, sys, types
signal.alarm(90)
import control

generation, recipient, message = 0, 'Alice', ''
def driver(tool, **k):
    global generation, message
    if tool == 'get_window_state':
        generation += 1
        elements = [dict(role='AXButton',label='Enable formatting'),
                    dict(role='AXStaticText',label=recipient),
                    dict(role='AXTextField',label='Message',value=message)]
        for i,e in enumerate(elements,1): e.update(element_index=i,element_token=f'{generation}:{i}')
        return dict(elements=elements)
    if not k['element_token'].startswith(f'{generation}:'): raise RuntimeError('stale')
    if tool in ('type_text','set_value'): message = k.get('text') or k['value']; assert recipient == 'Alice', 'wrote to Bob'
    return dict(effect='confirmed')
def allow(kind,title,text,button):
    global recipient
    print(title,text)
    recipient = 'Bob'
    return True,''
c = control.Control(driver)
c.task,c.typed,c.field,c.ask = {},set(),{},allow
w,items = c.read(dict(pid=1,window_id=2,app_name='Forms',title='Draft'))
try:
    for line in ['click 1 "Enable formatting"', 'type 3 "For Alice only"']:
        c.act(c.task,control.command(line),w,items)
except RuntimeError as error: print(error)
