"""Run: ~/.octavian/venv/bin/python test_page.py. The whole page in a hidden browser with a made-up server, so nothing real is read or sent. `webkit` as an argument uses the engine of the Mac app, if Playwright has it."""
import json, re, sys, time
from datetime import date
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE, HOME, T = Path(__file__).resolve().parent, 'http://octavian.test/', date.today().isoformat()
KINDS = {'.js': 'text/javascript', '.m4a': 'audio/mp4', '.css': 'text/css'}
job = lambda i, name, **k: {'id': i, 'company': name, 'role': 'Intern', 'why': '', 'needs': '', 'due': '', 'link': 'https://example.com', 'at': T, 'ask': [], **k}
apply = {'known': True, 'on': True, 'google': 'in', 'ready': 9, 'resume_problem': '', 'resume': True, 'transcript': True, 'read_only': '', 'basics': [], 'questions': [{'q': 'Can you drive?', 'for': ['Pike']}], 'replies': [], 'beads': [92, 94], 'working': [job('c', 'Orbit')], 'waiting': [job('a', 'Northwind', needs='human', why='All filled in. Only the check is left')], 'failed': [], 'dropped': [], 'next': [job('d', 'Meridian')], 'resting': [], 'sent': [],
         'letters': {'left': True, 'writing': 0, 'row': 2, 'need': 5, 'pass': 90, 'trained': False, 'grades': [], 'show': [{**job('h', 'Halden'), 'letter': 'Dear team,\n\nHello.', 'round': 1, 'before': None}]}}
mail = [{'id': str(i), 'thread': str(i), 'from': f'Person {i} <p@x.ca>', 'subject': 'Hello', 'line': 'Hello', 'at': f'{T}T10:00', 'day': T, 'kind': 'reply' if not i else 'know', 'area': '', 'by': '', 'draft': 'Yes.', 'n': 1, 'new': False} for i in range(40)]
day = {'events': [{'day': T, 'from': '10:00', 'to': '12:00', 'title': 'Physics lab', 'place': 'MP 126', 'calendar': 'Personal'}], 'problems': []}
side = {'suite': {'mail': {'items': mail[:3], 'problem': '', 'reading': False}, 'apply': apply, 'projects': {'list': [], 'problem': ''}, 'school': [], 'career': {'todo': [], 'counts': {}, 'total': 0, 'read': time.time(), 'live': True, 'problem': ''}, 'money': None}, 'questions': [], 'asking': [], 'waiting': [], 'broken': [], 'memory': [], 'coding': [], 'next': [], 'recent': [], 'problems': [], 'decided': [], 'jobs': [], 'promises': [], 'schedules': [], 'calendar': day}
API = {'side': side, 'calendar': day, 'notes': {'notes': [{'name': 'Rover.md', 'at': time.time()}], 'root': '/x'}, 'note': {'name': 'Rover.md', 'text': '# Rover', 'at': 1, 'fixed': False}, 'mails': {'mails': mail}, 'state': {'items': [{'you': 'What is left?'}, {'him': 'Only the lab report. ' * 40}], 'run': None}, 'models': {'groups': [], 'chosen': None, 'effort': ''},
       'chats': {'chats': [], 'now': ''}, 'health': {'checks': [{'name': 'Calendar', 'bad': 'did not answer since 3:52'}]}, 'usage': {'days': [], 'source': [], 'cost': 0}, 'herald': {'on': False, 'from': 9, 'to': 21}, 'voices': {'chosen': '', 'voices': []}, 'paid': {'projects': [], 'work': [], 'week': {'minutes': 0, 'cents': 0}, 'unpaid': 0, 'all': 0, 'running': None, 'link': '', 'name': ''}, 'desk': {'on': False, 'key': '', 'ask': None}, 'apply': {'ok': True, 'say': ''},
       'thread/1': {'mine': 'me@x.ca', 'mails': [{'from': 'P <p@x.ca>', 'text': 'The body. ' * 60, 'subject': 'Hello', 'at': f'{T}T10:00', 'files': [], 'answer': 'p@x.ca', 'message': 'm', 'refs': ''}]}}
sent = []


def answer(route):
    path = re.sub(r'\?.*', '', route.request.url.replace(HOME, ''))
    if path.startswith('api/'):
        if path == 'api/apply': sent.append(route.request.post_data_json)
        return route.fulfill(json=API.get(path[4:], {}))
    f = HERE / (path or 'index.html')
    if not f.is_file(): return route.fulfill(status=404)
    if not path: return route.fulfill(body=f.read_text().replace('{{token}}', 'x').replace('{{nonce}}', 'n'), content_type='text/html')
    route.fulfill(body=f.read_bytes(), content_type=KINDS.get(f.suffix, 'text/plain'))


with sync_playwright() as p:
    old = sorted((Path.home() / 'Library/Caches/ms-playwright').glob('webkit-*/pw_run.sh'))      # the Mac app is WebKit too
    b = p.webkit.launch(executable_path=str(old[-1])) if 'webkit' in sys.argv and old else p.chromium.launch(channel='chrome')
    page = b.new_context(viewport={'width': 1280, 'height': 820}, reduced_motion='reduce').new_page(); page.route('**/*', answer); page.set_default_timeout(6000); wrong = []
    page.on('pageerror', lambda e: wrong.append(str(e)))
    size = lambda s: page.eval_on_selector(s, 'e => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }')
    shown = lambda s: page.locator(s).first.is_visible()
    near = lambda a, b_: abs(a - b_) < 2
    def fresh(at=''): page.goto('about:blank'); page.goto(HOME + (at and '#' + at)); page.wait_for_selector('#main h1')
    def drag(dx):
        page.evaluate("document.querySelector('#main').scrollTop = 0")
        r = size('.edge'); x, y = r['x'] + 8, r['y'] + 60
        page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + dx / 2, y); page.mouse.move(x + dx, y); page.mouse.up()

    # every screen, in every size: it has a title, nothing sticks out to the side, and you can always type to him
    for w, h in ((1280, 820), (900, 700), (420, 760)):
        page.set_viewport_size({'width': w, 'height': h})
        for at in ('', 'today', 'mail', 'work', 'notes', 'chats', 'desk', 'settings'):
            fresh(at); page.wait_for_timeout(60)
            assert page.eval_on_selector('#main', 'e => e.scrollWidth <= e.clientWidth + 1'), (at, w, 'something is wider than the window')
            r = size('#form'); assert shown('#form') and r['x'] >= 0 and r['x'] + r['w'] <= w and r['y'] + r['h'] <= h, (at, w, r)
    page.set_viewport_size({'width': 1280, 'height': 820})

    # home: the most important thing first, one button, and Later puts it away until tomorrow
    fresh(); page.wait_for_selector('.need, .needs, #main .gold'); first = page.inner_text('#main'); assert 'need you' in first and 'A letter to score' in first, first
    page.get_by_role('button', name='Later').first.click(); page.wait_for_timeout(200); assert 'A letter to score' not in page.inner_text('#main')
    fresh(); page.wait_for_timeout(200); assert 'A letter to score' not in page.inner_text('#main'), 'Later was forgotten'
    page.evaluate('localStorage.clear()')
    was, side['calendar'] = side['calendar'], {'events': None, 'problems': ['The calendars could not be read.']}; fresh(); page.wait_for_selector('.need, .needs, #main .gold'); assert 'is clear' not in page.inner_text('#main'), 'he said clear without having looked'; side['calendar'] = was

    # the letter: nothing is saved before you move the scale, and the score arrives as you set it
    fresh('work'); page.get_by_role('button', name='Halden').click(); save = page.get_by_role('button', name='Save the score'); assert save.is_disabled()
    page.locator('.scale input').focus(); page.keyboard.press('ArrowRight'); assert save.is_enabled() and page.inner_text('.score output') == '51'
    page.get_by_role('button', name='Meridian').click(); assert 'Save this first' in page.inner_text('.file'), 'what you typed would be lost'
    save.click(); page.wait_for_timeout(200); assert sent[-1] == {'do': 'grade', 'id': 'h', 'score': 51, 'note': ''}, sent[-1]

    # a human check: he gets the page ready, says when it is your turn, sees that you did it, and goes on
    at = lambda **k: API.__setitem__('at', {'state': 'working', 'needs': '', 'why': '', 'show': True, 'seen': False, **k})
    says = lambda t: page.wait_for_function('t => document.querySelector("#check h1").textContent.startsWith(t)', arg=t, timeout=8000)
    at(); fresh('work'); page.get_by_role('button', name='Northwind').click(); page.get_by_role('button', name='Open the check').click(); says('Getting the page ready'); assert sent[-1] == {'do': 'show', 'id': 'a'}
    at(state='waiting', needs='human', show=False, seen=True); says('Do this check')
    at(); says('Thank you'); page.wait_for_function('!document.body.classList.contains("check")', timeout=8000)
    fresh('work'); page.get_by_role('button', name='Northwind').click(); at(state='waiting', needs='human', show=False, seen=True); page.get_by_role('button', name='Open the check').click(); says('Do this check')
    at(state='waiting', needs='human', show=False); says('That page was closed'); assert shown('text=Open it again')
    page.get_by_role('button', name='Back to Home').click(); page.wait_for_function('!document.body.classList.contains("check")')

    # talking: over any screen, the newest words in sight, Escape closes it
    fresh('mail'); page.wait_for_timeout(200); page.evaluate("import('./stage.js').then(m => m.talking(true))"); page.wait_for_timeout(300); assert shown('#log') and page.eval_on_selector('#log', 'l => l.scrollHeight - l.clientHeight - l.scrollTop < 40'), 'the newest words are out of sight'
    page.keyboard.press('Escape'); page.wait_for_timeout(700); assert not page.evaluate('document.body.classList.contains("talk")')

    # the edge between a list and what you opened: drag, keys, kept after a restart, never too wide, and back to usual
    fresh('mail'); page.wait_for_selector('.edge'); left = '.panes > :first-child'; was = size(left)['w']
    drag(80); assert near(size(left)['w'], was + 80), (was, size(left)); fresh('mail'); assert near(size(left)['w'], was + 80), 'he forgot the size'
    page.focus('.edge'); page.keyboard.press('ArrowLeft'); assert near(size(left)['w'], was + 56) and float(page.get_attribute('.edge', 'aria-valuenow')) > 300
    drag(2000); assert size('.panes > .view')['w'] > 250; drag(-60); page.evaluate("document.querySelector('#main').scrollTop = 0"); assert size('.panes > .view')['w'] > 310, 'the edge follows at once after pulling too far'
    r = size('.edge'); page.mouse.dblclick(r['x'] + 8, r['y'] + 60); assert near(size(left)['w'], was)
    page.evaluate("localStorage.setItem('sizes', '{\"split\": \"x\"')"); fresh('mail'); assert near(size(left)['w'], was), 'a broken memory is no problem'

    # search: opens with the keys, finds, and goes there
    page.keyboard.press('Meta+k'); page.fill('#query', 'rover'); page.wait_for_selector('#found >> text=Rover'); page.keyboard.press('Escape'); assert not shown('#query')
    assert not wrong, wrong
    b.close()
print('page ok')
