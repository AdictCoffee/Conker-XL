"""Trace the five nonzero masks to fields, forwarding parameters and producer."""
from pathlib import Path
import json,struct,sys
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
raw=(ROOT/'native-prepared-game.bin').read_bytes()
def context(pc,before=96,after=8):
    lo=max(a.owner(pc),pc-before);hi=min(a.owner(pc)+a.functions[a.owner(pc)]['size'],pc+after)
    return [dict(pc=hex(i.address),word=i.bytes.hex(),assembly=i.mnemonic+' '+i.op_str) for i in md.disasm(raw[lo-0x15000000:hi-0x15000000],lo)]
def callers(target):
    jal=0x0C000000|((target>>2)&0x3FFFFFF)
    return [dict(pc=hex(0x15000000+p),owner=a.functions[a.owner(0x15000000+p)]['name'],context=context(0x15000000+p,144)) for p in range(0,len(raw)-3,4) if struct.unpack_from('>I',raw,p)[0]==jal]
origins=[dict(call='0x151c1304',load='0x151c1300',expected=0x8E0C00CC,kind='object field',base_register=16,field_offset=204),
    dict(call='0x151c1e40',load='0x151c1df0',expected=0x8FBE00DC,kind='forwarded parameter',owner='0x151c1d5c',frame=168,local_offset=220,caller_offset=52),
    dict(call='0x151c44b8',load='0x151c44b0',expected=0x8E0C00AC,kind='object field',base_register=16,field_offset=172),
    dict(call='0x151c4c98',load='0x151c4c60',expected=0x8FB80178,kind='forwarded parameter',owner='0x151c4b0c',frame=312,local_offset=376,caller_offset=64),
    dict(call='0x151c4e24',load='0x151c4df4',expected=0x8FAA0178,kind='forwarded parameter',owner='0x151c4b0c',frame=312,local_offset=376,caller_offset=64)]
for item in origins:
    pc=int(item['load'],16);assert a.word(pc)==item['expected'];item['context']=context(pc,32,20)
    if item['kind']=='forwarded parameter':
        frameword=a.word(int(item['owner'],16));assert frameword>>16==0x27BD and (0x10000-(frameword&65535))==item['frame']
        assert item['local_offset']-item['frame']==item['caller_offset']
assert a.word(0x151C2440)==0x2408FFFF # all excluded unless producer replaces it
assert a.word(0x151C2454)==0x0C000000|((0x151D5B6C>>2)&0x3FFFFFF)
assert a.word(0x151C2464)==0x00404025 and a.word(0x151C24D4)==0xAFA80040
assert a.word(0x150F75E8)==0xAFA00040
# Producer starts with all bits set and clears one actor bit after geometry hit.
producer=0x151D5B6C
assert [a.word(pc) for pc in (0x151D5BB8,0x151D5D0C,0x151D5D10,0x151D5D14,0x151D5D20)]==[0x2414FFFF,0x02295004,0x01405827,0x028BA024,0x29810019]
writers=[]
for pos in range(0,len(raw)-3,4):
    w=struct.unpack_from('>I',raw,pos)[0];pc=0x15000000+pos
    if w>>26==43 and w>>21&31!=29 and w&65535 in (172,204):
        try:owner=a.owner(pc)
        except AssertionError:continue
        writers.append(dict(pc=hex(pc),owner=a.functions[owner]['name'],field_offset=w&65535,context=context(pc),verified_same_object_type=False))
report=dict(status='Read-only origins verified; no mask widening installed',origins=origins,
    forwarding_callers={hex(p):callers(p) for p in (0x151C1D5C,0x151C4B0C,0x151C196C)},
    producer=dict(function=hex(producer),callers=callers(producer),initial_mask='0xffffffff',
        operation='Clear bit for intersecting eligible actor; remaining actors excluded',
        shift_pc='0x151d5d0c',and_pc='0x151d5d14',scan_limit=25,already_actor_replacement=True),
    two_raycasts_share_same_forwarded_mask=True,
    object_field_writer_candidates=writers,
    findings=['Forwarder151C4B0C takes mask at caller SP+0x40; one caller passes zero, the other -1 or producer result',
        'Forwarder151C1D5C takes mask at caller SP+0x34, via151C196C SP+0x28',
        'Widening a -1 exclusion mask must preserve all-excluded upper bits; zero-extending would change behavior',
        'The producer itself uses variable32-bit shifts and must be widened before its actor scan exceeds31'],
    limitations=['Field AC/CC writers are candidates until object-type provenance is established',
        'Direct-call inventories do not prove absence of indirect call paths','No actors or participants increased'])
(ROOT/'native-raycast-mask-origins.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(origins=len(origins),producer_callers=len(report['producer']['callers']),field_writer_candidates=len(writers),status=report['status']),indent=2))
