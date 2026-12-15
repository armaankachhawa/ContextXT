"""Run with python tests/extract.py after installing Playwright and Chromium.
All provider URLs are intercepted before navigation and use local fixtures.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright, Error

SCRIPT = Path(__file__).resolve().parents[1] / 'ContextXT/content.js'


def test(page):
    def load(html, host='chatgpt.com'):
        page.route('**/*', lambda route: route.fulfill(content_type='text/html', body=
            '<!doctype html><meta charset=utf-8><title>Test chat - ChatGPT</title>' + html))
        page.goto('https://' + host + '/')
        page.unroute('**/*')
        page.evaluate(SCRIPT.read_text(encoding='utf8'))
        page.evaluate(SCRIPT.read_text(encoding='utf8'))

    def capture():
        return page.evaluate('ContextXT.capture()')

    def insert():
        result = page.evaluate('(t) => ContextXT.insert(t)', 'ContextXT\n\n- résumé <tag>\n- दिल्ली')
        assert result == {'ok': True}
        try:
            page.evaluate('ContextXT.insert("overwrite")')
        except Error as err:
            assert 'draft is untouched' in str(err), err
        else:
            raise AssertionError('Overwrote draft')

    load('''<main><ol data-conversation-transcript>
      <li data-message-role=user id=q1><h4 data-message-attribution aria-label="You said:">You said:</h4>
        <div data-submit-message-animation-target>Prompt one</div><div data-conversation-content-end></div></li>
      <li data-message-role=assistant id=a1 data-message-complete data-assistant-content-started>
        <h4 data-message-attribution aria-label="ChatGPT said:">ChatGPT said:</h4><div><p>Answer one</p></div>
        <div data-assistant-message-actions data-message-actions>Copy link</div>
        <div data-octane-hydrate-id="abc">Please log in</div><div data-conversation-content-end></div></li>
      </ol><textarea id=mobile-composer-prompt></textarea></main>''')
    data = capture()
    assert data['messages'] == [{'role':'user','text':'Prompt one'}, {'role':'assistant','text':'Answer one'}], data
    insert()
    print('PASS ChatGPT transcript list, actions, sign-in prompts and mobile composer')

    load('''<main>
        <section data-turn-id="1" data-turn="user"><div data-message-author-role="user">
          <div class="whitespace-pre-wrap">Hello?</div><button>Edit</button>
        </div></section>
        <section data-turn-id="2" data-turn="assistant"><div data-message-author-role="assistant">
          <div class="markdown"><p>Hi <a href="https://example.org">there</a></p><button>Copy</button>
            <pre><code class="language-py">if x:
    print(1)</code></pre></div>
          <div class="markdown"><ul><li>One</li><li>Two</li></ul></div>
        </div></section>
        <section data-turn-id="3" data-turn="user"><div data-message-author-role="user">Hello?</div></section>
        <section data-turn-id="4" data-turn="assistant" hidden>Invisible</section>
        <div contenteditable=true class=ProseMirror id=prompt-textarea><p><br></p></div>
        </main>''')
    data = capture()
    assert data['title'] == 'Test chat' and data['site'] == 'ChatGPT', data
    assert len(data['messages']) == 3 and data['messages'][0] == data['messages'][2], data
    answer = data['messages'][1]['text']
    assert 'Copy' not in answer and '[there](https://example.org/)' in answer and '    print(1)' in answer, data
    assert '- One\n- Two' in answer and '```py' in answer
    insert()
    assert '<tag>' in page.locator('#prompt-textarea').inner_text()
    print('PASS legacy ChatGPT, alternate replies, code, links, identical prompts, rich draft')

    load('''<main><div data-app-action-timeline-scroll role=presentation><div data-user-message-bubble=true>Secret</div></div>
        <div data-app-action-timeline-scroll role=region style="height:300px;overflow:auto" id=scroller>
          <div id=spacer style="height:2400px;position:relative"></div>
        </div><textarea id=prompt-textarea></textarea>
        <script>
        let count=12, loaded=false;
        scroller.scrollTop=2100;
        function render(){
          let first = Math.floor(scroller.scrollTop/200);
          let html='';
          for(let i=first;i<Math.min(count,first+3);i++){
            let id=i+(loaded?0:4);
            html+='<div data-turn-key="q'+id+'" style="position:absolute;top:'+i*200+'px">'
              +'<div data-chatgpt-search-unit-key="fallback-turn-'+i+':0:user" data-chatgpt-search-message-ids="q'+id+'">'
              +'<div data-content-search-unit-key="fallback-turn-'+i+':0:user"><div data-user-message-bubble=true>Q'+id+'</div></div></div>'
              +'<div data-content-search-unit-key="fallback-turn-'+i+':1:assistant" data-chatgpt-search-message-ids="a'+id+' a'+id+'">'
              +'<div class="MarkdownRoot-ab"><p>A'+id+'</p></div></div></div>';
          }
          spacer.innerHTML=html;
          if(!loaded && scroller.scrollTop===0) setTimeout(()=>{
            loaded=true; count=16; spacer.style.height='3200px'; scroller.scrollTop=800; render();
          },850);
        }
        render(); scroller.onscroll=render;
        </script></main>''')
    data = capture()
    assert [m['text'] for m in data['messages']] == [f'{r}{i}' for i in range(16) for r in 'QA'], data
    assert not data['warnings'], data
    assert page.evaluate('scroller.scrollTop') == 2900
    insert()
    print('PASS modern ChatGPT, hidden timeline, virtualization, late page prepend, scroll restore, textarea')

    load('''<main><div data-turn-key="u1">
        <div data-content-search-unit-key="0:user" style="display:contents">
          <div data-user-message-bubble=true>What is this?<span style="display:none">Hidden reply</span></div>
          <form><div class=ProseMirror contenteditable=true>Edit in progress</div></form>
        </div>
        <div data-content-search-unit-key="0:assistant"><div data-response-body>
          <div data-markdown-copy-text="A **test**">A test</div>
        </div></div>
        </div><footer><div data-composer-markdown class=ProseMirror contenteditable=true></div></footer></main>''')
    data = capture()
    assert [m['text'] for m in data['messages']] == ['What is this?', 'A **test**'], data
    insert()
    assert page.locator('form .ProseMirror').inner_text() == 'Edit in progress'
    print('PASS modern ChatGPT footer editor and display:contents wrapper')

    load('''<main><div id=scroller style="height:240px;overflow:auto"></div>
        <script>
        for (let i=0;i<14;i++){
          const row = document.createElement("section");
          row.setAttribute('data-turn-id','s'+i);
          row.setAttribute('data-turn',i%2?'assistant':'user');
          row.style.height='180px';
          scroller.append(row);
        }
        function render(){
          [...scroller.children].forEach((row,i)=>{
            row.innerHTML = Math.abs(i*180-scroller.scrollTop)<240 ?
              '<div data-message-author-role="'+row.dataset.turn+'">Row '+i+'</div>' : '';
          });
        }
        scroller.scrollTop=950; scroller.onscroll=render; render();
        </script></main>''')
    data = capture()
    assert [m['text'] for m in data['messages']] == [f'Row {i}' for i in range(14)], data
    assert page.evaluate('scroller.scrollTop') == 950
    print('PASS stable shells and viewport-only row bodies')

    load('''<main><div role=feed><div data-index=0 aria-setsize="2">
       <div data-testid="user-message"><p>How?</p></div></div>
       <div data-index=1 aria-setsize="2"><div data-testid="assistant-message"><strong class=sr-only>AI</strong>
       <div class=prose>Like this</div><button>Copy</button></div></div></div>
       <fieldset><div data-testid="chat-input" class="ProseMirror" contenteditable=true></div></fieldset>
       </main>''', 'claude.ai')
    data = capture()
    assert [m['text'] for m in data['messages']] == ['How?', 'Like this'], data
    insert()
    print('PASS Claude')

    load('''<main><div class=conversation-container id=t1>
      <user-query><div class=query-text><p class=query-text-line>One</p><p class=query-text-line>Two</p></div></user-query>
      <model-response><message-content>Old</message-content><div class=presented-response-container>
        <message-content><p>New</p></message-content></div></model-response>
      </div><rich-textarea><div class="ql-editor" contenteditable=true></div></rich-textarea></main>
      <script>document.querySelector(".ql-editor").onpaste = function(e){
        e.preventDefault();this.innerText=e.clipboardData.getData('text/plain')
      }</script>''', 'gemini.google.com')
    data = capture()
    assert [m['text'] for m in data['messages']] == ['One\nTwo', 'New'], data
    insert()
    print('PASS Gemini, selected response, rich paste handler')

    for body, host, reason in [
        ('<main><button data-testid="stop-button">Stop</button><div data-message-author-role="user">Hi</div></main>', 'chatgpt.com', 'reply is still'),
        ('<main></main>', 'chatgpt.com', 'No messages'),
        ('<main><div data-message-author-role="user">Never</div></main>', 'chatgpt.com.example.org', 'Open ChatGPT')]:
        load(body, host)
        try:
            capture()
        except Error as err:
            assert reason in str(err), err
        else:
            raise AssertionError('Expected error')
    print('PASS blocked host, streaming, empty transcript')


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        test(browser.new_page())
        browser.close()
