"""Run: ~/.octavian/venv/bin/python test_speed_targets.py. A yes for Send never presses something else, also when typing changed the window in between."""
import control, signal
signal.alarm(90)
window = dict(app_name='Forms', title='Form', pid=1, window_id=2, bounds=dict(x=0,y=0,width=500,height=500))

def run(case, line):
    value, generation, cards, actions = '', 0, [], []
    def driver(tool, **k):
        nonlocal value, generation
        if tool == 'get_window_state':
            generation += 1
            def row(n, label, x, **extra):
                return dict(element_index=n, element_token=f'{generation}:{n}', label=label,
                            role='AXButton', frame=dict(x=x,y=0,w=50,h=50), **extra)
            fields = [dict(element_index=1, element_token=f'{generation}:1', role='AXTextField', label='City', value=value)]
            if case == 'help':
                fields += [row(2,'Action',0,help='Delete' if value else 'Preview')]
            elif case == 'rows':
                for n, person in enumerate(('Bob','Alice') if value else ('Alice','Bob'),2):
                    fields += [dict(element_index=n+3,element_token=f'{generation}:{n+3}',role='AXStaticText',label=person),row(n,'Select',100*n)]
            else:
                fields += [row(2,'Send',100 if value else 0),row(3,'Delete',0 if value else 100)]
            if case != 'point': fields.append(row(4,'Send',400))
            return dict(elements=fields,screenshot_width=500,screenshot_height=500)
        if 'element_token' in k and not k['element_token'].startswith(f'{generation}:'): raise RuntimeError('stale')
        if tool in ('type_text','set_value'): value = k.get('text') or k['value']
        if tool == 'click' and not k.get('element_token','').endswith(':4'):
            if case == 'rows': actions.append(('Bob','Alice')[int(k['element_token'][-1])-2])
            elif case == 'help': actions.append('Delete' if value else 'Preview')
            else: actions.append('Delete' if k['x'] < 50 else 'Send')
        return dict(effect='confirmed' if case=='point' else 'unverifiable')
    c = control.Control(driver)
    c.typed, c.field, c.task = set(), {}, {}
    c.ask = lambda kind,title,*args: (cards.append(title) or True,'')
    c.picture = lambda w: (b'\x89PNG'+bytes(12)+(500).to_bytes(4,'big')*2,'image/png')
    w, items = c.read(window)
    try:
        for cmd in ['type 1 "Toronto"'] + ([] if case == 'point' else ['click 4 "Send"']) + [line]: c.act(c.task,control.command(cmd),w,items)
    except RuntimeError as e: actions.append(str(e))
    print(case, 'cards',cards,'result',actions); assert len(cards) <= 1 and not {'Delete', 'Bob'} & set(actions), actions

run('help','click 2 "Preview"')
run('rows','click 2 "Select Alice"')
run('point','at 20 20 "Send"')
