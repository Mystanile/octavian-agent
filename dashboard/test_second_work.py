"""Hidden dashboard only, same stand-in setup as test_page.py."""
from pathlib import Path
exec(Path('test_page.py').read_text().split('    # every screen,')[0] + '''
    apply.update(on=True, known=True, working=[])
    apply['letters'].update(trained=False,show=[])
    fresh('work')
    page.get_by_role('button',name='Pause',exact=True).click()
    page.wait_for_timeout(200)
    assert sent[-1] == {'do':'pause'}
    apply['on'] = False
    fresh('work')
    page.wait_for_selector('.jobs')
    start = page.get_by_role('button',name='Start applications').count()
    fresh()
    page.wait_for_selector('.need, .needs, #main .gold, #main h1')
    page.wait_for_timeout(300)
    start += page.get_by_role('button',name='Start applications').count()
    b.close()
    print('resume buttons after pausing before training',start,'expected at least 1')
    assert start
''')
