"""Optional actual Chromium smoke test. Run with Python Playwright installed."""
import os, sys, threading
from playwright.sync_api import sync_playwright, expect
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
            expect(page.locator('#counter')).to_contain_text('15/16',timeout=8000)
            assert page.locator('#counter span').count()==5
            expect(page.locator('body')).to_have_css('background-color','rgba(0, 0, 0, 0)')
            assert all((span.bounding_box()['x']+span.bounding_box()['width'])<=1280 for span in page.locator('#counter span').all())
            store.publish(dict(connected=True,score=15,target=16,estimated=False,chapters=1))
            store.configure(sanitize({'text1':'<b>Neu</b>','text2':'','text3':'Ende','visible':[True,False,True,True,True],'color':'#15eab0','size':72,'outline':False,'align':'right','bold':False}))
            expect(page.locator('#counter')).to_contain_text('<b>Neu</b>',timeout=8000)
            assert page.locator('#counter span').all_text_contents()==['<b>Neu</b>','1/3','Ende']
            assert page.locator('#counter b').count()==0
            expect(page.locator('#counter')).to_have_css('color','rgb(21, 234, 176)')
            expect(page.locator('#counter')).to_have_css('font-size','72px')
            # New Chromium versions serialize flex-end as flow-end. Check actual geometry.
            edge=page.locator('#counter span').last.bounding_box()
            outer=page.locator('#counter').bounding_box()
            assert abs(edge['x']+edge['width']-(outer['x']+outer['width']-8))<=2
            assert page.url==url
            store.configure(sanitize({'visible':[False]*5}))
            expect(page.locator('#counter')).to_be_hidden(timeout=8000)
            store.configure(sanitize({}));store.publish(dict(connected=True,score=-50,target=1,estimated=False,chapters=0))
            expect(page.locator('#counter')).to_contain_text('-50/1',timeout=8000)
            if os.environ.get('OBS_PREVIEW_PATH'):
                page.screenshot(path=os.environ['OBS_PREVIEW_PATH'],omit_background=True)
            server.shutdown()
            expect(page.locator('#counter')).to_be_hidden(timeout=5000)
            browser.close()
    finally:server.shutdown();server.server_close();thread.join(timeout=3)
    print('Chromium: fixed URL, live settings, five fields, transparent background and connection loss passed.')
if __name__=='__main__':main()
