"""Run: ~/.octavian/venv/bin/python test_sight.py [CASE] [webkit]. CASE is resize, closed, opened, older, asked, step or calendar; without one, all.
The newest answer stays in sight in the conversation. Made-up server, like test_page.py."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE, HOME, RUN = Path(__file__).resolve().parent, 'http://octavian.test/', 'run_' + 'a' * 32
items = [x for i in range(30) for x in ({'you': f'question {i}'}, {'him': f'answer {i} ' + 'words ' * 12})]
items.insert(len(items) - 2, {'tool': 'terminal', 'preview': '\n'.join(f'line {i}' for i in range(60)), 'id': 'c1'})
API = {'calendar': {'events': [], 'problems': []}, 'side': {'suite': {}, 'questions': [], 'jobs': [], 'promises': [], 'schedules': [], 'calendar': {'events': [], 'problems': []}}, 'state': {'items': items, 'run': None}, 'say': {'run': RUN}}
feed, seq, CASES = [], [0], ('resize', 'closed', 'opened', 'older', 'asked', 'step', 'calendar')


def event(name, **more): seq[0] += 1; feed.append('data: ' + json.dumps({'seq': seq[0], 'event': name, **more}) + '\n')


def answer(route):
    path = re.sub(r'\?.*', '', route.request.url.replace(HOME, ''))
    if path.startswith('api/events/'): body = ''.join(feed); feed.clear(); return route.fulfill(body=body, content_type='text/event-stream')
    if path.startswith('api/'): return route.fulfill(json=API.get(path[4:], {}))
    f = HERE / (path or 'index.html')
    if not f.is_file(): return route.fulfill(status=404)
    if not path: return route.fulfill(body=f.read_text().replace('{{token}}', 'x').replace('{{nonce}}', 'n'), content_type='text/html')
    route.fulfill(body=f.read_bytes(), content_type={'.js': 'text/javascript', '.css': 'text/css'}.get(f.suffix, 'text/plain'))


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
    def height(h): page.set_viewport_size({'width': 1280, 'height': h}); page.wait_for_timeout(400)
    def closed(): page.click('#close'); page.wait_for_timeout(700); assert not talks()
    def talk(): page.evaluate("import('./stage.js').then(m => m.talking(true))"); page.wait_for_timeout(700)
    talks = lambda: page.evaluate("document.body.classList.contains('talk')")
    fresh()

    if case == 'resize':                # the window gets smaller while he answers
        ask(); assert gap() < 2; height(600); was = gap(); more('\n\nThe end of the answer. ')
        assert gap() < 2, f'out of sight by {was}px after the resize, and by {gap()}px after he wrote more'
    elif case == 'closed':              # you close the conversation while he answers, then he needs a yes
        ask(); closed(); more('\n\nWhy I need this. '); question(); page.wait_for_timeout(700)
        assert talks() and gap() < 2, f'the question shows, but the text before it ends {gap()}px below what you see'
        assert page.locator('#yes').is_visible() and page.locator('#no').is_visible() and 'rm -rf build' in page.inner_text('#ask')
    elif case == 'opened':              # you open the conversation after a restart
        talk(); assert gap() < 2, f'he comes back {gap()}px above the newest answer'
    elif case == 'older':               # you read something older: it stays where it is
        talk(); page.eval_on_selector('#log', 'l => l.scrollTop = 300'); page.wait_for_timeout(200); height(760)
        top = page.eval_on_selector('#log', 'l => l.scrollTop'); assert abs(top - 300) < 2, f'it jumped from 300 to {top}'
    elif case == 'asked':               # you read something older, close it, and ask him from the search box
        talk(); page.eval_on_selector('#log', 'l => l.scrollTop = 300'); page.wait_for_timeout(200); closed(); page.keyboard.press('Meta+k'); page.fill('#query', 'what must I bring to the physics lab tomorrow morning'); page.click('#found >> text=Ask him'); page.wait_for_timeout(700); more('The answer. ')
        assert talks() and gap() < 2, f'you asked, and the newest words are {gap()}px below what you see'
    elif case == 'step':                # you open a step to read it, and then the window changes size
        talk(); page.locator('#log .steps > summary').click(); page.locator('#log .steps details summary').click(); page.wait_for_timeout(400); was = page.eval_on_selector('#log', 'l => l.scrollTop'); height(760)
        top = page.eval_on_selector('#log', 'l => l.scrollTop'); assert abs(top - was) < 2, f'you were reading at {was}, and it moved you to {top}'
    elif case == 'calendar':            # scrollbars that take room, at the width where the week becomes a list
        asked = []; page.on('request', lambda r: r.url.endswith('api/calendar') and asked.append(1)); page.set_viewport_size({'width': 1100, 'height': 1200}); page.goto(HOME + '#today'); page.wait_for_timeout(1000); page.set_viewport_size({'width': 1025, 'height': 1200}); page.wait_for_timeout(700); was = len(asked); page.wait_for_timeout(700)
        assert len(asked) - was < 3, f'nothing changes, and the calendar was read {len(asked) - was} times'
    b.close()


with sync_playwright() as p:
    for case in [a for a in sys.argv[1:] if a in CASES] or CASES: check(p, case)
print('sight ok')
