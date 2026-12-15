"""Browser test for the actual panel code, with Chrome APIs and Gemini stubbed.
Optional --replay takes paths to a transcript JSON, Gemini body text and a
directory for frame captures. No credentials are required or accepted.
"""
import html, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]/'ContextXT'
replay='--replay' in sys.argv
if replay:
    rows=json.loads(Path(sys.argv[2]).read_text())
    summary=Path(sys.argv[3]).read_text().split('\n\n',1)[1].rsplit('\n\n',1)[0]
    out=Path(sys.argv[4])
else:
    rows=[{'role':'user','text':'One ticket.'},{'role':'assistant','text':'Confirmed.'},
          {'role':'user','text':'Correction, two tickets.'},{'role':'assistant','text':'Two tickets confirmed.'}]
    summary='Two tickets confirmed.'
def test(b):
    page=b.new_context(viewport={'width':396,'height':870}).new_page()
    page.set_default_timeout(6000)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    calls=[]
    def serve(route):
        url=route.request.url
        if url.startswith('https://panel.test/'):
            f=ROOT/url.split('https://panel.test/')[1]
            if f.is_file() and ROOT in f.resolve().parents:
                route.fulfill(path=str(f));return
            route.fulfill(status=404);return
        if url=='https://chatgpt.com/':
            items=''.join(f'<li id="row{i}" data-message-role="{r["role"]}" data-message-complete><h4 data-message-attribution></h4><div>{html.escape(r["text"])}</div></li>' for i,r in enumerate(rows))
            route.fulfill(content_type="text/html; charset=utf-8",body=f'<!doctype html><title>Blue Hour in Jaipur - ChatGPT</title><main><ol data-conversation-transcript>{items}</ol><textarea id="mobile-composer-prompt"></textarea></main>');return
        if url.startswith('https://generativelanguage.googleapis.com/v1beta/models'):
            req=route.request
            if req.method=='OPTIONS':
                route.fulfill(headers={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'GET, POST'});return
            assert req.headers['x-goog-api-key']=='TEST-PANEL-ONLY'
            if req.method=='GET':
                response={'models':[{'name':'models/gemini-3.8-flash','supportedGenerationMethods':['generateContent']}]}
            else:
                calls.append(json.loads(req.post_data_json['contents'][0]['parts'][0]['text']))
                response={'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':summary}]}}]}
            route.fulfill(json=response,headers={'access-control-allow-origin':'*'});return
        route.abort()
    page.context.route('**/*',serve)
    chat=page.context.new_page()
    chat.goto('https://chatgpt.com/')
    chat.evaluate((ROOT/'content.js').read_text())
    captured=chat.evaluate('ContextXT.capture()')
    def run(name,arg):
        if name=='capture':return {'data':captured}
        if name=='insert':
            if calls and len(drafts):return {'error':'Your draft is untouched.'}
            drafts.append(arg)
            return {'data':{'ok':True}}
    drafts=[]
    def run_in_page(name,arg):
        return chat.evaluate("""async ([name,arg])=>{try{return {data:await ContextXT[name](arg)}}catch(e){return {error:e.message}}}""",[name,arg])
    page.expose_function("perform",run)
    page.add_init_script("""{
      const store=()=>{const s={};return {
        async get(keys){return Object.fromEntries(Object.entries(s).filter(([k])=>!keys||keys.includes(k)))},
        async set(values){Object.assign(s,structuredClone(values))}, async remove(k){delete s[k]},async setAccessLevel(){}
      }};
      window.chrome={storage:{local:store(),session:store()},tabs:{query:async()=>[{id:1,url:'https://chatgpt.com/'}],
        onActivated:{addListener(){}},onUpdated:{addListener(){}},create:async ({url})=>{window.opened=url}},
        scripting:{executeScript:async params=>params.files?[{documentId:'abc'}]:[{result:await perform(...params.args)}]}};
    }""")
    page.goto('https://panel.test/panel.html')
    page.bring_to_front()
    def snap(n):
        if replay:
            page.screenshot(path=out/f'{n}.png')
    def width():
        for w in (320,396):
            page.set_viewport_size({'width':w,'height':870})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    def click(id):
        print("Click",id,flush=True)
        page.locator('#'+id).click()
    expect(page.locator('#key')).to_be_visible()
    width();snap('setup')
    page.fill('#key','TEST-PANEL-ONLY')
    click('verify')
    expect(page.locator('#home')).to_be_visible()
    assert not page.input_value('#key')
    width()
    page.evaluate("document.querySelector('#notice').hidden=true")
    snap('home')
    click('capture')
    expect(page.locator('#review')).to_be_visible()
    width();snap('review')
    assert page.locator('.turn').count()==len(rows)
    click('toggle');expect(page.locator('#make')).to_be_disabled()
    click('toggle')
    if not replay:
        page.locator('.turn input').first.uncheck()
    click('make')
    if replay:
        page.evaluate("""() => {for (const a of document.getAnimations()) {a.pause();a.currentTime=0}}""")
        for i in range(36):
            page.evaluate("(i)=>document.getAnimations().forEach(a=>{a.currentTime=i*1000/15})",i)
            if page.locator('#busy').is_visible():snap(f'busy{i:02}')
            else:break
    expect(page.locator('#result')).to_be_visible()
    assert [r['text'] for r in calls[0]['records']]==[r['text'] for r in rows[(0 if replay else 1):]]
    assert summary in page.input_value('#output')
    width();snap('result')
    if replay:
        page.locator('#output').evaluate('el=>el.scrollTop=el.scrollHeight')
        snap('result2')
    click('save');expect(page.locator('#save')).to_have_text('Update')
    click('history');snap('library');page.locator('#items .open').click()
    page.locator('[data-new=ChatGPT]').click()
    assert page.evaluate('window.opened')=='https://chatgpt.com/'
    chat.locator('ol').evaluate('el=>el.remove()')
    click('insert')
    expect(page.locator('#notice')).to_contain_text('Draft inserted')
    snap('inserted')
    assert run_in_page('insert',drafts[0])=={'data':{'ok':True}}
    assert chat.input_value('textarea')==page.input_value('#output')
    assert 'untouched' in run_in_page('insert',drafts[0])['error']
    click('insert')
    expect(page.locator('#notice')).to_contain_text('draft is untouched')
    with page.expect_download() as download:click('export')
    assert download.value.path().read_text()==page.input_value('#output')
    click('settings');snap('prefs')
    click('removeKey')
    assert not page.evaluate('async ()=> (await chrome.storage.session.get(null)).auth')
    click('return');click('brand');click('manual')
    page.fill('#manualText','My private notes');click('usePaste');click('full')
    assert 'My private notes' in page.input_value('#output') and len(calls)==1
    assert not errors,errors
    print('PASS setup, responsive panel, capture, selection, model request, edit view, storage, open new chat, insert, draft refusal, Markdown, local mode')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    test(browser)
    browser.close()
