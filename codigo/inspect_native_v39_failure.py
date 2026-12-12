from pathlib import Path
import sys,json,struct,re
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
import native_actor_pool_support as a
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
for x in md.disasm(b''.join(struct.pack('>I',a.word(pc)) for pc in range(0x1507BB28,0x1507BDA4,4)),0x1507BB28):print(hex(x.address),x.mnemonic,x.op_str)
d=json.loads((R/'native-roster64-v39-retry-exception.json').read_text());e=d['exceptions'][0];r={k:int(v,16) for k,v in e['registers'].items()}
stack=bytes.fromhex(e['stack']);ctx_at=r['rbx']-r['rsp'];ctx=stack[ctx_at:ctx_at+768]
print('CTX',hex(ctx_at))
if len(ctx)>=256:
    for i,v in enumerate(struct.unpack_from('<32Q',ctx)):print('r'+str(i),hex(v))
ram=Path(e['snapshot']['ram']).read_bytes();mod=Path(e['snapshot']['mod']).read_bytes()
B=R/'cbfd-native-source/mods/participant_vectors_roster64/build'
S={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
boot=json.loads((R/'native-roster64-v39-reboot-read.json').read_text(encoding='utf-8-sig'))['found'][0]
pool=int(boot['native_actor_pool']['pool_address'],16)
def get(addr,n):
    if 0x80000000<=addr<0x80800000:return ram[addr-0x80000000:addr-0x80000000+n]
    if 0x81000000<=addr<0x81400000:return mod[addr-0x81000000:addr-0x81000000+n]
    return b''
def word(addr):return struct.unpack('>I',get(addr,4))[0]
print('CURRENT',hex(word(0x800D154C)))
current=word(0x800D154C);kind=get(current+4,1)[0]
print('KIND',hex(kind),'table',hex(0x800D1588+kind*4))
resource=word(0x800D1588+kind*4);print('RESOURCE',hex(resource))
if resource:
    commands=word(resource-16);print('COMMANDS',hex(commands),'data',get(commands,112).hex())
print('FALLBACK',get(0x80086A88,128).hex())
print('POOL',hex(pool),'candidate218',hex((r['rdx']&0xffffffff)-0x218),'index',((r['rdx']&0xffffffff)-0x218-pool)/812)
for i in range(77):
    rec=mod[pool-0x81000000+i*812:pool-0x81000000+(i+1)*812]
    print('ACTOR',i,'id',rec[0x3b],'script-id',rec[0x13f],'active',rec[0x2fa],'kind',hex(struct.unpack_from('>I',rec)[0]),'model',hex(struct.unpack_from('>I',rec,0x144)[0]),'matrices',hex(struct.unpack_from('>I',rec,0x1d4)[0]),'commands',hex(struct.unpack_from('>I',rec,0x218)[0]),'commandtype',rec[0x232],'timer',struct.unpack_from('>H',rec,0x21c)[0],'pos',struct.unpack_from('>3f',rec,0x14))
