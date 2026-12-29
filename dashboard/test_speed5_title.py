"""Run: ~/.octavian/venv/bin/python test_speed5_title.py. A form that goes on to a record without a title does not get the same score again."""
import signal, control
signal.alarm(90)
generation, row, scores = 0, 0, ['', '']
def driver(tool, **k):
    global generation, row
    if tool == 'get_window_state':
        generation += 1
        return dict(window_title=['Alice',''][row], elements=[
            dict(role='AXTextField', label='Score', value=scores[row],
                 element_index=1, element_token=f'{generation}:1')])
    if k['element_token'] != f'{generation}:1': raise RuntimeError('stale')
    scores[row] = k['text'] if tool == 'type_text' else k['value']
    row = 1
    return dict(effect='confirmed')
c = control.Control(driver)
c.typed, c.field = set(), {}
w, items = c.read(dict(pid=1,window_id=2,app_name='Grades',title='Alice'))
try: c.act({},control.command('type 1 "85"'),w,items)
except RuntimeError as e: print(e)
print('Alice, untitled:', scores)
assert scores == ['85', '']
