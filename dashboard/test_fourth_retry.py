"""A stand-in ATS, entirely intercepted in hidden Chrome."""
from apply_stand_in import *

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    def respond(route):
        got.append(route.request.post_data)
        route.fulfill(status=422 if len(got)==1 else 200,headers={'Access-Control-Allow-Origin':'*'},body='Use a 10-digit phone number.' if len(got)==1 else 'Thank you')
    page.route('https://boards-api.greenhouse.io/**', respond)
    page.goto(base)
    page.set_content('''<iframe src="/small"></iframe>''')
    f = page.frames[1]
    f.set_content('''<label>Phone<input type=tel value="416-555-0100"></label><button>Submit application</button>
        <div role=alert></div><script>document.querySelector('button').onclick=async()=>{
        let r=await fetch('https://boards-api.greenhouse.io/application',{method:'POST',body:document.querySelector('input').value});
        document.querySelector('div').innerText=await r.text()}</script>''')
    j = job()
    def step(d):
        try: return apply.one_step(page,j,{},'facts','',ai(d))
        except apply.Stop as s: return s.why
    step(send)
    assert '10-digit' in apply.read_page(page)[2]
    step(dict(moves=[dict(fill[0],on='Phone',text='4165550100')]))
    assert f.input_value('input')=='4165550100'
    step(send)
    print(step(send))
    print('phone submissions',got,'expected',['416-555-0100','4165550100'])
    b.close()
assert got==['416-555-0100','4165550100']
