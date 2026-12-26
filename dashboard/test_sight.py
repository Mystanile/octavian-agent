"""Run: ~/.octavian/venv/bin/python test_sight.py [CASE] [webkit]. CASE is drag, narrow, hidden, restart, home, older, asked, step or calendar; without one, all.
The newest answer stays in sight while his panel changes. Made-up server, like test_sizes.py."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE, HOME, RUN = Path(__file__).resolve().parent, 'http://octavian.test/', 'run_' + 'a' * 32
items = [x for i in range(30) for x in ({'you': f'question {i}'}, {'him': f'answer {i} ' + 'words ' * 12})]
items.insert(len(items) - 2, {'tool': 'terminal', 'preview': '\n'.join(f'line {i}' for i in range(60)), 'id': 'c1'})
API = {'calendar': {'events': [], 'problems': []}, 'side': {'suite': {}, 'questions': [], 'jobs': [], 'promises': [], 'schedules': [], 'calendar': {'events': [], 'problems': []}}, 'state': {'items': items, 'run': None}, 'say': {'run': RUN}}
feed, seq, CASES = [], [0], ('drag', 'narrow', 'hidden', 'restart', 'home', 'older', 'asked', 'step', 'calendar')


def event(name, **more): seq[0] += 1; feed.append('data: ' + json.dumps({'seq': seq[0], 'event': name, **more}) + '\n')


def answer(route):
    path = re.sub(r'\?.*', '', route.request.url.replace(HOME, ''))
    if path.startswith('api/events/'): body = ''.join(feed); feed.clear(); return route.fulfill(body=body, content_type='text/event-stream')
    if path.startswith('api/'): return route.fulfill(json=API.get(path[4:], {}))
    f = HERE / (path or 'index.html')
    if not f.is_file(): return route.fulfill(status=404)
    if not path: return route.fulfill(body=f.read_text().replace('{{token}}', 'x').replace('{{nonce}}', 'n'), content_type='text/html')
    route.fulfill(body=f.read_bytes(), content_type='text/javascript' if f.suffix == '.js' else 'text/plain')


def check(p, case):
    feed.clear(); seq[0] = 0
    old = sorted((Path.home() / 'Library/Caches/ms-playwright').glob('webkit-*/pw_run.sh'))
    b = p.webkit.launch(executable_path=str(old[-1])) if 'webkit' in sys.argv and old else p.chromium.launch(channel='chrome', **{'ignore_default_args': ['--hide-scrollbars']} if case == 'calendar' else {})
    page = b.new_context(viewport={'width': 1280, 'height': 820}).new_page(); page.route('**/*', answer)
    gap = lambda: page.eval_on_selector('#log', 'l => Math.round(l.scrollHeight - l.clientHeight - l.scrollTop)')
    def fresh():
        page.goto('about:blank'); page.goto(HOME + '#work'); page.wait_for_selector('#log .him', state='attached'); page.wait_for_timeout(600)
    def ask(): page.fill('#text', 'explain it'); page.press('#text', 'Enter'); page.wait_for_timeout(400); more('Start of the answer. ')
    def more(text): event('message.delta', delta=text * 10); page.wait_for_timeout(2000)
    def question(): event('approval.request', prompt_id='p', execution_generation=1, command='rm -rf build'); page.wait_for_selector('#ask', state='visible')
    def drag(s, dx, dy=0):
        r = page.locator(s).bounding_box(); x, y = r['x'] + 4, r['y'] + min(r['height'] / 2, 300 if r['height'] > 20 else 4)
        page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + dx, y + dy, steps=3); page.mouse.up()
    fresh()

    if case in ('drag', 'narrow'):      # you resize while he answers
        ask(); assert gap() < 2
        drag('.edge.orb', 0, 150) if case == 'drag' else drag('.edge.his', 90); page.wait_for_timeout(300); was = gap(); more('\n\nThe end of the answer. ')
        assert gap() < 2, f'out of sight by {was}px after the drag, and by {gap()}px after he wrote more'
    elif case == 'hidden':              # you put him away while he answers, then he needs a yes
        ask(); page.click('#him'); more('\n\nWhy I need this. '); question(); page.wait_for_timeout(300)
        assert gap() < 2, f'the question shows, but the text before it ends {gap()}px below what you see'
    elif case == 'restart':             # he was put away, you open the app again, then hold Space (or he asks)
        page.click('#him'); fresh(); page.evaluate("document.querySelector('#talk').setAttribute('aria-pressed', true)"); page.wait_for_timeout(300)
        top = page.eval_on_selector('#log', 'l => l.scrollTop'); assert page.locator('#form').is_visible() and gap() < 2, f'he comes back at scrollTop {top}, {gap()}px above the newest answer'
    elif case == 'home':                # small orb, then Home
        drag('.edge.orb', 0, -300); page.eval_on_selector('#log', 'l => l.scrollTop = l.scrollHeight'); page.click('#nav [data-to=home]'); page.wait_for_timeout(1500)
        assert gap() < 2, f'on Home the newest answer is out of sight by {gap()}px'
    elif case == 'older':               # you read something older: it stays where it is
        page.eval_on_selector('#log', 'l => l.scrollTop = 300'); page.wait_for_timeout(200); drag('.edge.orb', 0, 150); page.wait_for_timeout(300)
        top = page.eval_on_selector('#log', 'l => l.scrollTop'); assert abs(top - 300) < 2, f'it jumped from 300 to {top}'
    elif case == 'asked':               # you read something older, put him away, and ask him from the search box
        page.eval_on_selector('#log', 'l => l.scrollTop = 300'); page.wait_for_timeout(200); page.click('#him'); page.keyboard.press('Meta+k'); page.fill('#query', 'what must I bring to the physics lab tomorrow morning'); page.click('#found >> text=Ask him'); page.wait_for_timeout(600); more('The answer. ')
        assert gap() < 2, f'you asked, and the newest words are {gap()}px below what you see'
    elif case == 'step':                # you open a step to read it, and then the window changes size
        page.locator('#log .steps > summary').click(); page.locator('#log .steps details summary').click(); page.wait_for_timeout(400); was = page.eval_on_selector('#log', 'l => l.scrollTop'); page.set_viewport_size({'width': 1280, 'height': 760}); page.wait_for_timeout(400)
        top = page.eval_on_selector('#log', 'l => l.scrollTop'); assert abs(top - was) < 2, f'you were reading at {was}, and it moved you to {top}'
    elif case == 'calendar':            # scrollbars that take room, at the width where the week becomes a list
        asked = []; page.on('request', lambda r: r.url.endswith('api/calendar') and asked.append(1)); page.set_viewport_size({'width': 1100, 'height': 1200}); page.goto(HOME + '#calendar'); page.wait_for_timeout(1000); page.set_viewport_size({'width': 1025, 'height': 1200}); page.wait_for_timeout(700); was = len(asked); page.wait_for_timeout(700)
        assert len(asked) - was < 3, f'nothing changes, and the calendar was read {len(asked) - was} times'
    b.close()


with sync_playwright() as p:
    for case in [a for a in sys.argv[1:] if a in CASES] or CASES: check(p, case)
print('sight ok')
