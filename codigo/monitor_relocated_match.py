"""Bounded read-only runtime observation of an already located Project64 RAM.

No UI input, process writes, scheduling or background persistence. Stores first,
last and any failed sample; emits compact status for every observation.
"""
from pathlib import Path
import ctypes as C,json,struct,sys,time
ROOT=Path(__file__).resolve().parent
code_size=json.loads((ROOT/'rom_inventory.json').read_text())['code_size']
signature=(ROOT/'game.bin').read_bytes()[code_size+0x60:code_size+0x80]
pid,host=int(sys.argv[1]),int(sys.argv[2],0)
seconds=int(sys.argv[3]) if len(sys.argv)>3 else 180
assert 1<=seconds<=600
k=C.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.OpenProcess.restype=C.c_void_p
k.ReadProcessMemory.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
k.CloseHandle.argtypes=[C.c_void_p]
h=k.OpenProcess(0x410,False,pid)
if not h:raise C.WinError(C.get_last_error())
start=time.monotonic();samples=[];baseline=None
try:
    while True:
        buffer=C.create_string_buffer(0x800000);read=C.c_size_t()
        if not k.ReadProcessMemory(h,C.c_void_p(host),buffer,len(buffer),C.byref(read)) or read.value!=len(buffer):
            raise C.WinError(C.get_last_error())
        raw=buffer.raw;ram=bytearray(len(raw))
        for n in range(4):ram[n::4]=raw[3-n::4]
        # Source-byte signature used by read_ram.py; reject a changed mapping.
        assert ram[0x82b80:0x82ba0]==signature, 'RDRAM signature changed'
        elapsed=round(time.monotonic()-start,2)
        count=ram[0x8fd8c];base=0x418000;stride=0x32c
        bad_pages=[]
        for page in range(508):
            ptr=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
            if ptr and (ptr%4096 or ptr>=0x400000):bad_pages.append({'page':page,'pointer':hex(ptr)})
        fault=struct.unpack_from('>I',ram,0x2be04)[0]
        entry=ram[0x3330:0x3334].hex()
        xyz=[struct.unpack_from('>3f',ram,base+n*stride+0x14) for n in range(16)]
        states=[struct.unpack_from('>I',ram,base+n*stride)[0] for n in range(78)]
        state_ptrs=[struct.unpack_from('>I',ram,base+n*stride+0x31c)[0] for n in range(16)]
        errors=[]
        if bad_pages:errors.append('Invalid guest code-page pointer')
        if fault:errors.append('Guest OS fault context present')
        if entry!='27bdffd8':errors.append('Graphics-task entry altered')
        if any(ram[0xcc2d0:0xd1548]):errors.append('Old actor pool contains writes')
        if states[77]:errors.append('Sentinel actor became active')
        if count==16 and (len(set(state_ptrs))!=16 or any(not 0x80000000<=p<0x80800000 for p in state_ptrs)):
            errors.append('Participant state pointers invalid or aliased')
        if baseline is None:
            baseline=xyz;(ROOT/'capacity77-v2-monitor-first-ram.bin').write_bytes(ram)
        status={'elapsed_seconds':elapsed,'participants':count,'active_actors':sum(bool(v) for v in states[:77]),
            'bots_moved_since_first':sum(xyz[n]!=baseline[n] for n in range(1,16)) if count==16 else None,
            'guest_fault':hex(fault),'bad_pages':bad_pages,'errors':errors}
        samples.append(status)
        (ROOT/'capacity77-v2-monitor-last-ram.bin').write_bytes(ram)
        (ROOT/'capacity77-v2-runtime-monitor.json').write_text(json.dumps({'pid':pid,'samples':samples,
            'limitations':'Observations during one match; does not verify64 participants, all maps, scores or every respawn path.'},indent=2)+'\n')
        print(json.dumps(status),flush=True)
        if errors or elapsed>=seconds or count!=16:break
        time.sleep(min(20,max(0,seconds-(time.monotonic()-start))))
finally:k.CloseHandle(h)
