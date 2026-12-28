"""Run: ~/.octavian/venv/bin/python test_last_bar.py. The bar in a hidden browser with a made-up server and a made-up app. It takes 20 seconds, because the bar closes after 15."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE, HOME = Path(__file__).resolve().parent, 'http://octavian.test/'
WORK = {'on': True, 'text': 'x', 'last': 'Pressed Bold', 'paused': False, 'ask': None, 'window': 1}
wrong = []
def check(case, got, want):
    print(case, '|', got, 'expected', want)
    if got != want: wrong.append(case)
class Bar:
    """One page with its own server."""
    def __init__(self, b):
        self.state, self.events, self.seq, self.waiting, self.sent = {**WORK, 'on': False, 'last': ''}, [], 1, [], []
        self.page = b.new_page(viewport={'width': 680, 'height': 700}); self.page.set_default_timeout(5000); self.page.route('**/*', self.serve)
        self.page.add_init_script('window.told = []; Object.defineProperty(window, "webkit", { value: { messageHandlers: { tell: { postMessage: async d => { told.push(d); } } } } });')
        self.page.goto(HOME + 'bar'); self.page.wait_for_function('window.octavianBar'); self.page.wait_for_timeout(500)
    def serve(self, route):
        path = route.request.url.replace(HOME, '')
        if path == 'api/control/after':
            if route.request.post_data_json['seq'] == self.seq: return self.waiting.append(route)
            return route.fulfill(json={**self.state, 'seq': self.seq, 'events': self.events})
        if path == 'api/control': self.sent.append(route.request.post_data_json); return route.fulfill(json={**self.state, 'seq': self.seq})
        f = HERE / ('bar.html' if path == 'bar' else path)
        route.fulfill(body=f.read_bytes(), content_type={'.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html'}.get(f.suffix, 'text/plain')) if f.is_file() else route.fulfill(status=404)
    def now(self, new, *events, seq=None):
        self.state = new; self.seq = self.seq + 1 if seq is None else seq; self.events = [{**e, 'seq': self.seq} for e in events]
        for r in self.waiting: r.fulfill(json={**new, 'seq': self.seq, 'events': self.events})
        self.waiting.clear(); self.page.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    # 1. He is ready. You click on his words, as the bar allows, and type the next task. The bar must stay.
    one = Bar(b); one.page.evaluate("octavianBar.open('')"); one.now(WORK); one.now({**WORK, 'on': False, 'last': 'It is bold.'}, {'kind': 'done', 'text': 'It is bold.', 'bad': False})
    one.page.wait_for_timeout(8000 if '--quick' not in sys.argv else 0); one.page.click('#last'); one.page.mouse.move(5, 650); one.page.keyboard.type('Now make the second line', delay=20)
    # 2. He works, and you give another order in the conversation. The app calls open(text), and the conversation says "He works on your screen now".
    two = Bar(b); two.now(WORK); two.sent.clear(); two.page.evaluate("octavianBar.open('Click the red button for me')"); two.page.wait_for_timeout(500)
    check('an order from the conversation while he works', two.sent, [{'do': 'start', 'text': 'Click the red button for me'}])
    # 3. The server stops in the middle of a task and starts again.
    three = Bar(b); three.now(WORK, seq=40); three.now({'on': False, 'text': '', 'last': '', 'paused': False, 'ask': None, 'window': None}, seq=0)
    three.now(three.state, seq=0); check('the last step looks like the result after a restart of the server: ' + repr(three.page.inner_text('#last')), three.page.inner_text('#last') == 'Pressed Bold', False)
    one.page.wait_for_timeout(8500)
    check('closed while you typed the next task', one.page.evaluate("told.filter(d => d.close).length"), 0)
    print('   the box still had', repr(one.page.input_value('#task')))
    b.close()
assert not wrong, wrong
