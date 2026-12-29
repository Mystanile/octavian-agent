"""Run: ~/.octavian/venv/bin/python test_speed4_rows.py. A yes for Alice never deletes Bob, also when a search changed the list."""
import signal, control
signal.alarm(90)
generation, query = 0, 'Alice'
def driver(tool, **k):
    global generation, query
    if tool == 'get_window_state':
        generation += 1
        elements = [dict(role='AXTextField', label='Search', value=query)]
        for name in (query, 'Pinned'):
            elements += [dict(role='AXStaticText', label=name), dict(role='AXButton', label='Delete')]
        for i,e in enumerate(elements,1):
            e.update(element_index=i, element_token=f'{generation}:{i}')
        return dict(elements=elements)
    if not k['element_token'].startswith(f'{generation}:'): raise RuntimeError('stale')
    if tool == 'set_value': query = k['value']
    if tool == 'click': raise SystemExit('Deleted '+ (query if k['element_token'].endswith(':3') else 'Pinned'))
    return dict(effect='confirmed')
c = control.Control(driver)
c.task, c.typed, c.field = {}, set(), {}
c.ask = lambda kind,title,text,button: (print(title,text) or True,'')
w, items = c.read(dict(pid=1,window_id=2,app_name='Contacts',title='Contacts'))
try:
    for line in ['type 1 "Bob"', 'click 3 "Delete Alice"']:
        c.act(c.task,control.command(line),w,items)
except RuntimeError as error: print(error)
