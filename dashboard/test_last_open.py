"""Run: ~/.octavian/venv/bin/python test_last_open.py. "Open resume.pdf" means a file, not the website https://resume.pdf. Nothing is opened."""
from types import SimpleNamespace
from unittest.mock import patch
import control
window = dict(app_name='Finder', title='Documents', pid=1, window_id=2, layer=0, is_on_screen=True, z_index=1, bounds=dict(x=0, y=0, width=500, height=500))
class Head:
    def ask(self, *_): yield 'done "He asked Claude."'
    def close(self): pass
wrong = []
for task in ('Open resume.pdf', 'Open main.py', 'open notes.md', 'Open example.com'):
    c = control.Control(lambda tool, **k: dict(windows=[window], elements=[]), Head)
    with patch('control.subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
        c.do(dict(do='start', text=task)); c.thread.join(10)
    opened = [a.args[0][1:] for a in run.call_args_list]; file = 'example' not in task
    print(repr(task), 'opened', opened, 'and said', repr(c.show()['last']), 'expected', 'no website' if file else 'the website')
    if any('://' in x for o in opened for x in o) == file: wrong.append(task)
assert not wrong, wrong
