"""Run: ~/.octavian/venv/bin/python test_speed_write.py. Text is never typed twice, and half a text does not count."""
import signal, control
signal.alarm(90)
def run(hidden):
    value, calls = '', []
    def driver(tool, **k):
        nonlocal value
        if tool == 'get_window_state':
            return dict(elements=[dict(element_index=1, element_token='t', role='AXTextField',label='City',value='' if hidden else value)])
        calls.append(tool)
        if tool == 'type_text': value += k['text'] if hidden else k['text'][:1]
        if tool == 'set_value':
            if hidden: raise RuntimeError('read-only AXValue')
            value = k['value']
        return dict(effect='unverifiable')
    c = control.Control(driver)
    c.typed, c.field = set(), {}
    w, items = c.read(dict(pid=1,window_id=2,app_name='Forms'))
    task = {}
    try: c.act(task,control.command('type 1 "Toronto"'),w,items)
    except RuntimeError as e: task['last']=str(e)
    print(calls,repr(value),task['last']); assert value == 'Toronto' and calls.count('type_text') == 1
run(True)
run(False)
