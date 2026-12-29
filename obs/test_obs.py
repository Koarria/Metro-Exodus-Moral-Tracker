import json, tempfile, threading, time, unittest, struct, http.client
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from obs_model import sample_values,Debounce,EMPTY
from obs_settings import sanitize,display_parts,save_settings,load_settings
from obs_server import Store,Server,HOST
from exodus_reader import stable_capture,SIGNATURES,LEVEL_SIGNATURES,ROOT_RVA,MANAGER_OFFSET,GETTER_SLOT,POINTS_OFFSET,POOL_RVA,LEVEL_OFFSET
import achievements
BASE=0x140000000; ROOT=0x20000000; MGR=0x21000000; PLAYER=0x22000000
POINTS=0x23000000; BANK=0x25000000; AR=0x26000000; AM=0x27000000; AL=0x28000000
class Fake:
    def __init__(self):self.data={}
    def write(self,a,b):self.data.update((a+i,v) for i,v in enumerate(b))
    def pack(self,a,fmt,*args):self.write(a,struct.pack(fmt,*args))
    def read(self,a,n):
        try:return bytes(self.data[a+i] for i in range(n))
        except KeyError:return None
    def ensure_alive(self):pass
def string(m,h,s):
    raw=s.encode();m.pack(BASE+POOL_RVA+(h>>24)*8,'<Q',BANK)
    m.pack(BANK+(h&0xffffff)+8,'<IIHBB',1,0,len(raw),0,h>>24)
    m.write(BANK+(h&0xffffff)+0x14,raw+b'\0')
def fixture(level='m3/12_valley',values=(10,-5),markers=('d1','d2')):
    m=Fake()
    for r,h in list(SIGNATURES.values())+list(LEVEL_SIGNATURES)+list(achievements.SIGNATURES):m.write(BASE+r,bytes.fromhex(h))
    m.pack(BASE+ROOT_RVA,'<Q',ROOT);m.pack(ROOT+MANAGER_OFFSET,'<Q',MGR)
    v=BASE+0x1050000;p=BASE+0x1052000;g=BASE+0x2000
    m.pack(MGR,'<Q',v);m.pack(v+GETTER_SLOT,'<Q',g);m.pack(MGR+0x18,'<Q',PLAYER);m.pack(PLAYER,'<Q',p)
    m.write(g,b'\x48\x8b\x41\x18\xc3'+b'\x90'*59)
    m.pack(ROOT+LEVEL_OFFSET,'<I',0x02000400);string(m,0x02000400,level)
    m.pack(PLAYER+POINTS_OFFSET,'<QHH',POINTS,max(16,len(values)),len(values))
    for i,value in enumerate(values):m.pack(POINTS+i*8,'<iI',value,0)
    m.pack(BASE+achievements.ROOT_RVA,'<Q',AR);m.pack(AR+0x28,'<Q',AM)
    m.pack(AM+0x38,'<QHH',AL,16,len(markers))
    for i,key in enumerate(markers):
        h=0x02000800+i*256;string(m,h,key);m.pack(AL+i*12,'<Iii',h,0,1)
    return m
class Tests(unittest.TestCase):
    def test_real_reader(self):
        m=fixture();s=stable_capture(m,BASE)
        self.assertEqual(sample_values(s),dict(connected=True,score=5,target=16,estimated=False,chapters=2))
        m.pack(PLAYER+POINTS_OFFSET,'<QHH',POINTS,16,1)
        self.assertEqual(sample_values(stable_capture(m,BASE))['score'],10)
        m.write(BASE+LEVEL_SIGNATURES[0][0],b'\xcc')
        self.assertEqual(sample_values(stable_capture(m,BASE)),EMPTY)
    def test_maps(self):
        for level,values,markers,score,target,count in [
            ('m3/06_bridge',(-50,5),(),-45,1,0),('m3/08_desert',(1,)*25,('d1',),25,70,1),
            ('m3/12_valley',(10,10),('d1','d2'),20,16,2),('m3/14_outro',(20,),('d1','d2','a3','all_good','full_band'),None,None,3)]:
            s=sample_values(stable_capture(fixture(level,values,markers),BASE))
            self.assertEqual((s['score'],s['target'],s['chapters']),(score,target,count))
        self.assertEqual(sample_values(stable_capture(fixture('m3/08_desert',(10,5),('d1',)),BASE)),EMPTY)
        self.assertEqual(sample_values(stable_capture(fixture('m3/12_valley',(1,1),('d1','d2')),BASE)),EMPTY)
        self.assertEqual(sample_values(stable_capture(fixture('dlc/unknown',(),()),BASE)),EMPTY)
    def test_debounce(self):
        d=Debounce();s=stable_capture(fixture(),BASE)
        self.assertEqual(d.accept(s,1,0),EMPTY);self.assertEqual(d.accept(s,1,2),EMPTY)
        self.assertEqual(d.accept(s,1,3)['chapters'],2)
        self.assertEqual(d.accept({},1,3.1),EMPTY);self.assertEqual(d.accept(s,1,3.2),EMPTY)
        self.assertEqual(d.accept(s,2,6),EMPTY)
    def test_fields(self):
        state=dict(connected=True,score=-5,target=70,estimated=True,chapters=2)
        base=sanitize(dict(text1='A',text2='B',text3='C'))
        self.assertEqual(display_parts(base,state),['A','-5/≈70','B','2/3','C'])
        for idx in range(5):
            s=sanitize(base);s['visible'][idx]=False
            self.assertEqual(len(display_parts(s,state)),4)
        self.assertEqual(display_parts(sanitize({'visible':[False]*5}),state),[])
        self.assertEqual(display_parts(sanitize({'hide_unavailable':True}),EMPTY),[])
    def test_settings(self):
        s=sanitize(dict(color='bad',size='9999',font='oops',text1='  A\n B ',visible=[True]))
        self.assertEqual((s['color'],s['size'],s['font'],s['text1'],s['visible']),('#ffffff',52,'Segoe UI','A B',[True]*5))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';save_settings(p,s);self.assertEqual(load_settings(p),s)
            p.write_text('{');self.assertEqual(load_settings(p),sanitize({}))
    def test_http(self):
        store=Store(sanitize({}));server=Server(store,0)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        url=f'http://{HOST}:{server.server_port}'
        try:
            self.assertEqual(server.server_address[0],HOST)
            def get():
                with urlopen(url+'/state',timeout=3) as r:
                    self.assertEqual(r.headers['Cache-Control'],'no-store');return json.load(r)
            store.publish(dict(connected=True,score=5,target=16,estimated=False,chapters=1))
            self.assertEqual(get()['parts'][1],'5/16')
            store.configure(sanitize({'text1':'<script>','text2':'','text3':'X','visible':[True,False,True,True,True],'color':'#ff00aa','size':80}))
            self.assertEqual(get()['parts'],['<script>','1/3','X']);self.assertEqual(get()['style']['color'],'#ff00aa')
            self.assertEqual(set(get()),{'parts','style','connected'})
            conn=http.client.HTTPConnection(HOST,server.server_port,timeout=3);conn.request('GET','/state',headers={'Host':'evil.example'})
            self.assertEqual(conn.getresponse().status,403);conn.close()
            conn=http.client.HTTPConnection(HOST,server.server_port,timeout=3);conn.request('POST','/state',body='{}')
            self.assertEqual(conn.getresponse().status,405);conn.close()
            store.updated=time.monotonic()-6
            self.assertFalse(get()['connected'])
        finally:server.shutdown();server.server_close();t.join()
if __name__=='__main__':unittest.main()
