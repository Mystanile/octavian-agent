"""Run: ~/.octavian/venv/bin/python test_speed3_fields.py. A form that goes on by itself does not get the text twice, and an edit never adds to the old text."""
import signal, subprocess, sys, types
signal.alarm(90)
import control

def run(case):
    generation, row, values, calls = 0, 0, ['', ''], []
    def driver(tool, **k):
        nonlocal generation, row
        if tool == 'get_window_state':
            generation += 1
            return dict(elements=[
                dict(role='AXStaticText', label=['Alice','Bob'][row], element_index=1, element_token=f'{generation}:1'),
                dict(role='AXTextField', label='Amount', value=values[row], element_index=2,
                     frame=dict(x=10,y=50+row*40,w=100,h=25),element_token=f'{generation}:2')])
        if k['element_token'] != f'{generation}:2': raise RuntimeError('stale')
        calls.append(tool)
        if tool == 'set_value':
            if case == 'repeat' and values[row]: raise RuntimeError('replacement refused')
            values[row] = k['value']
        elif tool == 'type_text': values[row] += k['text']
        if case == 'advance': row = 1
        return dict(effect='confirmed')
    c = control.Control(driver)
    c.typed,c.field = set(),{}
    w,items = c.read(dict(pid=1,window_id=2,app_name='Forms'))
    task = {}
    try:
        for _ in range(2 if case=='repeat' else 1):
            c.act(task,control.command('type 2 "25"'),w,items)
    except RuntimeError as error: task['last'] = str(error)
    print(case, values, calls, task['last']); assert values == ['25', '']

run('advance')
run('repeat')
