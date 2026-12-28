"""Run: ~/.octavian/venv/bin/python test_bar.py. The floating bar in a hidden browser, with a made-up server and a made-up app. `webkit` as an argument uses the engine of the Mac app."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE, HOME = Path(__file__).resolve().parent, 'http://octavian.test/'
WORK = {'on': True, 'text': 'x', 'last': 'Moved the legend', 'paused': False, 'ask': None, 'window': 1}
question = lambda kind, title, yes='Yes, do it': {**WORK, 'ask': {'id': f'{kind}1', 'kind': kind, 'title': title, 'text': 'In Mail, New message.', 'yes': yes}}
state, queue, sent, seq = {**WORK, 'on': False, 'last': ''}, [], [], [1]


def answer(route):
    path = re.sub(r'\?.*', '', route.request.url.replace(HOME, ''))
    if path == 'api/control/after':
        if route.request.post_data_json['seq'] >= seq[0]: return waiting.append(route)
        return route.fulfill(json={**state, 'seq': seq[0], 'events': queue[:]})
    if path == 'api/control': sent.append(route.request.post_data_json); return route.fulfill(json={**state, 'seq': seq[0]})
    if path == 'bar': return route.fulfill(body=(HERE / 'bar.html').read_text().replace('{{token}}', 'x').replace('{{nonce}}', 'n'), content_type='text/html')
    f = HERE / path
    route.fulfill(body=f.read_bytes(), content_type={'.js': 'text/javascript', '.css': 'text/css'}.get(f.suffix, 'text/plain')) if f.is_file() else route.fulfill(status=404)


with sync_playwright() as p:
    old = sorted((Path.home() / 'Library/Caches/ms-playwright').glob('webkit-*/pw_run.sh')); waiting, wrong = [], []
    b = p.webkit.launch(executable_path=str(old[-1])) if 'webkit' in sys.argv and old else p.chromium.launch(channel='chrome')
    page = b.new_page(viewport={'width': 680, 'height': 700}); page.set_default_timeout(5000); page.route('**/*', answer); page.on('pageerror', lambda e: wrong.append(str(e)))
    page.add_init_script('window.told = []; if (!window.webkit?.messageHandlers) Object.defineProperty(window, "webkit", { value: { messageHandlers: { tell: { postMessage: async d => { told.push(d); } } } } });')
    page.goto(HOME + 'bar'); page.wait_for_function('window.octavianBar'); page.wait_for_timeout(500)
    told = lambda key: page.evaluate('k => told.filter(d => k in d).map(d => d[k])', key)
    def now(new, *events):
        """The server says something new."""
        state.clear(); state.update(new); seq[0] += 1; queue[:] = [{**e, 'seq': seq[0]} for e in events]
        for r in waiting: r.fulfill(json={**state, 'seq': seq[0], 'events': queue[:]})
        waiting.clear(); page.wait_for_timeout(250)
    text = lambda s: page.inner_text(s)

    # you type a task and he starts
    page.evaluate('octavianBar.open("")'); page.fill('#task', 'Make the title bold'); page.keyboard.press('Enter'); page.wait_for_timeout(150)
    assert sent[-1] == {'do': 'start', 'text': 'Make the title bold'}, sent
    now(WORK, {'kind': 'window', 'id': 7}, {'kind': 'point', 'x': 5, 'y': 6}, {'kind': 'draw', 'frame': {'x': 1, 'y': 2, 'w': 3, 'h': 4}, 'text': 'Here'})
    assert text('#last') == 'Moved the legend' and page.is_visible('#stop') and told('watch') == [7] and told('point') == [{'x': 5, 'y': 6}] and told('hands')[-1] is True
    assert page.is_visible('#card') is False

    # he asks before he sends: a click that was already on its way does not count, and your yes carries the number of this question
    now(question('allow', 'Send this to Sam?')); assert text('#title') == 'Send this to Sam?' and page.is_disabled('#yes'), 'you cannot say yes by accident'
    page.wait_for_timeout(500); assert told('bar')[-1]['height'] > 300, 'the window of the bar must grow with the card'
    page.click('#yes'); page.wait_for_timeout(100); assert sent[-1] == {'do': 'answer', 'id': 'allow1', 'yes': True, 'text': ''}, sent[-1]
    now(WORK); assert not page.is_visible('#card') and told('bar')[-1]['height'] == 144

    now(question('allow', 'Send this to Sam?')); page.wait_for_timeout(200); later = question('allow', 'Pay now?'); later['ask']['id'] = 'allow3'; now(later); page.wait_for_timeout(100); assert page.is_disabled('#yes'), 'the wait of the last question ended the wait of this one'
    now(WORK)

    # you want something else: your words go with the no
    now(question('allow', 'Send this to Sam?')); page.click('#no'); page.fill('#more', 'Make it shorter'); page.wait_for_timeout(700); page.click('#yes'); page.wait_for_timeout(100)
    assert sent[-1] == {'do': 'answer', 'id': 'allow1', 'yes': False, 'text': 'Make it shorter'}, sent[-1]
    now(WORK); now({**question('allow', 'Delete the old one?'), 'ask': {**question('allow', 'Delete the old one?')['ask'], 'id': 'allow2'}}); assert text('#yes') == 'Yes, do it' and not page.is_visible('#more'), 'the next question starts fresh'

    # the parts that only you do
    now(WORK); now(question('yours', 'Type your password in the Password field.', 'Go on')); page.click('#yes'); page.wait_for_timeout(100); assert sent[-1]['yes'] is True and sent[-1]['id'] == 'yours1'

    # your mouse pauses him, Go on continues, Escape stops
    now(WORK); page.wait_for_timeout(1500); page.evaluate('octavianBar.taken()'); page.wait_for_timeout(100); assert sent[-1] == {'do': 'pause'}
    now({**WORK, 'paused': True}); assert text('#last') == 'You have the mouse'; page.click('#on'); page.wait_for_timeout(100); assert sent[-1] == {'do': 'go'}
    now(WORK); page.keyboard.press('Escape'); page.wait_for_timeout(100); assert sent[-1] == {'do': 'stop'}

    # an answer from before the task that comes late must not hide the Stop button, or Escape would only close the bar
    page.evaluate("window.real = fetch; window.fetch = (u, o) => JSON.parse(o?.body ?? '{}').do === 'warm' ? new Promise(r => window.late = () => r(new Response(JSON.stringify({ on: false, seq: 0, ask: null, last: '' })))) : real(u, o)")
    now({**WORK, 'on': False}); page.evaluate("octavianBar.open('')"); now(WORK); page.evaluate('late()'); page.wait_for_timeout(200); assert page.is_visible('#stop'); sent.clear(); page.keyboard.press('Escape'); page.wait_for_timeout(100); assert sent[-1] == {'do': 'stop'}, sent

    # the end: all his words can be read, the live view stops, and what is wrong is said
    end = 'There was no button with that name in the window. ' * 5; now({**WORK, 'on': False, 'last': end}, {'kind': 'done', 'text': end.strip(), 'bad': True}); page.wait_for_timeout(300)
    assert told('watch')[-1] == 0 and told('hands')[-1] is False and page.eval_on_selector('#last', 'e => e.scrollHeight <= e.clientHeight + 1 && e.classList.contains("bad")') and told('bar')[-1]['height'] > 170, (told('bar')[-1], 'his last words were cut')
    page.click('#shut'); page.wait_for_timeout(100); assert told('close') == [True]
    assert not wrong, wrong
    b.close()
print('bar ok')
