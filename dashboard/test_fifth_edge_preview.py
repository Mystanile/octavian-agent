"""Run: ~/.octavian/venv/bin/python test_fifth_edge_preview.py. A form with one box only: while applications are paused, it does not go out either."""
from apply_stand_in import apply, site, base, got, job, ai
from playwright.sync_api import sync_playwright
import apply_stand_in as stand

stand.FORM = '''<h1>Application</h1><form method=post action=/done><label>Cover letter<textarea name=letter>My application</textarea></label><button>Done</button></form>'''
apply.save({**apply.load(), 'on': False})
j = job(preview=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True)
    page = b.new_page()
    page.goto(base)
    try: end = apply.one_step(page, j, {}, 'facts', '', ai({'state': 'send', 'moves': [{'do': 'press', 'on': 'Done'}]}))
    except apply.Stop as e: end = e.args
    print(end, 'applications received:', len(got)); assert end[2] == 'paused', end
    assert not got, "a paused application went out"
    b.close()
site.shutdown()
