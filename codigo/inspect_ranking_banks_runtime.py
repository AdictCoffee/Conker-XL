"""Verify resident ranking helpers and original16x16 mirrors in saved RAM."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent;sample=Path(sys.argv[1]);name=sys.argv[2] if len(sys.argv)>2 else 'raptor16-ranking64-v1'
ram=sample.read_bytes();meta=json.loads((ROOT/(name+'.json')).read_text());assert len(ram)==0x800000
u32=lambda at:struct.unpack_from('>I',ram,at)[0];assert u32(0x2be04)==0
helpers=[]
for h in meta['ranking_helpers']:
    offset=int(h['offset'],16);ptr=u32(0x43b40+(offset//4096)*8);blob=bytes.fromhex(h['new'])
    match=bool(ptr and ram[ptr+(offset&4095):ptr+(offset&4095)+len(blob)]==blob)
    assert not ptr or match,(h['kind'],hex(ptr))
    helpers.append({'kind':h['kind'],'resident':bool(ptr),'matches':match})
ptr=u32(0xd23b0);count=ram[0x8fd8c];different=[]
if ptr:
    base=ptr&0x1fffffff
    for row in range(16):
        for col in range(16):
            old=ram[base+0x15b4+row*16+col];new=ram[0x43d100+row*64+col]
            if old!=new:different.append({'row':row,'column':col,'legacy':old,'expanded':new})
if count==16:assert ptr
report={'rom':name,'sample':str(sample.resolve()),'participants':count,'resource_pointer':hex(ptr),
        'resident_helpers':sum(h['resident'] for h in helpers),'helpers':helpers,
        'low16x16_matches_asset':not different,'different_entries':different,
        'limitations':['No64 participants','Stack-frame capacity verified offline; live routine not sampled here']}
sample.with_name(sample.stem+'-ranking-banks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));assert not different
