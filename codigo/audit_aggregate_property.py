"""Read-only inventory of aggregate property dispatch and direct callers.

An exact pointer/JAL inventory is not complete indirect-call analysis.
"""
from pathlib import Path
import json,struct,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
from rom_tool import unpack
name='raptor16-render77-v1'
parts,_,data,*_=unpack((ROOT/(name+'.z64')).read_bytes(),511)
code=b''.join(parts);md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
def context(pc,before=48,after=28):
    lo=max(0x15000000,pc-before);hi=min(0x15000000+len(code),pc+after)
    return [f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}' for i in md.disasm(code[lo-0x15000000:hi-0x15000000],lo)]
target=0x1509fe0c;jal=0x0c000000|((target>>2)&0x3ffffff)
calls=[];pointers=[]
for blob,base,kind in ((code,0x15000000,'code'),(data,0x80082b20,'data')):
    for at in range(0,len(blob)-3,4):
        value=struct.unpack_from('>I',blob,at)[0]
        if value==target:pointers.append({'address':hex(base+at),'section':kind,'surrounding_words':[hex(v) for v in struct.unpack('>12I',blob[max(0,at-16):max(0,at-16)+48])]})
        if kind=='code' and value==jal:calls.append({'pc':hex(base+at),'context':context(base+at)})
jump_base=0x8009f500
cases=[{'property':26+n,'target':hex(struct.unpack_from('>I',data,jump_base-0x80082b20+n*4)[0])} for n in range(20)]
dispatch=[]
for entry in (0x1509be40,0x150ae118):
    entry_jal=0x0c000000|((entry>>2)&0x3ffffff)
    found=[]
    for at in range(0,len(code)-3,4):
        if struct.unpack_from('>I',code,at)[0]==entry_jal:
            values={0:0};pending_clobber=False
            for pos in range(max(0,at-96),at+8,4):
                w=struct.unpack_from('>I',code,pos)[0];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31
                si=(w&65535)-(65536 if w&32768 else 0)
                if op==15:values[rt]=(w&65535)<<16
                elif op in (9,13):
                    if rs in values:values[rt]=((values[rs]+si) if op==9 else (values[rs]|(w&65535)))&0xffffffff
                    else:values.pop(rt,None)
                elif op==0 and w&63 in (33,37):
                    if rs in values and rt in values:values[rd]=((values[rs]+values[rt]) if w&63==33 else values[rs]|values[rt])&0xffffffff
                    else:values.pop(rd,None)
                elif op in (32,33,35,36,37):values.pop(rt,None)
                elif op in (1,4,5,6,7,20,21,22,23) or op==0 and w&63 in (8,9):values={0:0}
                if pending_clobber and pos<at:values={k:v for k,v in values.items() if k==0 or 16<=k<=23 or k in (28,29,30)}
                pending_clobber=op==3 and pos<at
                values[0]=0
            found.append({'pc':hex(0x15000000+at),'local_constant_args':{str(n):hex(values[n]) for n in range(4,8) if n in values},
                          'context':context(0x15000000+at,96,96)})
    dispatch.append({'entry':hex(entry),'direct_calls':found})
report={'rom':name,'getter':hex(target),'aggregate_entry':'0x1509fe8c','cases':cases,
        'direct_calls':calls,'exact_pointer_references':pointers,'aggregate_context':context(0x1509fe8c,0,0x5c),
        'dispatch_index':4,'dispatch_base':'0x80088498','packed_type_nibble':5,'aggregate_property':29,
        'indirect_call_sites':[{'pc':'0x1509bf90','context':context(0x1509bf90,44,28)},
                               {'pc':'0x150ae180','context':context(0x150ae118,0,0x80)}],
        'dispatch_entry_calls':dispatch,
        'limitations':['Exact word references only; computed or memory-loaded dispatch remains manual work','No runtime or ROM modification']}
(ROOT/'aggregate-property-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('aggregate_context','indirect_call_sites','dispatch_entry_calls')},indent=2))
print('Dispatch entries:',[(r['entry'],len(r['direct_calls'])) for r in dispatch])
print('Locally constant property29 calls:',json.dumps([r for d in dispatch for r in d['direct_calls'] if r['local_constant_args'].get('6')=='0x1d'],indent=2))
