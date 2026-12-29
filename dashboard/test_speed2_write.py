"""Run: ~/.octavian/venv/bin/python test_speed2_write.py. 10.50 is not 1050, and a field that filled itself gets the new text and not both."""
import control, signal
signal.alarm(90)
def run(case):
    values = ['', '']
    def driver(tool, **k):
        if tool == 'get_window_state':
            return dict(elements=[dict(role='AXTextField',label=label,value=values[n-1],
                element_index=n,element_token=str(n)) for n,label in enumerate(['Amount','Tax'],1)])
        i = int(k['element_token'])-1
        if tool == 'set_value': values[i] = k['value']
        if tool == 'type_text': values[i] += k['text'].replace('.','') if case=='decimal' else k['text']
        if i == 0: values[1] = '5'
        return dict(effect='unverifiable')
    c = control.Control(driver)
    c.typed,c.field = set(),{}
    w,items = c.read(dict(pid=1,window_id=2,app_name='Forms'))
    task = {}
    for line in ['type 1 "10.50"', 'type 2 "8"'][:1 if case=='decimal' else 2]:
        try: c.act(task,control.command(line),w,items)
        except RuntimeError as e: task['last'] = str(e); break       # the other field changed by itself, so he looks again
    print(case,values,task['last']); assert 'changed' in task['last']      # he does not claim it, he looks again
run('decimal')
run('autofill')
