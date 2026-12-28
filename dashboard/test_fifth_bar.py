"""Run: ~/.octavian/venv/bin/python test_fifth_bar.py. After a restart of the server the live view gets the new token."""
import signal, tempfile, os
signal.alarm(80)
from pathlib import Path
exec(Path('test_last_bar.py').read_text().split('with sync_playwright() as p:')[0])
class Restart(Bar):
    def serve(self,r):
        if r.request.url == HOME: return r.fulfill(body='<meta name="token" content="new">',content_type='text/html')
        if r.request.url == HOME+'bar': return r.fulfill(body=Path('bar.html').read_text().replace('{{token}}','old'),content_type='text/html')
        super().serve(r)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    t=Restart(b)
    t.now(WORK,seq=40)
    t.state=dict(WORK,on=False)
    t.seq=0
    t.waiting.pop().fulfill(status=401,json={})
    t.page.wait_for_timeout(700)
    print('poll token',t.waiting[0].request.headers['x-token'])
    t.now(WORK,dict(kind='window',id=7))
    print('app',t.page.evaluate('told.filter(d=>d.watch===7)'))
    assert t.page.evaluate('told.filter(d=>d.watch===7)[0].token') == 'new'
    b.close()
