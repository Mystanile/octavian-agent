"""Run: ~/.octavian/venv/bin/python test_speed4_retry.py. After an error while typing, the text is not typed again."""
import signal, control
signal.alarm(90)
generation, text = 0, ''
def driver(tool, **k):
    global generation, text
    if tool == 'get_window_state':
        generation += 1
        return dict(elements=[dict(role='AXTextArea',label='Body',value=text,
                                  element_index=1,element_token=f'{generation}:1')])
    if k['element_token'] != f'{generation}:1': raise RuntimeError('stale')
    if tool == 'set_value': raise RuntimeError('read-only AXValue')
    text += k['text']
    if text == 'Hello': raise RuntimeError('tool error checking field after input')
    return dict(effect='confirmed')
c = control.Control(driver)
c.typed, c.field = set(), {}
w, items = c.read(dict(pid=1,window_id=2,app_name='Mail'))
try: c.act({},control.command('type 1 "Hello"'),w,items)
except RuntimeError as error: print(error)
print('Body:',text); assert text == 'Hello'
