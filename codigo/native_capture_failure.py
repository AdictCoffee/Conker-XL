"""Read-only debugger for failures in the owned portable test.

Preserves an exception-coherent RDRAM/mod/matrix snapshot; no memory or
register writes. Non-breakpoint exceptions retain normal exception handling.
"""
import ctypes as C
from ctypes import wintypes as W
import json,struct,sys,time
from pathlib import Path
R=Path(__file__).resolve().parent
auto64='--auto64' in sys.argv
if auto64:sys.argv.remove('--auto64')
pid=int(sys.argv[1]);ram=int(sys.argv[2],16);duration=float(sys.argv[3]);phase=sys.argv[4]
assert phase.replace('-','').isalnum()
k=C.WinDLL('kernel32',use_last_error=True)
def api(name,args,result=W.BOOL):
    f=getattr(k,name);f.argtypes=args;f.restype=result;return f
Open=api('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
Close=api('CloseHandle',[W.HANDLE])
Query=api('QueryFullProcessImageNameW',[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
Read=api('ReadProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)])
Attach=api('DebugActiveProcess',[W.DWORD]);Detach=api('DebugActiveProcessStop',[W.DWORD])
Kill=api('DebugSetProcessKillOnExit',[W.BOOL]);Wait=api('WaitForDebugEvent',[C.c_void_p,W.DWORD])
Continue=api('ContinueDebugEvent',[W.DWORD,W.DWORD,W.DWORD])
OpenThread=api('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
Get=api('GetThreadContext',[W.HANDLE,C.c_void_p])
Set=api('SetThreadContext',[W.HANDLE,C.c_void_p])
Break=api('DebugBreakProcess',[W.HANDLE])
class Event(C.Structure):
    _fields_=[('code',W.DWORD),('pid',W.DWORD),('tid',W.DWORD),('pad',W.DWORD),('payload',C.c_ubyte*160)]
def checked(ok,label):
    if not ok:raise OSError(C.get_last_error(),label)
h=Open(0x43A if len(sys.argv)>5 or auto64 else 0x410,False,pid);checked(h,'OpenProcess')
name=C.create_unicode_buffer(32768);length=W.DWORD(len(name))
checked(Query(h,0,name,C.byref(length)),'QueryFullProcessImageName')
assert Path(name.value).resolve()==(R/'native-test/ConkerRecomp.exe').resolve(),'Not the owned portable test'
def read(address,size):
    b=C.create_string_buffer(size);got=C.c_size_t()
    Read(h,address,b,size,C.byref(got))
    return b.raw[:got.value]
def swap(data):
    from array import array
    a=array('I');a.frombytes(data);a.byteswap();return a.tobytes()
watch_actor=int(sys.argv[5],16) if len(sys.argv)>5 else None
watch_table=len(sys.argv)>6 and sys.argv[6] in ('table','heap')
watch_offset=0x25B4 if len(sys.argv)>6 and sys.argv[6]=='heap' else 0x1F3C
if watch_table:assert watch_actor and 0x80000000<=watch_actor<0x80800000 and watch_actor%4==0
report=dict(pid=pid,ram_base=hex(ram),guest_memory_writes=False,register_writes=False,temporary_debug_registers=bool(watch_actor),exceptions=[],modules=[],writes=[])
if watch_table:
    report['watched_command_table']=hex(watch_actor)
    report['watched_resource_offset']=hex(watch_offset)
attached=False;pending=None;threads={};restored=False
capture_pending=None
auto_resource=0;auto_started=0;auto_generation=0;auto_done=set()
if auto64:report['automatic_roster64_snapshots']=True
capture_request=R/f'native-roster64-{phase}-capture.request'
debug_offsets=(0x48,0x50,0x58,0x60,0x68,0x70)
def context(th,flags):
    b=C.create_string_buffer(1248);a=(C.addressof(b)+15)&~15
    struct.pack_into('<I',b,a-C.addressof(b)+0x30,flags);checked(Get(th,a),'GetThreadContext');return b,a
def install(tid):
    if not watch_actor or tid in threads:return
    th=OpenThread(0x58,False,tid);checked(th,'OpenThread watch')
    b,a=context(th,0x100010);saved=[C.c_uint64.from_address(a+o).value for o in debug_offsets]
    assert not saved[-1]&255,'Existing hardware breakpoints'
    threads[tid]=(th,saved)
    configure(th,b,a)

def configure(th,b,a):
    targets=((ram+(watch_actor&0x1fffffff),ram+(watch_actor&0x1fffffff)+4) if watch_table else
        (ram+(((watch_actor&0x1fffffff)+0x232)^3),ram+(watch_actor&0x1fffffff)+0x218,ram+(((watch_actor&0x1fffffff)+0x21c)^2)))
    for i,v in enumerate(targets):C.c_uint64.from_address(a+0x48+i*8).value=v
    if watch_table:C.c_uint64.from_address(a+0x60).value=ram+0xd23b0
    C.c_uint64.from_address(a+0x68).value=0
    C.c_uint64.from_address(a+0x70).value=sum((1<<(i*2))|(1<<(16+i*4))|(length<<(18+i*4)) for i,length in enumerate((3,3) if watch_table else (0,3,1))) | (0xd0000040 if watch_table else 0)
    checked(Set(th,a),'Set hardware watchpoints')
def restore():
    global restored
    for th,saved in threads.values():
        b,a=context(th,0x100010)
        for o,v in zip(debug_offsets,saved):C.c_uint64.from_address(a+o).value=v
        checked(Set(th,a),'Restore hardware watchpoints')
    restored=True
def save():
    (R/f'native-roster64-{phase}-exception.json').write_text(json.dumps(report,indent=2)+'\n')
def snapshot(item,label=None):
    files={}
    for suffix,offset,size in [('ram',0,0x800000),('mod',0x1000000,0x400000),('matrix-gap',0xE00000,0x80100)]:
        data=read(ram+offset,size)
        if len(data)==size:
            dest=R/f'native-roster64-{phase}-{label or "exception"}-{suffix}.bin';dest.write_bytes(swap(data));files[suffix]=str(dest)
        else:files[suffix+'_bytes']=len(data)
    item['snapshot']=files
try:
    checked(Attach(pid),'Attach');attached=True;checked(Kill(False),'KillOnExit false')
    print(json.dumps(dict(pid=pid,monitor_ready=True,duration=duration)),flush=True)
    deadline=time.monotonic()+duration
    while time.monotonic()<deadline:
        event=Event()
        if not Wait(C.byref(event),200):
            if auto64 and capture_pending is None:
                rb=read(ram+0xD23B0,4);nb=read(ram+(0x8FD8C^3),1)
                resource=struct.unpack('<I',rb)[0] if len(rb)==4 else 0
                header=read(ram+(resource&0x1FFFFFFF),20) if 0x80000000<=resource<=0x807FD800 else b''
                valid=(nb==b'\x40' and len(header)==20 and
                    struct.unpack_from('<I',header)[0]&0xF000==0x2000 and struct.unpack_from('<I',header,16)[0]==64)
                if valid:
                    if resource!=auto_resource:
                        auto_resource=resource;auto_started=time.monotonic();auto_generation+=1;auto_done=set()
                    for delay,label in ((0,'early'),(2,'motion-a'),(8,'motion-b'),(20,'later')):
                        if label not in auto_done and time.monotonic()-auto_started>=delay:
                            capture_pending=f'auto{auto_generation}-{label}';auto_done.add(label)
                            checked(Break(h),'Break for automatic64 snapshot');break
                else:auto_resource=0
            if capture_request.exists() and capture_pending is None:
                label=capture_request.read_text().strip()
                assert label and label.replace('-','').isalnum(),'Invalid snapshot label'
                checked(Break(h),'Break for requested snapshot')
                capture_pending=label;capture_request.unlink()
            continue
        pending=event;p=bytes(event.payload);status=0x10002;finish=False
        if event.code==2:install(event.tid)
        elif event.code==4:
            old=threads.pop(event.tid,None)
            if old:Close(old[0])
        elif event.code in (3,6):
            if event.code==3:install(event.tid)
            file=struct.unpack_from('<Q',p)[0]
            if file:Close(file)
            report['modules'].append(dict(main=event.code==3,base=hex(struct.unpack_from('<Q',p,24 if event.code==3 else 8)[0])))
        elif event.code==5:
            report['exit_code']=hex(struct.unpack_from('<I',p)[0]);attached=False;finish=True
        elif event.code==1:
            code=struct.unpack_from('<I',p)[0]
            if code==0x80000003 and capture_pending:
                item=dict(label=capture_pending,tid=event.tid,paused_snapshot=True)
                snapshot(item,capture_pending)
                item['thread_contexts']=[]
                for tid,(th,_) in threads.items():
                    cb,ca=context(th,0x100003)
                    offsets={'rax':0x78,'rcx':0x80,'rdx':0x88,'rbx':0x90,'rsp':0x98,'rbp':0xA0,'rsi':0xA8,'rdi':0xB0,'r8':0xB8,'r9':0xC0,'r10':0xC8,'r11':0xD0,'r12':0xD8,'r13':0xE0,'r14':0xE8,'r15':0xF0,'rip':0xF8}
                    regs={n:C.c_uint64.from_address(ca+o).value for n,o in offsets.items()}
                    item['thread_contexts'].append(dict(tid=tid,registers={n:hex(v) for n,v in regs.items()},stack=read(regs['rsp'],65536).hex(),contexts={n:read(regs[n],768).hex() for n in ('rbx','rcx','rdx','rsi','rdi')}))
                report.setdefault('requested_snapshots',[]).append(item)
                capture_pending=None;save()
            if code==0x80000004 and event.tid in threads:
                th=threads[event.tid][0];b,a=context(th,0x100013)
                rip=C.c_uint64.from_address(a+0xf8).value;rsp=C.c_uint64.from_address(a+0x98).value
                item=dict(tid=event.tid,rip=hex(rip),watch_bits=C.c_uint64.from_address(a+0x68).value&15,code_bytes=read(rip-48,80).hex(),stack=read(rsp,2048).hex(),actor=swap(read(ram+(watch_actor&0x1fffffff),812)).hex(),current_actor=read(ram+0xd154c,4).hex(),registers={n:hex(C.c_uint64.from_address(a+o).value) for n,o in {'rcx':0x80,'rdx':0x88,'rbx':0x90,'rsp':0x98,'rsi':0xa8,'rdi':0xb0,'r12':0xd8,'r13':0xe0,'r14':0xe8,'r15':0xf0}.items()})
                if watch_table:
                    item['table_words']=swap(read(ram+(watch_actor&0x1fffffff),8)).hex()
                    resource=watch_actor-0x1f3c
                    item['resource_words']=swap(read(ram+(resource&0x1fffffff),0x2600)).hex()
                    item['resource_pointer']=read(ram+0xd23b0,4).hex()
                    item['watched_table_address']=hex(watch_actor)
                if item['watch_bits']&1 or watch_table:
                    item['context_candidates']={};item['guest_records']={}
                    for reg in ('rdx','rsi','rbx'):
                        data=read(int(item['registers'][reg],16),576)
                        if len(data)<256:continue
                        gpr=struct.unpack_from('<32Q',data)
                        if gpr[0]!=0 or not 0x80000000<=(gpr[29]&0xffffffff)<0x80800000:continue
                        item['context_candidates'][reg]=data.hex()
                        for gi in (4,5,6,7,16,17,18,19,20,21,29,31):
                            ptr=gpr[gi]&0xffffffff
                            if 0x80000000<=ptr<0x82000000:
                                item['guest_records'][reg+'_r'+str(gi)]=dict(address=hex(ptr),data=swap(read(ram+(ptr&0x1fffffff),256)).hex())
                report['writes'].append(item)
                if len(report['writes'])>2000:report['writes'].pop(0)
                C.c_uint64.from_address(a+0x68).value=0;checked(Set(th,a),'Clear serviced debug status')
                if watch_table and item['watch_bits']&8:
                    resource=struct.unpack('<I',read(ram+0xd23b0,4))[0]
                    if 0x80000000<=resource<0x807fd000:
                        watch_actor=resource+watch_offset
                        report.setdefault('table_retargets',[]).append(dict(resource=hex(resource),table=hex(watch_actor)))
                        for other,_ in threads.values():
                            cb,ca=context(other,0x100010);configure(other,cb,ca)
            if code not in (0x80000003,0x80000004):
                status=0x80010001
                first=struct.unpack_from('<I',p,152)[0]
                item=dict(tid=event.tid,code=hex(code),first_chance=first,address=hex(struct.unpack_from('<Q',p,16)[0]),parameters=list(struct.unpack_from('<15Q',p,32)))
                th=OpenThread(0x48,False,event.tid)
                if th:
                    storage=C.create_string_buffer(1248);a=(C.addressof(storage)+15)&~15
                    struct.pack_into('<I',storage,a-C.addressof(storage)+0x30,0x100003)
                    if Get(th,a):
                        offsets={'rax':0x78,'rcx':0x80,'rdx':0x88,'rbx':0x90,'rsp':0x98,'rbp':0xA0,'rsi':0xA8,'rdi':0xB0,'r8':0xB8,'r9':0xC0,'r10':0xC8,'r11':0xD0,'r12':0xD8,'r13':0xE0,'r14':0xE8,'r15':0xF0,'rip':0xF8}
                        regs={n:C.c_uint64.from_address(a+o).value for n,o in offsets.items()}
                        item['registers']={n:hex(v) for n,v in regs.items()}
                        item['code_bytes']=read(regs['rip']-64,192).hex();item['stack']=read(regs['rsp'],4096).hex()
                        item['contexts']={n:read(regs[n],768).hex() for n in ('rbx','rcx','rdx','rsi','rdi')}
                    Close(th)
                fatal=code in (0xC0000005,0xC0000409,0xC000001D,0xC00000FD,0xC0000420,0xC0000374) or not first
                if fatal:snapshot(item);finish=True
                report['exceptions'].append(item);save()
        if finish and attached and watch_actor:restore()
        checked(Continue(event.pid,event.tid,status),'Continue');pending=None
        if finish:break
finally:
    if attached and watch_actor and not restored and pending is None:
        checked(Break(h),'Break for debug register cleanup')
        while True:
            clean=Event()
            if not Wait(C.byref(clean),1000):continue
            if clean.code==1 and struct.unpack_from('<I',bytes(clean.payload))[0]==0x80000003:
                pending=clean;break
            Continue(clean.pid,clean.tid,0x80010001 if clean.code==1 else 0x10002)
    if attached and watch_actor and not restored and pending:restore()
    if pending:Continue(pending.pid,pending.tid,0x80010001 if pending.code==1 else 0x10002)
    if attached:
        ok=Detach(pid);report['detach_ok']=bool(ok)
        if not ok:report['detach_error']=C.get_last_error()
    for th,_ in threads.values():Close(th)
    Close(h);report['monitor_finished']=True;report['debug_registers_restored']=bool(watch_actor);save()
print(json.dumps(dict(pid=pid,exceptions=[{k:v for k,v in e.items() if k in ('code','address','snapshot')} for e in report['exceptions']],exit_code=report.get('exit_code'),detach_ok=report.get('detach_ok')),indent=2))
