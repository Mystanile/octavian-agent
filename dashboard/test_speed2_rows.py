"""Run: ~/.octavian/venv/bin/python test_speed2_rows.py. When the rows of a list changed places, an old number presses nothing."""
import control, signal
signal.alarm(90)
generation, rows = 0, ['Alice','Bob']
def driver(tool, **k):
    global generation
    if tool == 'get_window_state':
        generation += 1
        elements = []
        for i, name in enumerate(rows):
            elements.extend([dict(role='AXTextField',label='Name',value=name),
                             dict(role='AXButton',label='Select')])
        elements.append(dict(role='AXButton',label='Send'))
        for n,e in enumerate(elements,1):
            e.update(element_index=n,element_token=f'{generation}:{n}')
        return dict(elements=elements)
    if not k['element_token'].startswith(f'{generation}:'): raise RuntimeError('stale')
    n = int(k['element_token'].split(':')[1])
    if n == 5: rows.reverse()
    else: raise SystemExit(f'Selected {rows[n//2-1]}')
    return {}
c = control.Control(driver)
c.task, c.typed, c.field = {}, set(), {}
c.ask = lambda *args: (True,'')
w, items = c.read(dict(pid=1,window_id=2,app_name='Forms'))
try:
    for line in ['click 5 "Send"', 'click 2 "Select Alice"']:
        c.act(c.task,control.command(line),w,items)
except RuntimeError as e: print(e)
