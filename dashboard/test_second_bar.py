"""Stand-in microphone, server and hidden browser. No actual audio or driver."""
from pathlib import Path
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
orders, hearing, polls = [], [], []
def serve(route):
    name = route.request.url.split('octavian.test/')[1]
    if name == 'api/hear': return hearing.append(route)
    if name.startswith('api/control'):
        if name.endswith('after'):
            if polls: return polls.append(route)
            polls.append(None)
        else: orders.append(route.request.post_data_json['do'])
        return route.fulfill(json=dict(seq=len(orders)+1,on='stop' not in orders,events=[],last='Working'))
    f = here / ('bar.html' if name == 'bar' else name)
    route.fulfill(path=f) if f.is_file() else route.fulfill(status=404)

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_page()
    page.set_default_timeout(4000)
    page.route('**/*', serve)
    page.add_init_script("""Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>({getTracks:()=>[]})}});
    window.AudioContext=class {
      audioWorklet={addModule: async()=>{}}
      createMediaStreamSource(){return {context:this,connect(){}}}
      createAnalyser(){return {getFloatTimeDomainData(){},getByteFrequencyData(){}}}
      resume(){} close(){}
    }
    window.AudioWorkletNode=class {constructor(){window.port=this.port={}}}""")
    page.goto('https://octavian.test/bar')
    page.click('#talk')
    page.wait_for_selector('#talk[aria-pressed=true]')
    page.evaluate("()=>{for(let i=0;i<20;i++) port.onmessage({data:new Float32Array(1024).fill(.2)})}")
    with page.expect_request('**/api/hear'): page.click('#talk')
    page.click('#stop')
    page.wait_for_function("document.querySelector('#hand').dataset.is==='done'")
    hearing[0].fulfill(json={'text':'Open Notes'})
    page.wait_for_timeout(500)
    print('bar orders',orders,'expected', ['pause','stop'])
    b.close()
    assert orders == ['pause','stop']
