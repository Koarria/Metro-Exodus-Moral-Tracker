"""Metro Exodus OBS-only desktop configuration and local browser source."""
from __future__ import annotations
import json,sys,struct,threading,time,tkinter as tk,webbrowser
from pathlib import Path
from tkinter import ttk,messagebox,colorchooser
from urllib.request import urlopen
from obs_model import EMPTY,Debounce
from obs_settings import DEFAULT,FONTS,sanitize,load_settings,save_settings,config_path,display_parts
from obs_server import HOST,PORT,Server,Store
from exodus_reader import stable_capture
from platform_reader import EXPECTED_SHA,pids,main_module
from win_read import WinMemory,sha256_file

BG='#171c1d'; PANEL='#202829'; FG='#e9efed'; MUTED='#a9b8b4'; GREEN='#b5e38a'
class Reader(threading.Thread):
    def __init__(self,store,stop):
        super().__init__(daemon=True);self.store=store;self.stop=stop;self.status='Warte auf Metro Exodus …'
    def run(self):
        mem=None;filter=Debounce()
        try:
            while not self.stop.is_set():
                try:
                    if mem is None:
                        ids=pids()
                        if len(ids)!=1:
                            self.status='Warte auf Metro Exodus …' if not ids else 'Bitte nur eine Spielinstanz starten.'
                            self.store.publish(EMPTY);self.stop.wait(2);continue
                        self.status='Prüfe Spielversion …'
                        mem=WinMemory(ids[0])
                        if sha256_file(mem.path)!=EXPECTED_SHA:
                            self.status='Spielversion nicht unterstützt.'
                            mem.close();mem=None;self.store.publish(EMPTY);self.stop.wait(5);continue
                        base=main_module(mem);filter=Debounce()
                    sample=stable_capture(mem,base)
                    values=filter.accept(sample,mem.pid,time.monotonic())
                    self.store.publish(values)
                    self.status='Mit Metro verbunden' if values['connected'] else 'Warte auf aktuellen Spielstand …'
                    self.stop.wait(.55)
                except (OSError,ValueError,RuntimeError,struct.error):
                    if mem is not None:mem.close();mem=None
                    self.store.publish(EMPTY);self.status='Warte auf Metro Exodus …';self.stop.wait(2)
        finally:
            if mem is not None:mem.close()
            self.store.publish(EMPTY)

class App:
    def __init__(self,root,*,port=PORT,path=None,start_reader=True):
        self.root=root;self.path=Path(path) if path is not None else config_path();self.settings=load_settings(self.path)
        self.store=Store(self.settings);self.server=Server(self.store,port)
        self.url=f'http://{HOST}:{self.server.server_port}/obs'
        self.stop=threading.Event();self.closed=False;self.save_job=None
        self.server_thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.1},daemon=True)
        self.server_thread.start()
        self.reader=Reader(self.store,self.stop) if start_reader else None
        root.title('Metro Exodus – OBS');root.configure(bg=BG);root.minsize(630,550)
        root.protocol('WM_DELETE_WINDOW',self.close)
        panel=tk.Frame(root,bg=BG,padx=16,pady=14);panel.pack(fill='both',expand=True)
        def label(parent,text='',**kw):
            options=dict(text=text,bg=parent['bg'],fg=FG,anchor='w',font=('Segoe UI',10));options.update(kw)
            return tk.Label(parent,**options)
        def section(text):
            frame=tk.Frame(panel,bg=PANEL,padx=12,pady=10);frame.pack(fill='x',pady=(0,8))
            label(frame,text,fg=GREEN,font=('Segoe UI',11,'bold')).pack(fill='x',pady=(0,6))
            return frame
        # The configuration UI is separate from the captured browser page.
        src=section('OBS-Browserquelle')
        label(src,'Diese Adresse einmal in OBS eintragen. Änderungen erscheinen automatisch.',wraplength=620).pack(fill='x')
        row=tk.Frame(src,bg=PANEL);row.pack(fill='x',pady=(6,0))
        self.address=tk.StringVar(value=self.url)
        ttk.Entry(row,textvariable=self.address,state='readonly').pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='URL kopieren',command=self.copy).pack(side='left',padx=(8,0))
        ttk.Button(row,text='Im Browser öffnen',command=lambda:webbrowser.open(self.url)).pack(side='left',padx=(6,0))
        fields=section('Anzeigefelder · Reihenfolge in OBS')
        table=tk.Frame(fields,bg=PANEL);table.pack(fill='x');table.columnconfigure(2,weight=1)
        self.texts={k:tk.StringVar(value=self.settings[k]) for k in ('text1','text2','text3')}
        self.visible=[tk.BooleanVar(value=b) for b in self.settings['visible']]
        self.live_ratio=tk.StringVar(value='—/—');self.live_chapters=tk.StringVar(value='—/3')
        captions=[('Text 1','text1'),('Moralpunkte','ratio'),('Text 2','text2'),('Kapitel-Ausgänge','chapters'),('Text 3','text3')]
        for i,(caption,key) in enumerate(captions):
            ttk.Checkbutton(table,variable=self.visible[i]).grid(row=i,column=0,padx=(0,5),pady=3,sticky='w')
            label(table,caption).grid(row=i,column=1,padx=(0,12),pady=3,sticky='w')
            if key in self.texts:
                ttk.Entry(table,textvariable=self.texts[key],validate='key',
                          validatecommand=(root.register(lambda t:len(t)<=100),'%P')).grid(row=i,column=2,pady=3,sticky='ew')
            else:
                label(table,textvariable=self.live_ratio if key=='ratio' else self.live_chapters,fg=MUTED).grid(row=i,column=2,pady=3,sticky='w')
        style=section('Gestaltung')
        controls=tk.Frame(style,bg=PANEL);controls.pack(fill='x')
        controls.columnconfigure(1,weight=1)
        self.colors={k:self.settings[k] for k in ('color','outline_color')}
        self.swatches={}
        for i,(key,text) in enumerate((('color','Schriftfarbe'),('outline_color','Konturfarbe'))):
            self.swatches[key]=tk.Label(controls,bg=self.colors[key],width=3,relief='solid',borderwidth=1)
            self.swatches[key].grid(row=i,column=0,padx=(0,6),sticky='w',pady=3)
            ttk.Button(controls,text=text,command=lambda k=key:self.choose_color(k)).grid(row=i,column=1,sticky='w',pady=3)
        self.font=tk.StringVar(value=self.settings['font']);self.size=tk.StringVar(value=str(self.settings['size']))
        self.width=tk.StringVar(value=str(self.settings['outline_width']));self.gap=tk.StringVar(value=str(self.settings['gap']))
        self.align=tk.StringVar(value={'left':'Links','center':'Mitte','right':'Rechts'}[self.settings['align']])
        self.bold=tk.BooleanVar(value=self.settings['bold']);self.outline=tk.BooleanVar(value=self.settings['outline'])
        self.shadow=tk.BooleanVar(value=self.settings['shadow']);self.hide=tk.BooleanVar(value=self.settings['hide_unavailable'])
        label(controls,'Schriftart').grid(row=0,column=2,sticky='w',padx=(10,5))
        ttk.Combobox(controls,textvariable=self.font,values=FONTS,state='readonly',width=16).grid(row=0,column=3,sticky='ew')
        label(controls,'Größe (px)').grid(row=1,column=2,sticky='w',padx=(10,5))
        ttk.Spinbox(controls,from_=16,to=160,width=6,textvariable=self.size,increment=2).grid(row=1,column=3,sticky='w')
        label(controls,'Kontur (px)').grid(row=2,column=0,columnspan=2,sticky='w',padx=(0,65))
        ttk.Spinbox(controls,from_=0,to=8,width=6,textvariable=self.width).grid(row=2,column=1,sticky='e')
        label(controls,'Abstand (px)').grid(row=2,column=2,sticky='w',padx=(10,5))
        ttk.Spinbox(controls,from_=0,to=48,width=6,textvariable=self.gap).grid(row=2,column=3,sticky='w')
        label(controls,'Ausrichtung').grid(row=3,column=0,columnspan=2,sticky='w',pady=(5,0))
        ttk.Combobox(controls,values=('Links','Mitte','Rechts'),textvariable=self.align,state='readonly',width=8).grid(row=3,column=3,sticky='w',pady=(5,0))
        opt=tk.Frame(style,bg=PANEL);opt.pack(fill='x',pady=(6,0))
        for title,var in [('Fett',self.bold),('Kontur',self.outline),('Schatten',self.shadow)]:
            ttk.Checkbutton(opt,text=title,variable=var).pack(side='left',padx=(0,10))
        ttk.Checkbutton(style,text='Ohne Spielverbindung ausblenden',variable=self.hide).pack(anchor='w',pady=(4,0))
        preview=section('Vorschau · Beispielwerte')
        self.preview=tk.Label(preview,bg='#111516',fg=FG,padx=8,pady=10,wraplength=560,anchor='w',justify='left')
        self.preview.pack(fill='x')
        self.status=tk.StringVar(value='Warte auf Metro Exodus …')
        footer=tk.Frame(panel,bg=BG);footer.pack(fill='x')
        label(footer,textvariable=self.status,fg=MUTED).pack(side='left',fill='x',expand=True)
        ttk.Button(footer,text='Standardwerte',command=self.reset).pack(side='right',padx=(6,0))
        ttk.Button(footer,text='Beenden',command=self.close).pack(side='right')
        for var in [*self.texts.values(),*self.visible,self.font,self.size,self.width,self.gap,self.align,self.bold,self.outline,self.shadow,self.hide]:
            var.trace_add('write',self.changed)
        self.refresh_preview()
        if self.reader:self.reader.start()
        root.after(250,self.refresh_status)
    def copy(self):
        self.root.clipboard_clear();self.root.clipboard_append(self.url)
    def choose_color(self,key):
        _,color=colorchooser.askcolor(color=self.colors[key],parent=self.root)
        if color:
            self.colors[key]=color;self.swatches[key].configure(bg=color);self.changed()
    def read_settings(self):
        return sanitize({**{k:v.get() for k,v in self.texts.items()},'visible':[v.get() for v in self.visible],
                         **self.colors,'font':self.font.get(),'size':self.size.get(),'outline_width':self.width.get(),
                         'gap':self.gap.get(),'align':{'Links':'left','Mitte':'center','Rechts':'right'}[self.align.get()],
                         'bold':self.bold.get(),'outline':self.outline.get(),'shadow':self.shadow.get(),'hide_unavailable':self.hide.get()})
    def changed(self,*_):
        if self.closed:return
        self.settings=self.read_settings();self.store.configure(self.settings)
        self.refresh_preview()
        if self.save_job:self.root.after_cancel(self.save_job)
        self.save_job=self.root.after(500,self.save)
    def refresh_preview(self):
        s=self.settings
        text=' '.join(display_parts(s,dict(connected=True,score=15,target=16,estimated=False,chapters=1)))
        self.preview.configure(text=text or ' ',fg=s['color'],font=(s['font'],-min(s['size'],36),'bold' if s['bold'] else 'normal'),
                               anchor={'left':'w','center':'center','right':'e'}[s['align']])
    def save(self):
        self.save_job=None
        try:save_settings(self.path,self.settings)
        except OSError:self.status.set('Einstellungen konnten nicht gespeichert werden.')
    def reset(self):
        s=sanitize({})
        for k,var in self.texts.items():var.set(s[k])
        for var,b in zip(self.visible,s['visible']):var.set(b)
        for k in self.colors:self.colors[k]=s[k];self.swatches[k].configure(bg=s[k])
        for var,value in [(self.font,s['font']),(self.size,str(s['size'])),(self.width,str(s['outline_width'])),(self.gap,str(s['gap'])),
                          (self.align,'Links'),(self.bold,s['bold']),(self.outline,s['outline']),(self.shadow,s['shadow']),(self.hide,s['hide_unavailable'])]:
            var.set(value)
        self.changed()
    def refresh_status(self):
        if self.closed:return
        with self.store.lock:
            values=self.store.values if time.monotonic()-self.store.updated<5 else EMPTY
        score,target,chapters=values['score'],values['target'],values['chapters']
        self.live_ratio.set('—/—' if score is None else f"{score}/{'≈' if values['estimated'] else ''}{target}")
        self.live_chapters.set('—/3' if chapters is None else f'{chapters}/3')
        if self.reader:self.status.set(self.reader.status)
        self.root.after(250,self.refresh_status)
    def close(self):
        if self.closed:return
        self.closed=True
        if self.save_job:self.root.after_cancel(self.save_job)
        self.save();self.stop.set();self.server.shutdown();self.server.server_close()
        self.root.destroy()

def self_test():
    import tempfile
    root=tk.Tk();root.withdraw();app=None
    with tempfile.TemporaryDirectory() as tmp:
        try:
            app=App(root,port=0,path=Path(tmp)/'settings.json',start_reader=False)
            root.update_idletasks()
            def get():
                with urlopen(app.url.replace('/obs','/state'),timeout=3) as r:return json.load(r)
            url=app.url
            app.store.publish(dict(connected=True,score=-5,target=16,estimated=False,chapters=2))
            assert get()['parts']==['Moralpunkte:','-5/16','· Kapitel:','2/3']
            for i in range(5):app.visible[i].set(False)
            assert get()['parts']==[]
            for i in range(5):app.visible[i].set(True)
            app.texts['text1'].set('A');app.texts['text2'].set('B');app.texts['text3'].set('C')
            app.colors['color']='#00ffaa';app.size.set('64');app.changed()
            assert get()['parts']==['A','-5/16','B','2/3','C']
            assert get()['style']['color']=='#00ffaa' and get()['style']['size']==64 and app.url==url
            app.save();assert load_settings(app.path)['text3']=='C'
            app.hide.set(True);app.store.publish(EMPTY);assert get()['parts']==[]
            return 0
        finally:
            if app:app.close()
            else:root.destroy()
def main():
    if '--self-test' in sys.argv:return self_test()
    if sys.platform!='win32' or struct.calcsize('P')!=8:
        raise RuntimeError('64-Bit-Windows erforderlich.')
    root=tk.Tk()
    try:app=App(root)
    except OSError as err:
        root.withdraw()
        messagebox.showerror('Metro Exodus OBS','Der lokale Port 8766 ist belegt oder nicht verfügbar.\nBitte eine eventuell bereits gestartete OBS-Variante schließen.\n\n'+str(err),parent=root)
        root.destroy();return 1
    root.mainloop();return 0
if __name__=='__main__':sys.exit(main())
