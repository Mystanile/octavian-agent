"""Same-address application wizard in a hidden stand-in page."""
from apply_stand_in import *

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.goto(base)
    page.set_content('''<h1>Screening questions</h1>
        <label>Full name<input value=Sam readonly></label>
        <label>Years of experience<input value=2></label>
        <button>Submit answers</button>
        <script>document.querySelector('button').onclick=async e=>{
            await fetch('/done',{method:'POST',body:e.target.innerText});
            document.querySelector('h1').innerText='Review your application';
            document.querySelectorAll('input')[1].readOnly=true;
            e.target.innerText='Submit application'
        }</script>''')
    j = job()
    for _ in range(3):
        try: apply.one_step(page,j,{},'facts','',ai(send))
        except apply.Stop as s:
            print(s.why)
            break
    print('wizard',got,'expected',['Submit answers','Submit application'])
    b.close()
assert got==['Submit answers','Submit application']
