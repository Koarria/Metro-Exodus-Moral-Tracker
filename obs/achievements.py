"""Read the per-save achievement_data list on the examined Exodus build.

The three companion IDs are validated against both Steam schemas and
the P04 live report. Negative outcomes still require a test. No write/call into the game.
"""
import struct
from accessor import pointer_ok,read_ptr,hexaddr

ROOT_RVA=0x1696CD0
MANAGER_OFFSET=0x28
VECTOR_OFFSET=0x38
MAX_ENTRIES=8192
SIGNATURES=(
    (0x82C4F7,'488b0dd2a7e600'),
    (0x82C51C,'488b4128488945b04885c07404f0ff4014897110498bd4488b4db0e874a7e4ff'),
    (0x676CC0,'4c8d0d21faae004c8bf9488d5424'),
    (0x676D66,'410fb74f42410fb747408d51013b'),
    (0x676D89,'0fb7c1488d0c40498b473844892c886641ff4742410fb74f42'),
    (0x676EB2,'8b0c01894f04498b'),
    (0x676EEA,'448b040144894708'),
)
MARKERS=(('d1','Wolga'),('d2','Kaspische Wüste'),('a3','Taiga'))
ENDING_MARKERS=('all_good','all_bad','full_band')

def read_achievements(mem,base,string_reader,decode_ok):
    if not decode_ok or not all(mem.read(base+r,len(bytes.fromhex(h)))==bytes.fromhex(h) for r,h in SIGNATURES):
        return {'valid':False,'reason':'Achievement-Codeprüfung fehlgeschlagen'}
    root=read_ptr(mem,base+ROOT_RVA)
    manager=read_ptr(mem,root+MANAGER_OFFSET) if pointer_ok(root) else None
    if not pointer_ok(manager):
        return {'valid':False,'reason':'Achievement-Liste nicht verfügbar'}
    addr=manager+VECTOR_OFFSET
    header=mem.read(addr,12)
    if header is None or len(header)!=12:
        return {'valid':False,'reason':'Achievement-Header nicht lesbar'}
    ptr,cap,count=struct.unpack('<QHH',header)
    if not count<=cap<=MAX_ENTRIES or ((cap or count) and not pointer_ok(ptr)):
        return {'valid':False,'reason':'Ungültige Achievement-Vektorgrenzen'}
    raw=mem.read(ptr,count*12) if count else b''
    if raw is None or len(raw)!=count*12:
        return {'valid':False,'reason':'Achievement-Liste nicht vollständig lesbar'}
    entries=[]
    for h,value,border in struct.iter_unpack('<Iii',raw):
        name=string_reader(mem,base,h)
        entries.append({'name':name,'value':value,'border':border,'handle':f'0x{h:08X}'})
    if (header!=mem.read(addr,12) or (count and raw!=mem.read(ptr,count*12))
            or root!=read_ptr(mem,base+ROOT_RVA) or manager!=read_ptr(mem,root+MANAGER_OFFSET)):
        return {'valid':False,'reason':'Achievement-Liste änderte sich während der Messung'}
    missing=sum(e['name'] is None for e in entries)
    markers={}
    for key in [k for k,_ in MARKERS]+list(ENDING_MARKERS):
        hits=[e for e in entries if e['name']==key]
        # The inspected save records are (0,1). Do not interpret that as
        # a Boolean completion flag: it is the observed value/border pair.
        markers[key]={'present':bool(hits) if not missing else (True if hits else None),
                      'records':hits}
    return {'valid':True,'pointer':hexaddr(ptr),'capacity':cap,'count':count,
            'entries':entries,'unresolved':missing,'markers':markers,
            'warning':'Spielstandbezogene Achievement-Liste; IDs durch Steam-Schemata bestätigt, negativer Kapitelabschluss noch nicht live validiert.'}

def marker_text(achievements,key):
    if not achievements.get('valid'):return 'Nicht lesbar'
    present=achievements.get('markers',{}).get(key,{}).get('present')
    if present is True:return 'Marker gefunden'
    if present is False:return 'Kein Marker'
    return 'Unbekannt'
