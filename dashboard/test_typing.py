"""Run: ~/.octavian/venv/bin/python test_typing.py. Typing takes the quick way, and falls back when the text does not arrive. One question for one press, with what is in the fields now."""
import time
import control
window = dict(app_name='Forms', title='Form', pid=1, window_id=2, layer=0, is_on_screen=True, z_index=1, bounds=dict(x=0, y=0, width=500, height=500))
def run(effect, arrives, lines):
    """effect: what the driver says about the quick way. arrives: does the text get there that way?"""
    did, look, box = [], [0], {'City': '', 'Text': ''}
    def listed():
        look[0] += 1; at = lambda n: f's{look[0]}:{n}'
        return [dict(element_index=n, element_token=at(n), role='AXTextField', label=l, value=box[l]) for n, l in ((1, 'City'), (2, 'Text'))] + [dict(element_index=n, element_token=at(n), role='AXButton', label=l, actions=['AXPress']) for n, l in ((3, 'Send'), (4, 'Bold'))]
    def driver(tool, **k):
        if tool == 'get_window_state': return dict(window_title='Form', elements=listed())
        if t := k.get('element_token'):
            if t.split(':')[0] != f's{look[0]}': raise RuntimeError('element_token is stale')
            did.append((tool, int(t.split(':')[1])))
        if tool == 'set_value': box[('City', 'Text')[int(t[-1]) - 1]] = k['value']
        if tool == 'type_text' and arrives: box[('City', 'Text')[int(t[-1]) - 1]] += k['text']
        return dict(windows=[window], effect=effect)
    class Head:
        def ask(self, *_): yield from lines if not did else ['done "ok"']
        def close(self): pass
    c, asked = control.Control(driver, Head), []; c.do(dict(do='start', text='x')); end = time.time() + 10
    while c.task['on'] and time.time() < end:
        if q := c.question: asked.append(q); c.do(dict(do='answer', id=q['id'], yes=True))
        time.sleep(.01)
    assert not c.task['on'] and c.task['last'] == 'ok', c.task; return did, box, asked
two = ['type 1 "Toronto"', 'type 2 "Hello"']
did, box, _ = run('confirmed', True, two); assert did == [('type_text', 1), ('type_text', 2)] and box == {'City': 'Toronto', 'Text': 'Hello'}, (did, box)
did, box, _ = run('unverifiable', True, two); assert did == [('type_text', 1), ('type_text', 2)] and box == {'City': 'Toronto', 'Text': 'Hello'}, (did, box)
did, box, _ = run('unverifiable', False, two); assert did == [('type_text', 1), ('set_value', 1), ('type_text', 2), ('set_value', 2)] and box == {'City': 'Toronto', 'Text': 'Hello'}, (did, box)
did, box, _ = run('confirmed', True, ['type 1 "Toronto"', 'type 1 "Ottawa"']); assert did == [('type_text', 1), ('set_value', 1)] and box['City'] == 'Ottawa', (did, box)
did, box, asked = run('confirmed', True, [*two, 'click 3 "Send it"', 'click 4 "Make it bold"'])
assert len(asked) == 1 and 'City: Toronto' in asked[0]['text'] and 'Text: Hello' in asked[0]['text'], asked
assert did[-1] == ('click', 3), did      # after an answer he looks again before the next step
print('typing ok')
