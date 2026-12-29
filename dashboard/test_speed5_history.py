"""Run: ~/.octavian/venv/bin/python test_speed5_history.py. A fresh Claude knows of a no, however long ago it was."""
import signal, time, control
signal.alarm(90)
generation, checked, heard = 0, set(), []
def driver(tool, **k):
    global generation
    if tool == 'list_windows':
        return dict(windows=[dict(pid=1, window_id=2, title='Archive', app_name='Photos',
                     layer=0, is_on_screen=True, bounds=dict(width=900,height=700))])
    if tool == 'get_window_state':
        generation += 1
        return dict(elements=[dict(role='AXCheckBox' if i else 'AXButton',
            label=f'Photo {i}' if i else 'Delete originals', selected=i in checked,
            element_index=i+1, element_token=f'{generation}:{i}') for i in range(61)])
    g,i = map(int,k['element_token'].split(':'))
    if g != generation: raise RuntimeError('stale')
    assert tool == 'click' and i
    checked.add(i)
class Fake:
    def close(self): pass
    def ask(self,text,shot):
        heard.append(text)
        if len(heard)==1: yield 'click 1 "Delete originals"'
        elif len(heard)==2:
            assert 'Keep originals' in text
            for i in range(2,62): yield f'click {i}'
            raise getattr(control,'Silent',control.Lost)('Claude stopped.')
        else: yield 'done "Resumed"'
c=control.Control(driver,Fake)
c.ask=lambda *args:(False,'Keep originals')
c.task=dict(text='Prepare this album for export and delete originals',began=time.time(),window=None)
c.run(c.task)
print(c.task['last'], 'checked',len(checked),'last prompt has refusal:', 'Keep originals' in heard[-1])
assert 'Keep originals' in heard[-1]
