"""Read stacks of the owned halted test; no code, memory, or register writes."""
import ctypes as C
from ctypes import wintypes as W
import struct, json, sys, bisect
from pathlib import Path
from native_host_symbols import native_symbols
ROOT=Path(__file__).resolve().parent
k=C.WinDLL('kernel32',use_last_error=True)
def api(n,a,r=W.BOOL):
    f=getattr(k,n);f.argtypes=a;f.restype=r;return f
Open=api('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
Thread=api('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
Read=api('ReadProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)])
Get=api('GetThreadContext',[W.HANDLE,C.c_void_p])
Close=api('CloseHandle',[W.HANDLE])
Query=api('QueryFullProcessImageNameW',[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
Attach=api('DebugActiveProcess',[W.DWORD]);Detach=api('DebugActiveProcessStop',[W.DWORD])
Kill=api('DebugSetProcessKillOnExit',[W.BOOL])
Wait=api('WaitForDebugEvent',[C.c_void_p,W.DWORD])
Continue=api('ContinueDebugEvent',[W.DWORD,W.DWORD,W.DWORD])
class Event(C.Structure):
    _fields_=[('code',W.DWORD),('pid',W.DWORD),('tid',W.DWORD),('pad',W.DWORD),('payload',C.c_ubyte*160)]
class MBI(C.Structure):
    _fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('PartitionId',W.WORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
VQuery=api('VirtualQueryEx',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t],C.c_size_t)
def check(ok,label):
    if not ok:raise OSError(C.get_last_error(),label)
pid=int(sys.argv[1]);ram=int(sys.argv[2],16)
h=Open(0x410,False,pid);check(h,'OpenProcess query/read')
name=C.create_unicode_buffer(32768);length=W.DWORD(len(name));check(Query(h,0,name,C.byref(length)),'Query path')
assert Path(name.value).resolve()==(ROOT/'native-test/ConkerRecomp.exe').resolve()
def read(at,size):
    b=C.create_string_buffer(size);got=C.c_size_t()
    if not Read(h,at,b,size,C.byref(got)):return b''
    return b.raw[:got.value]
threads={};pending=None;attached=False;main=None;rows=[]
_,syms=native_symbols();starts=sorted(syms)
try:
    check(Attach(pid),'Attach');attached=True;check(Kill(False),'No kill on exit')
    while True:
        pending=Event();check(Wait(C.byref(pending),5000),'Wait initial breakpoint')
        p=bytes(pending.payload)
        if pending.code in (2,3):threads[pending.tid]=None
        if pending.code==3:main=struct.unpack_from('<Q',p,24)[0]
        if pending.code in (3,6):
            file=struct.unpack_from('<Q',p)[0]
            if file:Close(file)
        if pending.code==1 and struct.unpack_from('<I',p)[0]==0x80000003:break
        check(Continue(pending.pid,pending.tid,0x80010001 if pending.code==1 else 0x10002),'Continue attach');pending=None
    for tid in threads:
        th=Thread(0x48,False,tid)
        if not th:continue
        try:
            buf=C.create_string_buffer(1264);at=(C.addressof(buf)+15)&~15
            C.c_uint32.from_address(at+0x30).value=0x100003
            if not Get(th,at):continue
            regs={n:hex(C.c_uint64.from_address(at+off).value) for n,off in [('rax',0x78),('rcx',0x80),('rdx',0x88),('rbx',0x90),('rsp',0x98),('rbp',0xa0),('rsi',0xa8),('rdi',0xb0),('r8',0xb8),('r9',0xc0),('r10',0xc8),('r11',0xd0),('r12',0xd8),('r13',0xe0),('r14',0xe8),('r15',0xf0),('rip',0xf8)]}
            rsp=int(regs['rsp'],16);m=MBI()
            if not VQuery(h,rsp,C.byref(m),C.sizeof(m)):continue
            size=min(0x100000,(m.BaseAddress or 0)+m.RegionSize-rsp)
            stack=read(rsp,size);(ROOT/f'native-halt-thread-{tid}-stack.bin').write_bytes(stack)
            calls=[]
            for off in range(0,len(stack)-7,8):
                pc=struct.unpack_from('<Q',stack,off)[0];rva=pc-main;i=bisect.bisect_right(starts,rva)-1
                if i>=0 and rva<syms[starts[i]].get('native_end_rva',0):
                    calls.append({'stack_offset':hex(off),'rva':hex(rva),**syms[starts[i]]})
            candidates=[]
            for off in range(248,len(stack)-320,8):
                ra=struct.unpack_from('<Q',stack,off)[0]
                if ra&0xffffffff!=0x800380bc:continue
                start=off-248;g=struct.unpack_from('<32Q',stack,start)
                sp=g[29]&0xffffffff
                if g[0]!=0 or not 0x80000000<=sp<0x80800000:continue
                guest=read(ram+(sp&0x1fffffff),min(8192,0x80800000-sp))
                # Original RDRAM is word-swapped in the host.
                guest=b''.join(guest[i:i+4][::-1] for i in range(0,len(guest),4))
                out=ROOT/f'native-halt-thread-{tid}-guest-stack.bin';out.write_bytes(guest)
                candidates.append({'context_address':hex(rsp+start),'registers':[hex(v) for v in g],'guest_stack':str(out)})
            rows.append({'tid':tid,'registers':regs,'stack_size':len(stack),'verified_native_return_candidates':calls,'guest_context_candidates':candidates})
        finally:Close(th)
finally:
    if attached:
        if pending:check(Continue(pending.pid,pending.tid,0x10002),'Continue held breakpoint')
        check(Detach(pid),'Detach')
    Close(h)
report={'pid':pid,'ram_base':hex(ram),'main_base':hex(main or 0),'detached':True,'memory_or_register_writes':False,'threads':rows}
(ROOT/'native-roster64-halt-context.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'detached':True,'threads':len(rows),'contexts':[(r['tid'],r['guest_context_candidates']) for r in rows if r['guest_context_candidates']],'native_calls':[(r['tid'],r['verified_native_return_candidates'][:25]) for r in rows if r['verified_native_return_candidates']]},indent=2))
