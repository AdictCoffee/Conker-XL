"""Start only the portable test and capture its first access violation read-only."""
from pathlib import Path
import ctypes as C,struct,subprocess,json,time,sys
from ctypes import wintypes as W
ROOT=Path(__file__).resolve().parent
test=ROOT/'native-test';exe=test/'ConkerRecomp.exe'
k=C.WinDLL('kernel32',use_last_error=True)
def api(name,args,result=W.BOOL):
    f=getattr(k,name);f.argtypes=args;f.restype=result;return f
Attach=api('DebugActiveProcess',[W.DWORD]);Detach=api('DebugActiveProcessStop',[W.DWORD])
Kill=api('DebugSetProcessKillOnExit',[W.BOOL]);Wait=api('WaitForDebugEvent',[C.c_void_p,W.DWORD])
Continue=api('ContinueDebugEvent',[W.DWORD,W.DWORD,W.DWORD]);Close=api('CloseHandle',[W.HANDLE])
Open=api('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
OpenThread=api('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
Get=api('GetThreadContext',[W.HANDLE,C.c_void_p])
Read=api('ReadProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)])
class Event(C.Structure):
    _fields_=[('code',W.DWORD),('pid',W.DWORD),('tid',W.DWORD),('pad',W.DWORD),('payload',C.c_ubyte*160)]
class MBI(C.Structure):
    _fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('PartitionId',W.WORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
Query=api('VirtualQueryEx',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t],C.c_size_t)
def checked(ok,label):
    if not ok:raise OSError(C.get_last_error(),label)
prefix='contact' if '--contact-mask' in sys.argv else 'host-hooks' if '--host-hooks' in sys.argv else 'candidates'
if '--phase' in sys.argv:
    prefix=sys.argv[sys.argv.index('--phase')+1]
    assert prefix.replace('-','').isalnum()
out=open(test/f'{prefix}-debug-launch-out.log','wb');err=open(test/f'{prefix}-debug-launch-err.log','wb')
proc=subprocess.Popen([str(exe),'--seconds','7200'],cwd=test,stdout=out,stderr=err)
handle=Open(0x410,False,proc.pid);checked(handle,'OpenProcess')
def read(address,size):
    buf=C.create_string_buffer(size);got=C.c_size_t()
    return buf.raw[:got.value] if Read(handle,address,buf,size,C.byref(got)) else b''
report={'pid':proc.pid,'guest_memory_writes':False,'register_writes':False,'exceptions':[]}
print(json.dumps({'debugged_test_pid':proc.pid,'prefix':prefix}),flush=True)
attached=False;pending=None
try:
    checked(Attach(proc.pid),'Attach');attached=True;checked(Kill(False),'KillOnExit false')
    deadline=time.monotonic()+(60 if '--host-hooks' in sys.argv else 40)
    while time.monotonic()<deadline:
        event=Event()
        if not Wait(C.byref(event),200):continue
        pending=event;payload=bytes(event.payload);status=0x10002;finish=False
        if event.code in (3,6):
            file=struct.unpack_from('<Q',payload)[0]
            if file:Close(file)
            if event.code==3:report['main_base']=hex(struct.unpack_from('<Q',payload,24)[0])
            if event.code==6:
                report.setdefault('loaded_dll_bases',[]).append(hex(struct.unpack_from('<Q',payload,8)[0]))
        elif event.code==5:finish=True
        elif event.code==1:
            code=struct.unpack_from('<I',payload)[0]
            if code!=0x80000003:status=0x80010001
            if code==0xC0000005:
                th=OpenThread(0x48,False,event.tid);checked(th,'OpenThread')
                storage=C.create_string_buffer(1248);address=(C.addressof(storage)+15)&~15
                struct.pack_into('<I',storage,address-C.addressof(storage)+0x30,0x100003)
                checked(Get(th,address),'GetThreadContext')
                offsets={'rax':0x78,'rcx':0x80,'rdx':0x88,'rbx':0x90,'rsp':0x98,'rbp':0xA0,
                    'rsi':0xA8,'rdi':0xB0,'r8':0xB8,'r9':0xC0,'r10':0xC8,'r11':0xD0,
                    'r12':0xD8,'r13':0xE0,'r14':0xE8,'r15':0xF0,'rip':0xF8}
                regs={n:C.c_uint64.from_address(address+off).value for n,off in offsets.items()}
                rip=regs['rip'];mbi=MBI();checked(Query(handle,rip,C.byref(mbi),C.sizeof(mbi)),'Query RIP')
                item={'tid':event.tid,'exception_code':hex(code),'exception_address':hex(struct.unpack_from('<Q',payload,16)[0]),
                    'access_kind':struct.unpack_from('<Q',payload,32)[0],
                    'fault_address':hex(struct.unpack_from('<Q',payload,40)[0]),
                    'registers':{n:hex(v) for n,v in regs.items()},
                    'rip_region':{'base':hex(mbi.BaseAddress or 0),'size':mbi.RegionSize,'protect':hex(mbi.Protect),'state':hex(mbi.State)},
                    'code_bytes':read(rip-64,144).hex(),'stack':read(regs['rsp'],2048).hex(),
                    'context_candidate_rdx':read(regs['rdx'],768).hex(),
                    'context_candidate_rsi':read(regs['rsi'],768).hex()}
                report['exceptions'].append(item);Close(th);finish=True
        checked(Continue(event.pid,event.tid,status),'Continue');pending=None
        if finish:break
finally:
    if pending:Continue(pending.pid,pending.tid,0x80010001 if pending.code==1 else 0x10002)
    if attached:checked(Detach(proc.pid),'Detach')
    Close(handle);out.close();err.close()
    report['detached']=True
    (ROOT/f'native-{prefix}-boot-exception.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
