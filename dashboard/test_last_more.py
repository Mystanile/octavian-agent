"""Run: ~/.octavian/venv/bin/python test_last_more.py. The other side of test_last_*: what must still ask, stop or be refused."""
from control import No, means, ours, quick
import apply
for p in ('Open it and post it', 'Open the form, then submit it', 'Go to the page to buy it', 'Send it', 'Post the comment'): assert means(p), p
for p in ('Open the blog post', 'Go to the blog post', 'Show the order'): assert not means(p), p
page = lambda title, app='Safari', address='': ours(dict(title=title, app_name=app, address=address))
assert page('Octavian') and page('Octavian - Google Chrome - Myst', 'Google Chrome') and page('localhost:8420') and page('http://127.0.0.1:8420/x') and page('News', address='127.0.0.1:8420')
assert not page('Octavian', 'Finder') and not page('Octavian Augustus - Wikipedia') and not page('localhost refused to connect - Stack Overflow')
for t in ('Open resume.pdf', 'Open Main.py', 'open notes.md, please'): assert quick(t) == [], t
assert 'https://example.com' in quick('Open example.com')[0] and '"Notes"' in quick('Open Notes')[0] and quick('Open https://example.com/a.pdf')
b = lambda s: dict(kind='button', label=s, text=s)
done, finish = b('Done'), b('Finish')
assert apply.sends(finish, True, [finish]) and not apply.sends(done, True, [done, b('Submit application')]) and not apply.sends(done, True, [done, b('Next')])
assert apply.sends(b('Apply now'), True, [b('Next')]) and not apply.sends(finish, False, [finish])
print('ok')
