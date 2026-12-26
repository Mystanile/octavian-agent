"""Run: ~/.octavian/venv/bin/python test_sizes.py. Drags the edges in a hidden browser with a made-up server, so nothing real is read. `webkit` as an argument uses the engine of the Mac app, if Playwright has it."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE, HOME = Path(__file__).resolve().parent, 'http://octavian.test/'
KINDS = {'.js': 'text/javascript', '.m4a': 'audio/mp4'}
mails = [{'thread': str(i), 'from': f'Person {i} <p@x.ca>', 'subject': 'Hello', 'line': 'Hello', 'at': '2026-12-26T10:00', 'day': '2026-12-26', 'kind': 'know', 'new': False} for i in range(40)]
API = {'side': {'suite': {}, 'questions': [], 'jobs': [], 'promises': [], 'schedules': [], 'calendar': {'events': [], 'problems': []}}, 'calendar': {'events': [], 'problems': []}, 'notes': {'notes': []}, 'mails': {'mails': mails}, 'state': {'items': [x for i in range(30) for x in ({'you': f'question {i}'}, {'him': f'answer {i} ' + 'words ' * 12})], 'run': None}, 'say': {'id': 'run_' + 'a' * 32}, 'thread/30': {'mine': 'me@x.ca', 'mails': [{'from': 'P <p@x.ca>', 'text': 'The body. ' * 60, 'at': '2026-12-26T10:00', 'files': [], 'answer': 'p@x.ca', 'message': 'm', 'refs': ''}]}, 'health': {'checks': []}, 'usage': {'days': [], 'source': []}, 'herald': {'on': False, 'from': 9, 'to': 21}}


def answer(route):
    path = re.sub(r'\?.*', '', route.request.url.replace(HOME, ''))
    if path.startswith('api/'): return route.fulfill(json=API.get(path[4:], {}))
    f = HERE / (path or 'index.html')
    if not f.is_file(): return route.fulfill(status=404)
    if not path: return route.fulfill(body=f.read_text().replace('{{token}}', 'x').replace('{{nonce}}', 'n'), content_type='text/html')
    route.fulfill(body=f.read_bytes(), content_type=KINDS.get(f.suffix, 'text/plain'))


with sync_playwright() as p:
    old = sorted((Path.home() / 'Library/Caches/ms-playwright').glob('webkit-*/pw_run.sh'))      # the Mac app is WebKit too
    b = p.webkit.launch(executable_path=str(old[-1])) if 'webkit' in sys.argv and old else p.chromium.launch(channel='chrome')
    page = b.new_context(viewport={'width': 1280, 'height': 820}).new_page(); page.route('**/*', answer); wrong = []
    page.on('pageerror', lambda e: wrong.append(str(e)))
    size = lambda s: page.eval_on_selector(s, 'e => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }')
    shown = lambda s: page.locator(s).is_visible()
    def drag(s, dx, dy=0):
        r = size(s); x, y = r['x'] + min(4, r['w'] / 2), r['y'] + min(r['h'] / 2, 300 if r['h'] > 20 else 4)
        page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + dx / 2, y + dy / 2); page.mouse.move(x + dx, y + dy); page.mouse.up()
    def fresh(at): page.goto('about:blank'); page.goto(HOME + at); page.wait_for_selector('#main h1' if at else '#main .card')
    near = lambda a, b_: abs(a - b_) < 2

    # his panel: wider, narrower, kept after a restart, back to usual, and never so wide that your work is gone
    fresh('#work'); assert near(size('footer')['w'], 350) and near(size('#main')['w'], 930), 'the usual size did not change'
    drag('.edge.his', -100); assert near(size('footer')['w'], 450) and near(size('#main')['w'], 830) and near(size('#orb')['w'], 450)
    fresh('#work'); assert near(size('footer')['w'], 450), 'he forgot the size'
    drag('.edge.his', -2000); assert near(size('footer')['w'], 860); drag('.edge.his', 60); assert near(size('footer')['w'], 800), 'the edge follows at once after pulling too far'
    page.locator('.edge.his').dblclick(position={'x': 3, 'y': 400}); assert near(size('footer')['w'], 350)
    page.focus('.edge.his'); page.keyboard.press('ArrowLeft'); assert near(size('footer')['w'], 374) and page.get_attribute('.edge.his', 'aria-valuenow') == '374'

    # away, by the button or by the edge, also after a restart, and he comes back at the same size
    page.click('#him'); assert not shown('#orb') and not shown('#form') and not shown('.edge.his') and near(size('#main')['w'], 1280) and page.get_attribute('#him', 'aria-label') == 'Show Octavian'
    fresh('#work'); assert not shown('#form') and near(size('#main')['w'], 1280)
    page.click('#him'); assert shown('#form') and near(size('footer')['w'], 374)
    drag('.edge.his', 330); assert not shown('#form'); page.click('#him'); assert near(size('footer')['w'], 374)

    # put away, he still asks, listens and tells you what went wrong, and he comes back when you talk to him
    page.click('#him'); page.evaluate("document.querySelector('#ask').hidden = false"); assert shown('#ask') and shown('#yes') and shown('#form')
    page.evaluate("document.querySelector('#ask').hidden = true; document.querySelector('#note').textContent = 'Not saved.'"); assert not shown('#form') and shown('#note') and size('#note')['y'] > 700
    page.evaluate("document.querySelector('#note').textContent = ''; document.querySelector('#talk').setAttribute('aria-pressed', true)"); assert shown('#form')
    page.evaluate("document.querySelector('#talk').setAttribute('aria-pressed', false)"); assert not shown('#form')
    page.evaluate("import('./size.js').then(m => m.callHim())"); assert shown('#form')

    # the orb and the chat below it
    drag('.edge.orb', 0, 100); assert near(size('#orb')['h'], 306) and near(size('footer')['y'], 362); drag('.edge.orb', 0, -900); assert near(size('#orb')['h'], 90)

    # home: he is always there, and what needs you can be wider
    page.click('#him'); fresh(''); assert shown('#form') and not shown('#him') and not shown('.edge.his') and near(size('#main')['w'], 360)
    drag('.edge.list', -120); assert near(size('#main')['w'], 480) and near(size('footer')['w'], 800); fresh('#mail'); page.click('#him')

    # a list and what you opened from it
    was = size('.panes > :first-child')['w']; drag('.edge.split', 80); assert near(size('.panes > :first-child')['w'], was + 80), (was, size('.panes > :first-child'))
    drag('.edge.split', 2000); assert size('.panes > :last-child')['w'] > 250; fresh('#notes'); assert size('.panes > :last-child')['w'] > 250
    drag('.edge.his', -2000); assert not shown('.edge.split'), 'too narrow for two, so they stand under each other'

    # what a second reader found. Each of these was wrong once
    page.evaluate('localStorage.clear()'); fresh('#mail'); page.click('#him')
    for width in (1280, 1000):       # he stays away while you drag another edge
        page.set_viewport_size({'width': width, 'height': 820}); r = size('.edge.split'); page.mouse.move(r['x'] + 4, r['y'] + 200); page.mouse.down(); page.mouse.move(r['x'] + 9, r['y'] + 200); assert not shown('#form') and shown('.edge.split') and near(size('#main')['w'], width); page.mouse.up()
    page.evaluate("document.querySelector('#wake').setAttribute('aria-pressed', true)"); assert shown('#wake') and not shown('#form') and not shown('#new'), 'you can always see that the microphone is on'
    page.evaluate("document.querySelector('#wake').setAttribute('aria-pressed', false)"); assert not shown('#wake'); page.evaluate('localStorage.clear()')
    page.set_viewport_size({'width': 1160, 'height': 820}); fresh('#mail'); page.wait_for_selector('.mail'); assert shown('.edge.split') and size('.panes > :last-child')['x'] > size('.panes > :first-child')['x'], 'two columns in a middle window'
    page.set_viewport_size({'width': 1280, 'height': 820}); fresh('#notes'); assert page.eval_on_selector('#main', 'e => e.scrollHeight <= e.clientHeight'), 'an empty screen does not scroll'
    page.set_viewport_size({'width': 1600, 'height': 820}); fresh('#work'); drag('.edge.his', -450); page.set_viewport_size({'width': 1000, 'height': 820}); drag('.edge.his', 0); page.set_viewport_size({'width': 1600, 'height': 820}); assert near(size('footer')['w'], 800), 'a click is no new size'
    page.set_viewport_size({'width': 1280, 'height': 820}); drag('.edge.his', -2000); page.click('#gear'); page.wait_for_selector('#main .set'); assert page.eval_on_selector('#main', 'e => e.scrollWidth <= e.clientWidth'), 'Settings fits'
    page.evaluate('localStorage.clear()'); fresh('#work'); page.click('#him'); fresh(''); page.evaluate("import('./size.js').then(m => m.callHim())"); fresh('#work'); assert not shown('#form'), 'talking to him at home changes nothing here'; page.click('#him')

    # and in the second round
    newest = lambda: page.eval_on_selector('#log', 'l => l.scrollHeight - l.clientHeight - l.scrollTop < 2')
    def opened(width):
        page.set_viewport_size({'width': width, 'height': 820}); fresh('#mail'); m = page.locator('.mail').nth(30); m.wait_for(); m.scroll_into_view_if_needed(); m.click(); page.wait_for_selector('.view .card'); return size('.view .card')
    r = opened(800); assert r['w'] > 250 and 0 < r['y'] < 820, r
    page.evaluate("localStorage.setItem('sizes', '{\"his\": 500}')"); r = opened(1280); assert r['w'] > 250 and 0 < r['y'] < 820, ('it opened out of sight', r)
    page.evaluate('localStorage.clear()'); fresh('#work'); page.click('#him'); fresh('#work'); page.wait_for_selector('#log .him', state='attached'); page.wait_for_timeout(200); page.click('#him'); page.wait_for_timeout(100); assert newest(), 'after a restart he comes back with the oldest message'
    page.click('#him'); page.keyboard.press('Meta+k'); page.fill('#query', 'what is next, and what must I bring to the physics lab tomorrow morning before class starts'); page.click('#found >> text=Ask him'); page.wait_for_selector('#form'); page.wait_for_timeout(300); assert newest(), 'you asked, and what follows is out of sight'

    # a small window has no edges, and a broken memory is no problem
    page.set_viewport_size({'width': 700, 'height': 800}); assert not page.locator('.edge:visible').count() and not shown('#him') and shown('#form')
    page.set_viewport_size({'width': 1280, 'height': 820}); page.evaluate("localStorage.setItem('sizes', '{\"his\": \"x\", \"orb\": -5, \"alone\": 0')"); fresh('#work'); assert near(size('footer')['w'], 350)
    page.evaluate("localStorage.setItem('sizes', '{\"his\": \"x\", \"orb\": -5, \"list\": null}')"); fresh('#work'); assert near(size('footer')['w'], 350) and near(size('#orb')['h'], 206)
    assert not wrong, wrong
    if 'look' in sys.argv:
        page.screenshot(path=sys.argv[-1] + '/shown.png'); page.click('#him'); page.screenshot(path=sys.argv[-1] + '/away.png'); fresh('#mail'); page.click('#him'); page.screenshot(path=sys.argv[-1] + '/mail.png'); fresh(''); page.screenshot(path=sys.argv[-1] + '/home.png')
    b.close()
print('sizes ok')
