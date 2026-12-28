"""A submit that sends asynchronously and adds a control must not send twice."""
from apply_stand_in import *

with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome')
    page = browser.new_page()
    j = job('/')
    page.goto(j['link'])
    page.evaluate('''() => {
        document.querySelector('[name=name]').required = false;
        document.querySelector('form').onsubmit = e => {
            e.preventDefault();
            fetch('/done', {method: 'POST', body: 'application'});
            if (!document.querySelector('[name=extra]'))
                document.querySelector('form').insertAdjacentHTML('beforeend', '<input name=extra>');
        };
    }''')
    for _ in range(2):
        apply.one_step(page, j, {}, 'facts', '', ai(send))
    page.wait_for_timeout(500)
    print('applications sent:', len(got))
    assert len(got) == 1, 'The same application was sent twice.'
    # the form goes to another host, and only a visitor counter hears of a press that the browser held back
    for to, held, want in (('https://api.example.com/apply', False, 1), ('https://www.google-analytics.com/collect', True, 2)):
        posts = []; page.route('https://**/*', lambda r: (posts.append(r.request.url), r.fulfill(status=200, body='{}', headers={'Access-Control-Allow-Origin': '*'}))); j = job('/', pressed=False, waited=False); page.goto(j['link'])
        page.evaluate("([to]) => { document.querySelector('form').onsubmit = e => { e.preventDefault(); fetch(to, { method: 'POST', body: 'x' }); }; document.querySelector('[name=name]').required = false; }", [to])
        for _ in range(2): told = apply.one_step(page, j, {}, 'facts', '', ai(send))
        assert len(posts) == want, (to, posts, told); page.unroute('https://**/*')
    browser.close()
