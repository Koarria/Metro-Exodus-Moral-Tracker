"""Optional actual Chromium smoke test. Run with Python Playwright installed."""
import os, sys, threading
from playwright.sync_api import sync_playwright
from obs_server import Store,Server,HOST
from obs_settings import sanitize
def main():
    store=Store(sanitize({'text1':'Moralpunkte:','text2':'· Kapitel:','text3':'Test'}))
    server=Server(store,0)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://{HOST}:{server.server_port}/obs'
    try:
        with sync_playwright() as pw:
            options = {'channel':'msedge'} if sys.platform=='win32' else {'executable_path':os.environ.get('CHROMIUM_PATH','/usr/bin/chromium')}
            browser=pw.chromium.launch(**options)
            page=browser.new_page(viewport={'width':1280,'height':160})
            page.goto(url)
            store.publish(dict(connected=True,score=15,target=16,estimated=False,chapters=1))
            page.wait_for_function("document.querySelector('#counter').innerText.includes('15/16')")
            assert page.locator('#counter span').count()==5
            assert page.locator('body').evaluate("(el)=>getComputedStyle(el).backgroundColor")=='rgba(0, 0, 0, 0)'
            assert page.locator('#counter').evaluate("(el)=>el.scrollWidth<=el.clientWidth")
            store.configure(sanitize({'text1':'<b>Neu</b>','text2':'','text3':'Ende','visible':[True,False,True,True,True],'color':'#15eab0','size':72,'outline':False,'align':'right','bold':False}))
            page.wait_for_function("document.querySelector('#counter').innerText.includes('<b>Neu</b>')")
            assert page.locator('#counter span').all_text_contents()==['<b>Neu</b>','1/3','Ende']
            assert page.locator('#counter b').count()==0
            assert page.locator('#counter').evaluate("(el)=>getComputedStyle(el).color")=='rgb(21, 234, 176)'
            assert page.locator('#counter').evaluate("(el)=>getComputedStyle(el).fontSize")=='72px'
            assert page.locator('#counter').evaluate("(el)=>getComputedStyle(el).justifyContent")=='flex-end'
            assert page.url==url
            store.configure(sanitize({'visible':[False]*5}))
            page.wait_for_function("document.querySelector('#counter').hidden")
            store.configure(sanitize({}));store.publish(dict(connected=True,score=-50,target=1,estimated=False,chapters=0))
            page.wait_for_function("document.querySelector('#counter').innerText.includes('-50/1')")
            if os.environ.get('OBS_PREVIEW_PATH'):
                page.screenshot(path=os.environ['OBS_PREVIEW_PATH'],omit_background=True)
            server.shutdown()
            page.wait_for_function("document.querySelector('#counter').hidden",timeout=5000)
            browser.close()
    finally:server.shutdown();server.server_close();thread.join(timeout=3)
    print('Chromium: fixed URL, live settings, five fields, transparent background and connection loss passed.')
if __name__=='__main__':main()
