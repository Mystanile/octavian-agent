"""Draws the app icon and his picture with his real body (dashboard/orb.js). Run: ~/.octavian/venv/bin/python app/icon.py
icon.png is for large sizes. icon-small.png has fewer and thicker threads, for the sizes where fine ones turn into fog."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent; DASH, HOME = HERE.parent / 'dashboard', 'http://octavian.test/'
# The shape and the margins of a Mac icon: 824 of 1024, with a soft shadow. The picture for chats is a full square.
# Seen from above, so that all eight arms make one swirl.
PAGE = '''<!doctype html><style>body { margin: 0; background: none; } #tile { position: absolute; inset: %(edge)s; border-radius: %(round)s; overflow: hidden; background: radial-gradient(circle at 50%% 46%%, #3a2410, #17100a 46%%, #08070a 78%%); }
#tile::after { content: ''; position: absolute; inset: 0; border-radius: inherit; box-shadow: inset 0 3px 2px #ffe9c44d, inset 0 0 0 2px #ffe9c41f, inset 0 -40px 80px #0006; } .cast { position: absolute; inset: 0; filter: drop-shadow(0 12px 16px #0008); } canvas { position: absolute; inset: 0; width: 100%%; height: 100%%; }</style>
<div class="%(cast)s"><div id="tile"><canvas></canvas></div></div><script type="importmap">{ "imports": { "three": "./vendor/three.module.js" } }</script>
<script type="module">import { createOrb } from './orb.js'; const o = createOrb(document.querySelector('canvas'), { alpha: true, thin: %(thin)s }); const calm = new Float32Array(8); o.place(0, 0, %(near)s, true);
for (let i = 0; i < %(steps)s; i++) { o.pose.arms.forEach(a => a.at.splice(0, 5, 0, -.28, .1, 0, 1.15)); o.pose.body.at[0] = 1.2; o.frame(1 / 30, .25, calm); } document.title = 'ready';</script>'''


def draw(page, out, thin='false', near=2, steps=60, tile=True):
    page.unroute_all(); html = PAGE % {'edge': '100px' if tile else '0', 'round': '186px' if tile else '0', 'cast': 'cast' if tile else '', 'thin': thin, 'near': near, 'steps': steps}
    page.route('**/*', lambda r: r.fulfill(body=html, content_type='text/html') if r.request.url == HOME else r.fulfill(body=(DASH / r.request.url.replace(HOME, '')).read_bytes(), content_type='text/javascript'))
    page.goto(HOME); page.wait_for_function('document.title === "ready"'); page.wait_for_timeout(200); page.screenshot(path=str(out), omit_background=True)


if __name__ == '__main__':
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', args=['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist']); page = b.new_page(viewport={'width': 1024, 'height': 1024})
        draw(page, HERE / 'icon.png'); draw(page, HERE / 'icon-small.png', thin='true', near=2.1); draw(page, HERE.parent / 'octavian-avatar.png', tile=False, near=1.7); b.close()
