"""Read-only interpretation of simple accessor expressions; no execution of game code."""
import struct

def pointer_ok(n):
    return isinstance(n,int) and 0x10000 <= n < 0x0000800000000000


def read_ptr(mem, address):
    if not pointer_ok(address):
        return None
    b=mem.read(address,8)
    return struct.unpack('<Q',b)[0] if b is not None and len(b)==8 else None


def hexaddr(n):
    return f'0x{n:016X}' if n is not None else None


def resolve_accessor(mem, start, obj, text_lo, text_hi):
    """Recognize a small set of straight-line accessor shapes; never execute game code.

    Return only if all instructions before an actual RET have been recognized.
    Any other form is a diagnostic-only result.
    """
    pc=start
    rax=None
    rcx=obj
    trace=[]
    seen=set()
    for _ in range(16):
        if pc in seen or not text_lo <= pc < text_hi:
            return None,trace,'unknown or repeated code address'
        seen.add(pc)
        n=min(16,text_hi-pc)
        b=mem.read(pc,n)
        if b is None:
            return None,trace,'unreadable code'
        if b[:1]==b'\xc3':
            trace.append({'address':hexaddr(pc),'operation':'ret'})
            return rax,trace,None
        # Optional compiler-generated jump thunk.
        if b[:1] == b'\xe9' and len(b)>=5:
            target=pc+5+struct.unpack_from('<i',b,1)[0]
            trace.append({'address':hexaddr(pc),'operation':'jmp','target':hexaddr(target)})
            pc=target
            continue
        if b[:1] == b'\xeb' and len(b)>=2:
            target=pc+2+struct.unpack_from('<b',b,1)[0]
            trace.append({'address':hexaddr(pc),'operation':'jmp','target':hexaddr(target)})
            pc=target
            continue
        if b[:3] in (b'\x48\x8b\xc1',b'\x48\x89\xc8'):
            rax=rcx; length=3; op='mov rax,rcx'
        elif b[:2] in (b'\x33\xc0',b'\x31\xc0'):
            rax=0; length=2; op='zero eax'
        elif b[:2] in (b'\x48\x8b', b'\x48\x8d') and len(b)>=3 and b[2] in (0x01,0x41,0x81,0x00,0x40,0x80):
            # mov/lea rax,[rcx or rax + disp]; no general emulator.
            mod=b[2]; src=rcx if (mod&7)==1 else rax
            if not pointer_ok(src):
                return None,trace,'invalid accessor base'
            if mod & 0xC0 == 0x40 and len(b)>=4:
                disp=struct.unpack_from('<b',b,3)[0]; length=4
            elif mod & 0xC0 == 0x80 and len(b)>=7:
                disp=struct.unpack_from('<i',b,3)[0]; length=7
            elif mod & 0xC0 == 0:
                disp=0; length=3
            else:
                return None,trace,'unknown displacement'
            location=src+disp
            if not pointer_ok(location):
                return None,trace,'invalid accessor location'
            rax=read_ptr(mem,location) if b[1]==0x8B else location
            op=f'{"mov" if b[1]==0x8B else "lea"} rax,[{"rcx" if (mod&7)==1 else "rax"}{disp:+#x}]'
            if rax is None:
                return None,trace,'unreadable pointer'
        elif b[:3] in (b'\x48\x83\xc1',b'\x48\x83\xe9') and len(b)>=4:
            d=struct.unpack_from('<b',b,3)[0]
            rcx=rcx+d if b[2]==0xc1 else rcx-d
            length=4; op='adjust rcx'
        elif b[:3] in (b'\x48\x81\xc1',b'\x48\x81\xe9') and len(b)>=7:
            d=struct.unpack_from('<i',b,3)[0]
            rcx=rcx+d if b[2]==0xc1 else rcx-d
            length=7; op='adjust rcx'
        elif b[:1]==b'\x90':
            length=1; op='nop'
        elif b[:4]==b'\xf3\x0f\x1e\xfa':
            length=4; op='endbr64'
        else:
            trace.append({'address':hexaddr(pc),'unknown_bytes':b.hex()})
            return None,trace,'accessor not recognized; requires analysis'
        trace.append({'address':hexaddr(pc),'operation':op,'rax':hexaddr(rax),'rcx':hexaddr(rcx)})
        pc+=length
    return None,trace,'instruction limit'


