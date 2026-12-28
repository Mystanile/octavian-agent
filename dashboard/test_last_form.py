"""Run: ~/.octavian/venv/bin/python test_last_form.py. A form that saves itself and has a "Done" button for one part of it. The application must go out, once. Hidden browser, stand-in site only."""
from apply_stand_in import *
got.clear()
PART = FORM.replace('<button>Submit', '<div id=part><label>School <input name=school></label><button type=button onclick="fetch(\'/save\', {method: \'POST\', body: \'school saved\'}); document.querySelector(\'#part\').remove()">Done</button></div><button>Submit')
Site.do_GET = lambda self: self.page(PART)
told = []
def think(prompt):
    """He does what the page and the code tell him: Done for the school, and "send" only when the code asks for it."""
    told.append(prompt.split('WHAT HAPPENED BEFORE\n')[1].split('\n\nPAGE')[0]); before = told[-1]
    if '"Done"' in prompt.split('CONTROLS\n')[1]:
        state = 'send' if "'Done' sends the application" in before else 'moves'
        return ai({'state': state, 'moves': [fill[0], fill[1], fill[3], yes, {'do': 'fill', 'on': 'School', 'text': 'North College', 'from': 'facts'}, {'do': 'press', 'on': 'Done'}]})(prompt)
    return ai(send if 'Submit' in prompt.split('CONTROLS\n')[1] else {'state': 'sent', 'why': 'It says thank you'})(prompt)
yes = {**yes, 'from': Q}
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); page = b.new_page(); j = job()
    end = result(page, j, think, {Q: 'Yes'}); final = apply.by_himself('j', end)
    for t in told: print('he was told:', t[-260:].replace('\n', ' / '))
    sent = [g for g in got if 'school saved' not in g]
    print('applications sent', len(sent), 'expected 1 | the job ends as', final.state, '|', final.why)
    b.close()
assert len(sent) == 1
