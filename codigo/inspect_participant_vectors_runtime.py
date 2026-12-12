"""Read saved RAM to check vector helpers, initialization and asset mirrors."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent;sample=Path(sys.argv[1]);name='raptor16-vectors64-v1'
ram=sample.read_bytes();meta=json.loads((ROOT/(name+'.json')).read_text());assert len(ram)==0x800000
u32=lambda at:struct.unpack_from('>I',ram,at)[0]
assert u32(0x2be04)==0
helpers=[]
for h in meta['participant_vector_helpers']:
    at=int(h['offset'],16);ptr=u32(0x43b40+(at//4096)*8);blob=bytes.fromhex(h['new'])
    match=bool(ptr and ram[ptr+(at&4095):ptr+(at&4095)+len(blob)]==blob)
    assert not ptr or match,(h['kind'],h['hook'],hex(ptr))
    helpers.append({'kind':h['kind'],'hook':h['hook'],'resident':bool(ptr),'matches':match})
ptr=u32(0xd23b0);count=ram[0x8fd8c];banks=[]
for old,new in meta['participant_vector_banks'].items():
    different=[];bank=int(old,16);dest=int(new,16)&0x1fffffff
    if ptr:
        base=ptr&0x1fffffff
        for index in range(16):
            a=u32(base+bank+index*4);b=u32(dest+index*4)
            if a!=b:different.append({'index':index,'legacy':hex(a),'expanded':hex(b)})
    banks.append({'offset':old,'bank':new,'low16_matches_asset':not different,'different_entries':different,
                  'extra48_values':sorted({hex(u32(dest+index*4)) for index in range(16,64)})})
if count==16:assert ptr and u32(int(meta['participant_vector_marker'],16)&0x1fffffff)==0x56454332
report={'rom':name,'sample':str(sample.resolve()),'participants':count,'resource_pointer':hex(ptr),
        'marker':hex(u32(int(meta['participant_vector_marker'],16)&0x1fffffff)),
        'resident_helpers':sum(h['resident'] for h in helpers),'helpers':helpers,'banks':banks,
        'limitations':['No64 participants','Live running RAM reads are not atomic','Bounded alias inventory may miss accesses']}
sample.with_name(sample.stem+'-participant-vectors.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));assert all(b['low16_matches_asset'] for b in banks)
