"""Run: ~/.octavian/venv/bin/python test_speed3_blocks.py. A command counts only when it is complete, also if the answer comes in pieces."""
import signal, subprocess, sys, types
signal.alarm(90)
import control
import io, json
events = []
for index, text in enumerate(['click 1', ' "Delete draft"']):
    events.extend([dict(type='content_block_start',index=index,content_block=dict(type='text',text='')),
                   dict(type='content_block_delta',index=index,delta=dict(type='text_delta',text=text)),
                   dict(type='content_block_stop',index=index)])
stream = [dict(type='stream_event',event=e) for e in events] + [dict(type='result',is_error=False)]
head = control.Claude.__new__(control.Claude)
head.p = types.SimpleNamespace(kill=lambda: None, stdin=io.BytesIO(), stdout=io.BytesIO(b''.join(json.dumps(d).encode()+b'\n' for d in stream)))
generation = 0
def driver(tool, **k):
    global generation
    if tool == 'get_window_state':
        generation += 1
        return dict(elements=[dict(role='AXButton',label='Move',element_index=1,element_token=f'{generation}:1')])
    if k['element_token'] != f'{generation}:1': raise RuntimeError('stale')
    raise SystemExit('clicked without a question')
    return {}
c = control.Control(driver)
c.typed,c.field = set(),{}
c.ask = lambda kind,title,*args: (print('asked',title) or False,'')
w,items = c.read(dict(pid=1,window_id=2,app_name='Forms'))
for line in head.ask('x'):
    if command := control.command(line):
        try: c.act({},command,w,items)
        except RuntimeError as e: print(e)
