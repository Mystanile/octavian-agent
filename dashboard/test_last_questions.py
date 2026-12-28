"""Run: ~/.octavian/venv/bin/python test_last_questions.py. Harmless steps go without a question, and a spoken yes is not a no."""
import time
from control import Control, No, rule
def may(name, label, role, purpose, app, title='x'):
    try: return rule((name, ''), dict(role=role, label=label), dict(app_name=app, title=title), purpose)
    except No as e: return f'NO {e}'
wrong = []
def check(case, got, want=''):
    print(case, '|', repr(got), 'expected', repr(want))
    if got != want: wrong.append(case)
check('open the file Lab report 3.docx', may('double', 'Lab report 3.docx', 'AXTextField', 'Open the lab report', 'Finder'))
check('open a job posting', may('click', 'Firmware Intern, Acme', 'AXLink', 'Open the first job posting', 'Safari'))
check('open a blog post', may('click', 'How I built it', 'AXLink', 'Open the blog post', 'Safari'))
check('a page about localhost', may('click', 'Show more', 'AXButton', 'Show the answers', 'Google Chrome', 'localhost refused to connect - Stack Overflow'))

window = dict(app_name='Mailer', title='New message', pid=1, window_id=2, layer=0, is_on_screen=True, z_index=1, bounds=dict(x=0, y=0, width=500, height=500)); did, heard = [], []
def driver(tool, **k):
    if tool == 'click': did.append(tool)
    return dict(windows=[window], elements=[dict(element_index=1, element_token='1', role='AXButton', label='Send', actions=['AXPress'])])
class Head:
    def ask(self, text, *_): heard.append(text); yield 'click 1 "Send it to Sam"' if len(heard) == 1 else 'done "ok"'
    def close(self): pass
c = Control(driver, Head); c.do(dict(do='start', text='Send it')); end = time.time() + 5
while not c.question and time.time() < end: time.sleep(.02)
c.do(dict(do='start', text='Yes.')); time.sleep(.3)      # bar.js sends spoken words this way
check('a spoken yes leaves the question open', (bool(c.question), did), (True, []))
if c.question: c.do(dict(do='answer', id=c.question['id'], yes=True))
c.thread.join(5); check('and a press does it', did, ['click'])
assert not wrong, wrong
