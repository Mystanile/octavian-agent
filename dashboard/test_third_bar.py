"""Use the same hidden page and stand-in mic, stopping before silence."""
from pathlib import Path
exec(Path('test_second_bar.py').read_text().split('    with page.expect_request')[0] + '''
    page.click('#stop')
    page.wait_for_function("document.querySelector('#hand').dataset.is==='done'")
    page.evaluate("()=>{for(let i=0;i<40;i++) port.onmessage({data:new Float32Array(1024)})}")
    page.wait_for_timeout(300)
    if hearing: hearing[0].fulfill(json={'text':'Open Notes'})
    page.wait_for_timeout(500)
    print('bar orders',orders,'expected', ['pause','stop'])
    b.close()
    assert orders == ['pause','stop']
''')
