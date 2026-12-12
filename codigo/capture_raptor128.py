"""Read-only128 snapshot. No debugger, suspension, writes or input injection."""
from pathlib import Path
import struct,json,sys,hashlib,datetime
R=Path(__file__).resolve().parent
def u32(b,o):return struct.unpack_from('>I',b,o)[0]
def unique(data,prefix):
 found=[];at=0
 while True:
  at=data.find(prefix,at)
  if at<0:break
  found.append(at);at+=4
 if len(found)!=1:raise ValueError(('Expected one data marker',prefix.hex(),found))
 return found[0]
def parse(ram,mod):
 assert len(ram)==0x800000
 marker=unique(mod,struct.pack('>8I',0x58313238,1,128,157,158,4,5,6144))
 actor=unique(mod,struct.pack('>4I',0x41503235,2,157,158));base=actor+32
 assert base+158*812+4<=len(mod)
 count=ram[0x8FD8C];rows=[]
 for i in range(157):
  a=base+i*812;kind=u32(mod,a)
  if not kind:continue
  rows.append(dict(physical_index=i,kind=kind,participant=mod[a+0x127],identity=mod[a+0x3B],team=mod[a+0x128],health=mod[a+0x1CA],state=hex(u32(mod,a+0x31C)),position=list(struct.unpack_from('>fff',mod,a+0x14)),active=mod[a+0x2FA],matrix_pointer=hex(u32(mod,a+0x1D4))))
 bt=unique(mod,struct.pack('>3I',0x42543634,2,128));roster=list(mod[bt+20:bt+148]);teams=list(mod[bt+152:bt+280])
 vec=unique(mod,struct.pack('>3I',0x56454336,1,128));wb=unique(mod,struct.pack('>3I',0x57423634,3,128))
 masks={}
 for name,magic,version,cap,offset,words,guardoffset in(('active',0x41435436,1,128,40,4,56),('contact',0x43544D31,2,157,52,5,72),('render',0x52444D31,2,157,40,5,60)):
  at=unique(mod,struct.pack('>3I',magic,version,cap));masks[name]=dict(words=list(struct.unpack_from('>'+str(words)+'I',mod,at+offset)),after=f'{u32(mod,at+guardoffset):08X}')
 for row in rows:
  i=row['participant']
  if i<count and i<128:
   row.update(roster=roster[i],logical_team=teams[i],ai_action=u32(mod,wb+40+(6*128+i)*4),ai_goal=u32(mod,wb+40+(3*128+i)*4),weapon_point=u32(mod,wb+40+(26*128+i)*4),plan_flag=u32(mod,vec+48+i*4))
 actual=[x for x in rows if x['physical_index']<min(count,128) and x['participant']==x['physical_index']]
 matrix=unique(mod,struct.pack('>3I',0x4D583634,2,6144));motion=unique(mod,struct.pack('>2I',0x4D503634,1))
 moved=u32(mod,motion+32)|(u32(mod,motion+36)<<32)|(u32(mod,motion+2096)<<64)|(u32(mod,motion+2100)<<96)
 counters={}
 for magic,name,names in((0x50554931,'pickup',['checks','resolved','changed','missing','last_identity','last_participant']),(0x57525431,'navigation',['resource','ticks','reroutes','filtered','last_actor','last_marker']),(0x57504E30,'weapons',['calls','respawns','resource','last_point','rejected'])):
  at=unique(mod,struct.pack('>2I',magic,1));counters[name]={key:u32(mod,at+8+i*4)for i,key in enumerate(names)}
 return dict(participants=count,humans=ram[0x8FD90],resource=hex(u32(ram,0xD23B0)),score_goal=ram[0xE0BF2],menu_cap=ram[0xAB742],actor_capacity=157,actor_records=158,
  pool_offset_in_mod=base,experimental_marker_offset=marker,actor_canaries=[f'{u32(mod,actor+28):08X}',f'{u32(mod,base+158*812):08X}'],
  byte_canaries=[f'{u32(mod,bt+i):08X}'for i in(16,148,280,412,576)],word_bank_canaries=[f'{u32(mod,wb+36):08X}',f'{u32(mod,wb+40+27*128*4):08X}'],
  actual_participant_actors=len(actual),unique_identities=len({x['identity']for x in actual}),unique_states=len({x['state']for x in actual}),
  participant_indices=sorted(x['participant']for x in actual),teams={str(t):teams[:min(count,128)].count(t)for t in set(teams[:min(count,128)])},
  actors=rows,masks=masks,counters=counters,moved_participants=[i for i in range(min(count,128))if moved&(1<<i)],
  matrix=dict(capacity=u32(mod,matrix+8),failures=u32(mod,matrix+40),used=u32(mod,matrix+48),peak=u32(mod,matrix+52)),
  caveat='Unsuspended read: fields may span adjacent simulation instants. Counts/motion are evidence, not complete gameplay certification.')
def swapped(data):
 out=bytearray(data)
 for i in range(0,len(data),4):out[i:i+4]=out[i:i+4][::-1]
 return bytes(out)
def main():
 if '--self-test'in sys.argv:
  raw=bytearray((R/'cbfd-native-source/mods/participant_vectors_roster64/build/mod_binary.bin').read_bytes());ram=bytearray(0x800000);ram[0x8FD8C]=128;ram[0x8FD90]=1;ram[0xE0BF2]=100
  a=unique(raw,struct.pack('>4I',0x41503235,2,157,158))+32
  for i in range(128):
   p=a+i*812;struct.pack_into('>I',raw,p,1 if i<102 else 31);raw[p+0x127]=i;raw[p+0x3B]=i+1;struct.pack_into('>I',raw,p+0x31C,0x80400000+i*1024)
  report=parse(ram,raw);assert report['actual_participant_actors']==report['unique_states']==report['unique_identities']==128
  assert report['actor_canaries']==['41435431','41435432']and report['word_bank_canaries']==['57424131','57424132']
  print(json.dumps(dict(result='PASSED',synthetic_actors=128,parser_only=True)));return
 import ctypes as C
 from ctypes import wintypes as W
 pid=int(sys.argv[1]);k=C.WinDLL('kernel32',use_last_error=True)
 k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
 k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)];k.ReadProcessMemory.restype=W.BOOL
 class MBI(C.Structure):_fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('PartitionId',W.WORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
 k.VirtualQueryEx.argtypes=[W.HANDLE,C.c_void_p,C.POINTER(MBI),C.c_size_t];k.VirtualQueryEx.restype=C.c_size_t
 k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)];k.QueryFullProcessImageNameW.restype=W.BOOL
 k.CloseHandle.argtypes=[W.HANDLE]
 h=k.OpenProcess(0x410,False,pid)
 if not h:raise OSError(C.get_last_error(),'Query/read process')
 def read(address,n):
  b=C.create_string_buffer(n);got=C.c_size_t()
  if not k.ReadProcessMemory(h,address,b,n,C.byref(got))or got.value!=n:raise OSError(C.get_last_error(),'ReadProcessMemory')
  return b.raw
 try:
  name=C.create_unicode_buffer(32768);length=W.DWORD(len(name));assert k.QueryFullProcessImageNameW(h,0,name,C.byref(length))
  assert Path(name.value).resolve()==(R/'native-test/ConkerRecomp.exe').resolve(),'PID is not this experimental copy'
  inventory=json.loads((R/'rom_inventory.json').read_text());game=(R/'game.bin').read_bytes();signature=swapped(game[inventory['code_size']+0x60:inventory['code_size']+0x80]);at=0;found=[]
  while at<0x800000000000:
   m=MBI()
   if not k.VirtualQueryEx(h,at,C.byref(m),C.sizeof(m)):break
   base=m.BaseAddress or 0;size=m.RegionSize
   if m.State==0x1000 and not m.Protect&0x100 and m.Protect&255 in(2,4,8,0x20,0x40,0x80)and size>=0x1400000:
    try:
     if read(base+0x82B80,len(signature))==signature:found.append(base)
    except OSError:pass
   if not size:break
   at=base+size
  assert len(found)==1,('Ambiguous RDRAM mappings',found)
  base=found[0];ram=swapped(read(base,0x800000));mod=swapped(read(base+0x1000000,0x400000));report=parse(ram,mod)
  stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out=R/'captures128'/stamp;out.mkdir(parents=True,exist_ok=False)
  (out/'ram.bin').write_bytes(ram);(out/'mod.bin').write_bytes(mod)
  report.update(pid=pid,executable=name.value,host_ram_base=hex(base),capture=str(out),paused=False,process_writes=False)
  (out/'snapshot.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in report.items()if k!='actors'},indent=2))
 finally:k.CloseHandle(h)
if __name__=='__main__':main()
