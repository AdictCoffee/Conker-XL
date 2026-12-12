"""Bounded readonly game/stack sampler. No debugger or process writes."""
from pathlib import Path
import sys,json,time,struct,ctypes as C,datetime
from ctypes import wintypes as W
from array import array
R=Path(sys.argv[1]).resolve();pid=int(sys.argv[2]);duration=float(sys.argv[3])if len(sys.argv)>3 else 180
sys.path.insert(0,str(R));from capture_raptor128 import parse,unique
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');O=R/'captures128'/('watch-'+stamp);O.mkdir(parents=True,exist_ok=False)
k=C.WinDLL('kernel32',use_last_error=True);nt=C.WinDLL('ntdll')
def api(name,args,result=W.BOOL):f=getattr(k,name);f.argtypes=args;f.restype=result;return f
Open=api('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE);Close=api('CloseHandle',[W.HANDLE])
Read=api('ReadProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)])
QueryName=api('QueryFullProcessImageNameW',[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
ExitCode=api('GetExitCodeProcess',[W.HANDLE,C.POINTER(W.DWORD)])
class MBI(C.Structure):_fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('PartitionId',W.WORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
VQ=api('VirtualQueryEx',[W.HANDLE,C.c_void_p,C.POINTER(MBI),C.c_size_t],C.c_size_t)
class ThreadEntry(C.Structure):_fields_=[('dwSize',W.DWORD),('cntUsage',W.DWORD),('tid',W.DWORD),('pid',W.DWORD),('basePri',W.LONG),('deltaPri',W.LONG),('flags',W.DWORD)]
Snap=api('CreateToolhelp32Snapshot',[W.DWORD,W.DWORD],W.HANDLE)
First=api('Thread32First',[W.HANDLE,C.POINTER(ThreadEntry)]);Next=api('Thread32Next',[W.HANDLE,C.POINTER(ThreadEntry)])
OpenThread=api('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
nt.NtQueryInformationThread.argtypes=[W.HANDLE,W.ULONG,C.c_void_p,W.ULONG,C.POINTER(W.ULONG)];nt.NtQueryInformationThread.restype=W.LONG
h=Open(0x410,False,pid)
if not h:raise OSError(C.get_last_error(),'Query/read process')
def read(at,n):
 b=C.create_string_buffer(n);got=C.c_size_t()
 if not Read(h,at,b,n,C.byref(got))or got.value!=n:raise OSError(C.get_last_error(),'ReadProcessMemory')
 return b.raw
def swapped(b):a=array('I');a.frombytes(b);a.byteswap();return a.tobytes()
name=C.create_unicode_buffer(32768);ln=W.DWORD(len(name));assert QueryName(h,0,name,C.byref(ln))
assert Path(name.value).resolve()==(R/'native-test/ConkerRecomp.exe').resolve()
report=dict(pid=pid,exe=name.value,started=datetime.datetime.now().isoformat(),duration=duration,paused=False,debugger_attached=False,process_writes=False,samples=[],snapshots=[],stack_peaks={},exit_code=None)
def save():
 (O/'monitor.json').write_text(json.dumps(report,indent=2),encoding='utf8')
def stacks():
 sh=Snap(4,0);te=ThreadEntry();te.dwSize=C.sizeof(te);out={}
 if sh in(None,-1):return out
 try:
  valid=First(sh,C.byref(te))
  while valid:
   if te.pid==pid:
    th=OpenThread(0x40,False,te.tid)
    if th:
     try:
      info=C.create_string_buffer(48);sz=W.ULONG()
      if nt.NtQueryInformationThread(th,0,info,48,C.byref(sz))>=0:
       teb=struct.unpack_from('<Q',info.raw,8)[0];_,top,limit=struct.unpack('<3Q',read(teb,24));out[str(te.tid)]=dict(stack_top=hex(top),committed=top-limit)
     finally:Close(th)
   valid=Next(sh,C.byref(te))
 finally:Close(sh)
 return out
try:
 inventory=json.loads((R/'rom_inventory.json').read_text());game=(R/'game.bin').read_bytes();signature=swapped(game[inventory['code_size']+0x60:inventory['code_size']+0x80]);at=0;found=[]
 while at<0x800000000000:
  m=MBI()
  if not VQ(h,at,C.byref(m),C.sizeof(m)):break
  base=m.BaseAddress or 0;size=m.RegionSize
  if m.State==0x1000 and not m.Protect&0x100 and m.Protect&255 in(2,4,8,0x20,0x40,0x80)and size>=0x1400000:
   try:
    if read(base+0x82B80,len(signature))==signature:found.append(base)
   except OSError:pass
  if not size:break
  at=base+size
 assert len(found)==1,found
 base=found[0];report['host_ram_base']=hex(base)
 initial=swapped(read(base+0x1000000,0x400000));pooloff=unique(initial,struct.pack('>4I',0x41503235,2,157,158))+32
 report['pool_offset']=pooloff
 def capture(label,t):
  ram = swapped(read(base, 0x800000))
  mod = swapped(read(base + 0x1000000, 0x400000))
  dest = O / label
  dest.mkdir(exist_ok=False)
  (dest / 'ram.bin').write_bytes(ram)
  (dest / 'mod.bin').write_bytes(mod)
  try:
   data = parse(ram, mod)
  except (ValueError, AssertionError, struct.error) as error:
   row = dict(t=round(t, 3), label=label, error=str(error), path=str(dest))
   report['snapshots'].append(row)
   (dest / 'parse-error.json').write_text(json.dumps(row, indent=2), encoding='utf8')
   print(json.dumps(row), flush=True)
   save()
   return
  vm_stack = read(base + 0xC80000, 0x100000)
  first_used = len(vm_stack) - len(vm_stack.lstrip(b'\0'))
  raptor = int(data['resource'], 16) - 0x80000000
  if data['participants'] == 128 and 0 <= raptor <= len(ram) - 0x1705:
   word = lambda offset: struct.unpack_from('>I', ram, raptor + offset)[0]
   data['raptor_initialization'] = dict(
       weapon_nodes=word(0xEA4), pickup_count=word(0xEA8), candidate_cursor=ram[raptor + 0x1704],
       pickup_actor_ids=[word(0xEF0 + i * 4) for i in range(10)],
       pickup_codes=[word(0x1174 + i * 4) for i in range(10)],
       pickup_markers=[word(0x14F4 + i * 4) for i in range(10)])
  marker = unique(mod, struct.pack('>2I', 0x53505838, 1))
  count, rejected, resets = struct.unpack_from('>3I', mod, marker + 8)
  data['first_spawn_spacing'] = dict(applied=count, rejected=rejected, resets=resets,
      actors=list(struct.unpack_from('>128I', mod, marker + 100)))
  relations = unique(mod, struct.pack('>3I', 0x53523838, 1, 128))
  tested, high_rows, high_columns, changed, equalities, refusals = struct.unpack_from('>6I', mod, relations + 12)
  data['combat_relations'] = dict(tests=tested, high_rows=high_rows, high_columns=high_columns,
      replaced_results=changed, equalities=equalities, refusals=refusals,
      site_hits=list(struct.unpack_from('>11I', mod, relations + 48)))
  route = unique(mod, struct.pack('>2I', 0x43525438, 1))
  data['combat_navigation'] = dict(zip(('round_generation','ticks','replans','last_bot','last_goal'),
                                         struct.unpack_from('>5I', mod, route + 8)))
  slide = unique(mod, struct.pack('>2I', 0x57534C38, 1))
  data['wall_slide'] = dict(zip(('checks','slide_x','slide_z','blocked','bot_detours','last_bot'),
                                  struct.unpack_from('>6I', mod, slide + 8)))
  data['guest_vm_stack'] = dict(reserved_bytes=len(vm_stack),
      nonzero_span_from_top=len(vm_stack) - first_used,
      lowest_page_zero=not any(vm_stack[:4096]))
  (dest / 'snapshot.json').write_text(json.dumps(data, indent=2), encoding='utf8')
  row=dict(t=round(t,3),label=label,participants=data['participants'],actors=data['actual_participant_actors'],states=data['unique_states'],ids=data['unique_identities'],matrix=data['matrix'],path=str(dest));report['snapshots'].append(row);print(json.dumps(row),flush=True);save()
 start=time.monotonic();first_count=None;game_start=None;done=set();last_stacks=-10
 capture('boot',0);print(json.dumps(dict(monitor_ready=True,pid=pid,directory=str(O),duration=duration)),flush=True)
 while time.monotonic()-start<duration:
  t=time.monotonic()-start;status=W.DWORD()
  if not ExitCode(h,C.byref(status))or status.value!=259:
   report['exit_code']=hex(status.value);print(json.dumps(dict(process_exited=True,code=report['exit_code'],t=t)),flush=True);break
  count=read(base+(0x8FD8C^3),1)[0];resource=struct.unpack('<I',read(base+0xD23B0,4))[0];phase=0;nr=0
  if 0x80000000<=resource<=0x807FD800:
   header=read(base+(resource&0x1FFFFFFF),20);phase=struct.unpack_from('<I',header)[0];nr=struct.unpack_from('<I',header,16)[0]
  item=dict(t=round(t,3),participants=count,resource=hex(resource),header=hex(phase),resource_count=nr)
  if count==128:
   if first_count is None:first_count=t;capture('first-count128',t)
   actors=swapped(read(base+0x1000000+pooloff,128*812));actual=[]
   for i in range(128):
    a=i*812
    if struct.unpack_from('>I',actors,a)[0]and actors[a+0x127]==i:actual.append(i)
   item['actual_actors']=len(actual)
   if phase&0xF000==0x2000 and nr==128 and len(actual)==128 and game_start is None:game_start=t;report['first_all128']=round(t,3)
   if game_start is not None:
    for delay in(0,2,8,20,45,90):
     if t-game_start>=delay and delay not in done:capture('game-'+str(delay),t);done.add(delay)
  if t-last_stacks>=3:
   last_stacks=t;item['native_stacks']=stacks()
   for tid,data in item['native_stacks'].items():report['stack_peaks'][tid]=max(report['stack_peaks'].get(tid,0),data['committed'])
  report['samples'].append(item);save();time.sleep(.5)
 report['ended']=datetime.datetime.now().isoformat();save()
finally:Close(h)
