"""Run: ~/.octavian/venv/bin/python test_sight_short.py [webkit]
A step that you open in a short chat (one that does not fill his panel yet) stays where it is. Made-up server, like test_sight.py."""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE, HOME = Path(__file__).resolve().parent, 'http://octavian.test/'
items = [{'you': 'why does my build fail'}, {'tool': 'terminal', 'preview': 'npm run build', 'id': 'c1'}, {'him': 'Because ' + 'the linker cannot find it. ' * 20}]
API = {'state': {'items': items, 'run': None}, 'result/c1': {'text': '\n'.join(f'error line {i}' for i in range(60))}}


def answer(route):
    path = re.sub(r'\?.*', '', route.request.url.replace(HOME, ''))
    if path.startswith('api/'): return route.fulfill(json=API.get(path[4:], {}))
    f = HERE / (path or 'index.html')
    if not f.is_file(): return route.fulfill(status=404)
    if not path: return route.fulfill(body=f.read_text().replace('{{token}}', 'x').replace('{{nonce}}', 'n'), content_type='text/html')
    route.fulfill(body=f.read_bytes(), content_type={'.js': 'text/javascript', '.css': 'text/css'}.get(f.suffix, 'text/plain'))


with sync_playwright() as p:
    old = sorted((Path.home() / 'Library/Caches/ms-playwright').glob('webkit-*/pw_run.sh'))
    b = p.webkit.launch(executable_path=str(old[-1])) if 'webkit' in sys.argv and old else p.chromium.launch(channel='chrome')
    page = b.new_context(viewport={'width': 1280, 'height': 820}).new_page(); page.route('**/*', answer)
    page.goto(HOME + '#work'); page.wait_for_selector('#log .steps', state='attached'); page.wait_for_timeout(600); page.evaluate("import('./stage.js').then(m => m.talking(true))"); page.wait_for_timeout(700)
    step = page.locator('#log .steps details summary')
    where = lambda: round(step.bounding_box()['y'] - page.locator('#log').bounding_box()['y'])      # from the top of what you can see
    page.locator('#log .steps > summary').click(); page.wait_for_timeout(400); was = where()
    step.click(); page.wait_for_timeout(800); now = where()
    assert now >= 0, f'the step you opened was {was}px below the top of his panel, and now it is {-now}px above it (scrollTop {page.eval_on_selector("#log", "l => l.scrollTop")})'
    b.close()
print('short sight ok')
