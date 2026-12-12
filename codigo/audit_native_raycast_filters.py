"""Prepared-code raycast caller inventory; no widening or runtime claim."""
from pathlib import Path
import json,struct,hashlib,tomllib,sys
import native_actor_pool_support as a
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
prepared=(ROOT/'native-prepared-game.bin').read_bytes()
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
current=set(json.loads((ROOT/'native-events-build.json').read_text())['replacements'])
target=0x15081690;jal=0x0C000000|((target>>2)&0x3FFFFFF);calls=[]
def context(lo,hi):
    return [dict(pc=hex(i.address),word=i.bytes.hex(),assembly=i.mnemonic+' '+i.op_str) for i in md.disasm(prepared[lo-0x15000000:hi-0x15000000],lo)]
for at in range(0,len(prepared)-3,4):
    if struct.unpack_from('>I',prepared,at)[0]!=jal:continue
    pc=0x15000000+at;owner=a.owner(pc);f=a.functions[owner]
    stores=[]
    for pos in range(max(owner,pc-320),pc+8,4):
        w=a.word(pos)
        if w>>26==43 and w>>21&31==29 and w&65535==0x38:stores.append((pos,w>>16&31))
    assert len(stores)==1,(hex(pc),stores)
    pos,reg=stores[0];assert pos<owner+f['size']
    calls.append(dict(call=hex(pc),owner=f['name'],already_replaced=f['name'] in current,
        mask_store=hex(pos),mask_register=reg,mask_zero=reg==0,store_is_call_delay=pos==pc+4,
        context=context(max(owner,pc-192),pc+8),
        native_customizations=[p for kind in ('instruction','hook') for p in config['patches'].get(kind,[]) if p.get('func')==f['name']]))
assert len(calls)==16 and sum(not c['mask_zero'] for c in calls)==5
# Exact code/data pointers are an inventory, not proof that JALR paths are absent.
_,_,data,*_=unpack((ROOT/'baseline.z64').read_bytes())
pointers=[]
for blob,base,name in ((prepared,0x15000000,'prepared code'),(data,0x80082B20,'retail data')):
    for at in range(0,len(blob)-3,4):
        if struct.unpack_from('>I',blob,at)[0]==target:pointers.append(dict(section=name,address=hex(base+at)))
owner=a.owner(target);f=a.functions[owner]
report=dict(status='Read-only prepared-code filter inventory; not widened',prepared_sha256=hashlib.sha256(prepared).hexdigest(),
    prepared_rewrites=a.rewrite_count,raycast=hex(target),function_size=f['size'],calls=calls,
    direct_calls=16,zero_masks=11,nonzero_masks=5,exact_pointer_references=pointers,
    raycast_native_customizations=[p for kind in ('instruction','hook') for p in config['patches'].get(kind,[]) if p.get('func')==f['name']],
    existing_stack_draft_words=sum(0x81690<=int(p['offset'],16)<0x81C20 for p in json.loads((ROOT/'capacity-scratch-draft.json').read_text())['patches']),
    limitations=['Nonzero masks require writer provenance and expansion beyond32 bits','Exact pointers do not prove absence of indirect calls',
        'No caller mask or raycast loop changed; actors25 and participants16 remain'])
(ROOT/'native-raycast-filter-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ('calls',)},indent=2))
