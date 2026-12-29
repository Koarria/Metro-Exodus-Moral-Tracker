"""Verified, build-specific read-only ledger and per-save chapter outcomes."""
from __future__ import annotations
import struct
import time

from accessor import pointer_ok, read_ptr, resolve_accessor, hexaddr
from platform_reader import TEXT_LO, TEXT_HI, RDATA_LO, RDATA_HI
from achievements import read_achievements

ROOT_RVA = 0x1696CE0
MANAGER_OFFSET = 0x28
GETTER_SLOT = 0x860
POINTS_OFFSET = 0x3668
POOL_RVA = 0x1696410
LEVEL_OFFSET = 0xF8
LEVEL_SIGNATURES = ((0x919A7, "488b05325360018b88f8000000"),
                    (0x95FC1, "488b05180d60014c8b0de10c60018b88f800000085c9"))
MAX_ENTRIES = 8192
MAX_STRING = 4096
SIGNATURES = {
    'dispatcher_reset': (0xB0E035,'488b05a48cb800488b48284885c97428488b01ff9060080000'),
    'dispatcher_add_check': (0xB0E0C9,'488b05108cb800488b48284885c97427488b01ff9060080000'),
    'points_add': (0x817715,'488d99683600008bfa0fb7530a4d8bf00fb74308ffc2488b'),
    'points_count': (0x817576,'440fb79972360000'),
    'points_load': (0x82C53C,'498dbe68360000'),
    'compare': (0x817693,'488b6c2430438d0c1a4103ce413bcf410f9dc1418b'),
    'pool': (0x817755,'4c8d0db4ece700'),
    'string_storage': (0x5695F6,'488d4f148847136644897710896f0ce8d25cf7ff488b44247845'),
}
def u32(mem,addr):
    b=mem.read(addr,4)
    return struct.unpack('<I',b)[0] if b is not None and len(b)==4 else None

def verify_code(mem,base):
    result={name:mem.read(base+rva,len(bytes.fromhex(h)))==bytes.fromhex(h)
            for name,(rva,h) in SIGNATURES.items()}
    ok=(result['dispatcher_reset'] or result['dispatcher_add_check']) and (result['points_add'] or result['points_load']) and result['points_count']
    return ok,result

def resolve_player(mem,base):
    data={}
    root=read_ptr(mem,base+ROOT_RVA)
    manager=read_ptr(mem,root+MANAGER_OFFSET) if pointer_ok(root) else None
    vtable=read_ptr(mem,manager) if pointer_ok(manager) else None
    getter=read_ptr(mem,vtable+GETTER_SLOT) if pointer_ok(vtable) and base+RDATA_LO<=vtable<base+RDATA_HI else None
    data.update(root=hexaddr(root),manager=hexaddr(manager),manager_vtable=hexaddr(vtable),
                getter=hexaddr(getter),getter_rva=getter-base if pointer_ok(getter) else None)
    if not pointer_ok(getter) or not base+TEXT_LO<=getter<base+TEXT_HI:
        data['problem']='Kein gültiger Spieler-Getter (ggf. Hauptmenü/Ladevorgang).'
        return None,data
    raw=mem.read(getter,min(64,base+TEXT_HI-getter))
    data['getter_bytes_hex']=raw.hex() if raw is not None else None
    player,trace,problem=resolve_accessor(mem,getter,manager,base+TEXT_LO,base+TEXT_HI)
    data['accessor_trace']=trace
    data['accessor_problem']=problem
    data['player']=hexaddr(player)
    if not pointer_ok(player):
        data['problem']='Spieler nicht auflösbar: '+(problem or 'kein aktiver Spieler')
        return None,data
    pv=read_ptr(mem,player)
    data['player_vtable']=hexaddr(pv)
    if not pointer_ok(pv) or not base+RDATA_LO<=pv<base+RDATA_HI:
        data['problem']='Spieler-Vtable außerhalb des erwarteten Bereichs.'
        return None,data
    return player,data

def read_string(mem,base,handle):
    if handle==0:
        return ''
    bank=handle>>24
    offset=handle&0xFFFFFF
    bank_ptr=read_ptr(mem,base+POOL_RVA+bank*8)
    if not pointer_ok(bank_ptr) or offset>0xFFFFFF-0x14:
        return None
    address=bank_ptr+offset
    header=mem.read(address+8,12)
    if header is None or len(header)!=12:
        return None
    refs,_,length,kind,stored_bank=struct.unpack('<IIHBB',header)
    if not 0<refs<0x80000000 or length>MAX_STRING or stored_bank!=bank or offset+0x14+length>=0x1000000:
        return None
    raw=mem.read(address+0x14,length+1)
    if raw is None or len(raw)!=length+1 or raw[-1]!=0:
        return None
    # Confirm the parts that describe the string, not the changing refcount.
    if mem.read(address+0x0C,8)!=header[4:] or read_ptr(mem,base+POOL_RVA+bank*8)!=bank_ptr:
        return None
    try:
        s=raw[:-1].decode('utf-8')
    except UnicodeDecodeError:
        return None
    return s if all(c.isprintable() for c in s) else None

def read_level(mem,base,signatures):
    """Read the string used by the engine's change_map message.

    The value is not yet a verified active-level identifier in all game states.
    """
    if not (signatures.get('pool') and signatures.get('string_storage')):
        return {'valid':False,'reason':'String-Codeprüfung fehlgeschlagen'}
    if not all(mem.read(base+rva,len(bytes.fromhex(h)))==bytes.fromhex(h)
               for rva,h in LEVEL_SIGNATURES):
        return {'valid':False,'reason':'Level-Codeprüfung fehlgeschlagen'}
    root=read_ptr(mem,base+ROOT_RVA)
    if not pointer_ok(root):
        return {'valid':False,'reason':'Keine Spielwurzel'}
    handle=u32(mem,root+LEVEL_OFFSET)
    if not handle:
        return {'valid':False,'reason':'Leere oder nicht lesbare Levelkennung'}
    name=read_string(mem,base,handle)
    if not name or len(name)>1024:
        return {'valid':False,'reason':'Levelstring nicht auflösbar','handle':f'0x{handle:08X}'}
    if root!=read_ptr(mem,base+ROOT_RVA) or handle!=u32(mem,root+LEVEL_OFFSET):
        return {'valid':False,'reason':'Level wechselte während der Messung'}
    return {'valid':True,'raw':name,'handle':f'0x{handle:08X}'}

def read_points(mem,base,player,decode_strings=True):
    a=player+POINTS_OFFSET
    header=mem.read(a,12)
    if header is None or len(header)!=12:return {'valid':False,'reason':'Punkteliste nicht lesbar'}
    ptr,cap,count=struct.unpack('<QHH',header)
    result={'pointer':hexaddr(ptr),'capacity':cap,'count':count,'valid':False}
    if count>cap or cap>MAX_ENTRIES or ((cap or count) and not pointer_ok(ptr)):
        return dict(result,reason='Ungültige Vektorgrenzen')
    raw=mem.read(ptr,count*8) if count else b''
    if raw is None or len(raw)!=count*8:
        return dict(result,reason='Punktedaten nicht vollständig lesbar')
    records=[]
    for i,(points,handle) in enumerate(struct.iter_unpack('<iI',raw)):
        if abs(points)>100000:
            return dict(result,reason='Unplausibler Punktwert; kein Ergebnis')
        comment=read_string(mem,base,handle) if decode_strings else None
        records.append({'index':i,'points':points,'comment':comment,'handle':f'0x{handle:08X}'})
    if mem.read(a,12)!=header or (count and mem.read(ptr,count*8)!=raw):
        return dict(result,reason='Punkteliste änderte sich während der Messung')
    # A missing comment does not invalidate the independently verified signed sum.
    return dict(result,valid=True,records=records,sum=sum(r['points'] for r in records),
                unresolved_comments=sum(r['comment'] is None for r in records),
                warning='Null Einträge: kann auch ein noch nicht vollständig geladener Spielstand sein' if not count else None)

def capture(mem,base):
    mem.ensure_alive()
    gate,signatures=verify_code(mem,base)
    data={'signatures':signatures,'code_verified':gate}
    if not (gate and signatures['pool'] and signatures['string_storage']):
        data['problem']='Laufzeit-Codeprüfung fehlgeschlagen (kein falscher Punktwert angezeigt).'
        return data
    data['level']=read_level(mem,base,signatures)
    player,chain=resolve_player(mem,base)
    data['chain']=chain
    if player is None:return data
    data['points']=read_points(mem,base,player,False)
    data['achievement_data']=read_achievements(mem,base,read_string,signatures['pool'] and signatures['string_storage'])
    # Reject data if the active player changed while records were read.
    second,_=resolve_player(mem,base)
    second_level=read_level(mem,base,signatures)
    if second_level!=data['level']:
        data['level']={'valid':False,'reason':'Level wechselte während der Messung'}
        data['points']={'valid':False,'reason':'Level wechselte während der Messung'}
        data.pop('achievement_data',None)
    if second!=player:
        data['points']={'valid':False,'reason':'Spieler wechselte während der Messung'}
        data.pop('achievement_data',None)
    mem.ensure_alive()
    return data

def stable_capture(mem,base,attempts=4):
    last=None
    for _ in range(attempts):
        data=capture(mem,base)
        pts=data.get('points',{})
        if pts.get('valid') and data.get('level',{}).get('valid'):
            signature=(data['chain'].get('player'),data.get('level'),pts['pointer'],[(r['points'],r['handle'],r['comment']) for r in pts['records']], data.get('achievement_data',{}))
            if last==signature:
                data['stable']=True
                return data
            last=signature
        else:last=None
        time.sleep(.15)
    data['stable']=False
    if data.get('points',{}).get('valid'):
        data['points']['valid']=False
        data['points']['reason']='Keine zwei identischen Momentaufnahmen'
    return data

