"""Temporary hardware write watches on the owned native test, with safe detach.

Changes only thread debug registers; never writes guest memory or executable code.
Restores each thread's debug registers before detaching, including on timeout.
"""
import ctypes as C
from ctypes import wintypes as W
import struct,sys,time,json,bisect
from pathlib import Path
from native_host_symbols import native_symbols
ROOT=Path(__file__).resolve().parent
k=C.WinDLL('kernel32',use_last_error=True)
def api(name,args,result=W.BOOL):
    f=getattr(k,name);f.argtypes=args;f.restype=result;return f
OpenProcess=api('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
OpenThread=api('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
Read=api('ReadProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)])
Get=api('GetThreadContext',[W.HANDLE,C.c_void_p])
Set=api('SetThreadContext',[W.HANDLE,C.c_void_p])
Wait=api('WaitForDebugEvent',[C.c_void_p,W.DWORD])
Continue=api('ContinueDebugEvent',[W.DWORD,W.DWORD,W.DWORD])
Attach=api('DebugActiveProcess',[W.DWORD])
Detach=api('DebugActiveProcessStop',[W.DWORD])
Kill=api('DebugSetProcessKillOnExit',[W.BOOL])
Break=api('DebugBreakProcess',[W.HANDLE])
Close=api('CloseHandle',[W.HANDLE])
Query=api('QueryFullProcessImageNameW',[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
class Event(C.Structure):
    _fields_=[('code',W.DWORD),('pid',W.DWORD),('tid',W.DWORD),('pad',W.DWORD),('payload',C.c_ubyte*160)]
assert C.sizeof(Event)==176
def checked(ok,label):
    if not ok:raise OSError(C.get_last_error(),label)
def context(handle):
    storage=C.create_string_buffer(1264)
    address=(C.addressof(storage)+15)&~15
    struct.pack_into('<I',storage,address-C.addressof(storage)+0x30,0x100013)
    checked(Get(handle,address),'GetThreadContext')
    return storage,address
def qword(address,offset):return C.c_uint64.from_address(address+offset).value
def put(address,offset,value):C.c_uint64.from_address(address+offset).value=value
pid=int(sys.argv[1]);ram=int(sys.argv[2],16)
limit=int(sys.argv[3]) if len(sys.argv)>3 else 24
duration=float(sys.argv[4]) if len(sys.argv)>4 else 45
process=OpenProcess(0x43A,False,pid);checked(process,'OpenProcess debugger control/read')
name=C.create_unicode_buffer(32768);length=W.DWORD(len(name))
checked(Query(process,0,name,C.byref(length)),'QueryFullProcessImageName')
assert Path(name.value).resolve()==(ROOT/'native-test/ConkerRecomp.exe').resolve(), 'Not the owned portable test'
def read(address,size):
    data=C.create_string_buffer(size);got=C.c_size_t()
    checked(Read(process,address,data,size,C.byref(got)),'ReadProcessMemory')
    assert got.value==size
    return data.raw
def word(address):return struct.unpack('<I',read(address,4))[0]
resource=word(ram+0xD23B0)
assert read(ram+0x82B80,4)==(ROOT/f'native-ram-{pid}.bin').read_bytes()[0x82B80:0x82B84][::-1], 'RDRAM signature mismatch'
threads={};hits=[];modules=[];pending=None;attached=False;stopping=False;break_sent=False
saved_registers=(0x48,0x50,0x58,0x60,0x68,0x70)
pool=int(sys.argv[5],16)
def watches():
    return (ram+(pool&0x1fffffff)+0x18,ram+(pool&0x1fffffff)+0x144,ram+0xD23B0)

def install(handle,address):
    watch=watches()
    for i,target in enumerate(watch):put(address,0x48+i*8,target)
    put(address,0x60,0);put(address,0x68,0)
    dr7=sum((1<<(i*2))|(1<<(16+i*4))|(3<<(18+i*4)) for i,target in enumerate(watch) if target)
    put(address,0x70,dr7)
    checked(Set(handle,address),'SetThreadContext temporary hardware watches')
def add_thread(tid):
    if tid in threads:return
    handle=OpenThread(0x58,False,tid);checked(handle,'OpenThread context')
    storage,address=context(handle)
    saved=[qword(address,off) for off in saved_registers]
    # Preserve an existing debugger rather than replace its watchpoints.
    assert not saved[-1]&255, 'Thread already has active hardware breakpoints'
    threads[tid]=(handle,saved)
    install(handle,address)
def restore():
    for handle,saved in threads.values():
        storage,address=context(handle)
        for off,value in zip(saved_registers,saved):put(address,off,value)
        checked(Set(handle,address),'Restore thread debug registers')
try:
    checked(Attach(pid),'DebugActiveProcess')
    attached=True;checked(Kill(False),'DebugSetProcessKillOnExit false')
    deadline=time.monotonic()+duration
    while attached:
        event=Event()
        if not Wait(C.byref(event),200):
            error=C.get_last_error()
            if error not in (0,121):raise OSError(error,'WaitForDebugEvent')
            if time.monotonic()>=deadline and not break_sent:
                checked(Break(process),'DebugBreakProcess for restoration');break_sent=True;stopping=True
            continue
        pending=event
        payload=bytes(event.payload);status=0x10002
        if event.code==3:
            add_thread(event.tid)
            modules.append({'base':hex(struct.unpack_from('<Q',payload,24)[0]),'main':True})
            file=struct.unpack_from('<Q',payload)[0]
            if file:Close(file)
        elif event.code==2:add_thread(event.tid)
        elif event.code==4:
            item=threads.pop(event.tid,None)
            if item:Close(item[0])
        elif event.code==6:
            modules.append({'base':hex(struct.unpack_from('<Q',payload,8)[0]),'main':False})
            file=struct.unpack_from('<Q',payload)[0]
            if file:Close(file)
        elif event.code==5:
            attached=False
        elif event.code==1:
            exception=struct.unpack_from('<I',payload)[0]
            if exception==0x80000004 and event.tid in threads:
                handle=threads[event.tid][0];storage,address=context(handle)
                triggered=qword(address,0x68)&15
                if triggered&3:
                    rip=qword(address,0xf8);rsp=qword(address,0x98)
                    hits.append({'thread':event.tid,'rip':hex(rip),'watch_bits':triggered,
                        'guest_header':hex(word(ram+(resource&0x1fffffff))),
                        'resource':hex(resource),'flag1':word(watches()[0]),'target1':word(watches()[1]),
                        'registers':{n:hex(qword(address,off)) for n,off in [('rax',0x78),('rcx',0x80),('rdx',0x88),('rbx',0x90),('rsp',0x98),('rbp',0xa0),('rsi',0xa8),('rdi',0xb0),('r8',0xb8),('r9',0xc0),('r10',0xc8),('r11',0xd0),('r12',0xd8),('r13',0xe0),('r14',0xe8),('r15',0xf0)]},
                        'code_before':read(rip-64,80).hex(),'stack':read(rsp,256).hex()})
                    hits[-1]['actor_index']=read(ram+(0xC3E78^3),1)[0]
                    try:hits[-1]['guest_registers']=[hex(v) for v in struct.unpack('<32Q',read(qword(address,0xa8),256))]
                    except (OSError,AssertionError):hits[-1]['guest_registers']=None
                    if len(hits)>=limit:stopping=True
                if triggered&4:
                    resource=word(ram+0xD23B0)
                    for other,_ in threads.values():
                        other_storage,other_address=context(other);install(other,other_address)
                    install(handle,address)
                put(address,0x68,0)
                checked(Set(handle,address),'Clear serviced hardware status')
            elif exception!=0x80000003:
                status=0x80010001
        if stopping and attached:
            restore()
        checked(Continue(event.pid,event.tid,status),'ContinueDebugEvent')
        pending=None
        if stopping and attached:
            checked(Detach(pid),'DebugActiveProcessStop');attached=False
finally:
    if attached:
        if pending is None:
            checked(Break(process),'DebugBreakProcess cleanup')
            while True:
                cleanup=Event()
                if Wait(C.byref(cleanup),1000):
                    pending=cleanup
                    if cleanup.code==1 and struct.unpack_from('<I',bytes(cleanup.payload))[0]==0x80000003:break
                    Continue(cleanup.pid,cleanup.tid,0x10002);pending=None
        restore()
        if pending:Continue(pending.pid,pending.tid,0x10002)
        checked(Detach(pid),'Detach cleanup')
    for handle,_ in threads.values():Close(handle)
    Close(process)
base,symbols=native_symbols();starts=sorted(symbols)
main=int(next(m['base'] for m in modules if m['main']),16)
for hit in hits:
    rva=int(hit['rip'],16)-main;index=bisect.bisect_right(starts,rva)-1
    hit['main_rva']=hex(rva)
    if index>=0 and rva-starts[index]<0x10000:
        hit['nearest_guest_function']=symbols[starts[index]]
        hit['distance_from_native_function']=hex(rva-starts[index])
        hit['within_verified_unwind_range']=rva<symbols[starts[index]].get('native_end_rva',0)
report={'pid':pid,'ram_base':hex(ram),'main_base':hex(main),'hits':hits,
    'detached':True,'guest_memory_writes':False,'debug_registers_restored':True}
(ROOT/'native-position-write-watch.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'pid':pid,'detached':True,'hits':[{'rip':h['rip'],'guest':h.get('nearest_guest_function'),'flag1':h['flag1'],'target1':h['target1']} for h in hits]},indent=2))
