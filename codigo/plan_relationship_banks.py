"""Inventory pair banks and scalar-return callers without editing ROM."""
from pathlib import Path
import json,struct,sys
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
from rom_tool import unpack
source='raptor16-floats64-v1';parts,_,data,*_=unpack((ROOT/(source+'.z64')).read_bytes(),511);code=b''.join(parts)
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
refs=json.loads((ROOT/'computed-resource-bank-refs.json').read_text())['accesses']
def context(pc,before=40,after=36):
    return [f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}' for i in md.disasm(code[pc-0x15000000-before:pc-0x15000000+after],pc-before)]
selected={}
for ref in refs:
    offset=int(ref['resource_offset'],16)
    if 0x5cc<=offset<0x5ec or 0x9cc<=offset<0x9ec or 0x16c0<=offset<0x1700:
        pc=int(ref['pc'],16);selected.setdefault(pc,{'pc':ref['pc'],'offsets':set(),'context':context(pc)})['offsets'].add(ref['resource_offset'])
for row in selected.values():row['offsets']=sorted(row['offsets'])
callers={}
for target in (0x1508c1a4,0x1508c5b8):
    jal=0x0c000000|((target>>2)&0x3ffffff)
    callers[hex(target)]=[{'pc':hex(0x15000000+n),'context':context(0x15000000+n,64,96)} for n in range(0,len(code)-3,4) if struct.unpack_from('>I',code,n)[0]==jal]
report={'source':source,'references':list(selected.values()),'direct_callers':callers,
        'known_shape':{'0x16c0':'16 rows, two16-bit channels; constants00010001/00040004/000b000b/000c000c shift by participant index',
                       '0x5dc':'Dimensions/stride require actual index-expression analysis','0x9dc':'Dimensions/stride require actual index-expression analysis'},
        'limitations':['Inventory derives from bounded pre-float resource pointer analysis','Direct calls exclude script dispatch, indirect calls and tail calls','Channels must both widen; upper half is in use','No ROM or runtime mutation']}
(ROOT/'relationship-bank-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'references':len(selected),'direct_callers':{k:len(v) for k,v in callers.items()},
                  'matrix_operations':[r for r in selected.values() if any(0x5cc<=int(v,16)<0x5ec or 0x9cc<=int(v,16)<0x9ec for v in r['offsets'])]},indent=2))
