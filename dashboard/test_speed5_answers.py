"""Run: ~/.octavian/venv/bin/python test_speed5_answers.py. A fresh Claude gets each answer with its question."""
import control, signal, time
signal.alarm(90)
def run(question):
    heard=[]
    class Fake:
        def close(self): pass
        def ask(self,text,shot):
            heard.append(text)
            if len(heard)==1:
                yield f'ask "{question}"'
                raise getattr(control,'Silent',control.Lost)('Claude stopped.')
            yield 'done "Resumed"'
    c=control.Control(lambda *a,**k:dict(windows=[]),Fake)
    c.ask=lambda *args:(True,'No')
    c.task=dict(text='Organize my photos',began=time.time(),window=None)
    c.run(c.task)
    print(c.task['last'],[s for s in heard[-1].splitlines() if 'answered' in s])
    return heard[1:]
a=run('Keep the originals?')
b=run('Delete the originals?')
if a: print('Identical recovery prompts:',a==b)
assert a and a != b
