"""Sanitized global presentation configuration; only local settings are persisted."""
import json, os, re, tempfile
from pathlib import Path
FONTS=('Segoe UI','Arial','Calibri','Verdana','Tahoma','Impact','Consolas','Georgia','Times New Roman','sans-serif')
DEFAULT={'text1':'Moralpunkte:','text2':'· Kapitel:','text3':'','visible':[True]*5,'color':'#ffffff',
         'size':52,'font':'Segoe UI','bold':True,'outline':True,'outline_color':'#000000',
         'outline_width':2,'shadow':False,'align':'left','gap':10,'hide_unavailable':False}
def sanitize(raw):
    raw=raw if isinstance(raw,dict) else {}
    result=dict(DEFAULT);result['visible']=DEFAULT['visible'].copy()
    for key in ('text1','text2','text3'):
        if isinstance(raw.get(key),str):
            result[key]=' '.join(raw[key].split())[:100]
    for key in ('color','outline_color'):
        if isinstance(raw.get(key),str) and re.fullmatch(r'#[0-9a-fA-F]{6}',raw[key]):
            result[key]=raw[key].lower()
    for key,lo,hi in [('size',16,160),('outline_width',0,8),('gap',0,48)]:
        try:
            val=int(raw.get(key,DEFAULT[key]))
            if lo<=val<=hi: result[key]=val
        except (ValueError,TypeError,OverflowError): pass
    for key in ('bold','outline','shadow','hide_unavailable'):
        if isinstance(raw.get(key),bool):result[key]=raw[key]
    if raw.get('font') in FONTS:result['font']=raw['font']
    if raw.get('align') in ('left','center','right'):result['align']=raw['align']
    visible=raw.get('visible')
    if isinstance(visible,list) and len(visible)==5 and all(type(x) is bool for x in visible):
        result['visible']=visible.copy()
    return result
def config_path():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'MetroExodusMoralTracker' / 'obs-settings.json'
def load_settings(path):
    try:
        if path.stat().st_size>32768:return sanitize({})
        return sanitize(json.loads(path.read_text(encoding='utf-8')))
    except (OSError,ValueError):return sanitize({})
def save_settings(path,settings):
    path.parent.mkdir(parents=True,exist_ok=True)
    name=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as out:
            name=out.name;json.dump(sanitize(settings),out,ensure_ascii=False,indent=2)
        os.replace(name,path)
    finally:
        if name:
            try:os.unlink(name)
            except FileNotFoundError:pass

def display_parts(settings,values):
    score=values['score'];target=values['target'];chapters=values['chapters']
    ratio='—/—' if score is None or target is None else f"{score}/{'≈' if values['estimated'] else ''}{target}"
    parts=[settings['text1'],ratio,settings['text2'],'—/3' if chapters is None else f"{chapters}/3",settings['text3']]
    if settings['hide_unavailable'] and not values['connected']:return []
    return [v for i,v in enumerate(parts) if settings['visible'][i] and v]
