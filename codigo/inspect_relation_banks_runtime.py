"""Verify both64-bit relationship channels in a fresh captured RAM file."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent;sample=Path(sys.argv[1])
name=sys.argv[2] if len(sys.argv)>2 else 'raptor16-relations64-v1'
ram=sample.read_bytes();meta=json.loads((ROOT/(name+'.json')).read_text());assert len(ram)==0x800000
u32=lambda at:struct.unpack_from('>I',ram,at)[0]
assert u32(0x2be04)==0
helpers=[]
for h in meta['relation_helpers']:
    offset=int(h['offset'],16);ptr=u32(0x43b40+(offset//4096)*8);blob=bytes.fromhex(h['new'])
    match=bool(ptr and ram[ptr+(offset&4095):ptr+(offset&4095)+len(blob)]==blob)
    assert not ptr or match,(h['kind'],h['hook'],hex(ptr))
    helpers.append({'kind':h['kind'],'hook':h['hook'],'resident':bool(ptr),'matches':match})
ptr=u32(0xd23b0);base=ptr&0x1fffffff;count=ram[0x8fd8c];marker=u32(0x434900)
different=[];rows=[]
if ptr:
    for row in range(16):
        values=struct.unpack_from('>IIII',ram,0x434500+row*16)
        packed=(values[0]&65535)|((values[2]&65535)<<16);legacy=u32(base+0x16c0+row*4)
        if packed!=legacy:different.append({'row':row,'legacy':hex(legacy),'expanded':hex(packed)})
        rows.append({'row':row,'words':[hex(v) for v in values]})
if count==16:assert ptr and marker==0x50414952
report={'rom':name,'sample':str(sample.resolve()),'participants':count,'resource_pointer':hex(ptr),'marker':hex(marker),
        'low16x16_channels_match_asset':not different,'different_rows':different,
        'resident_helpers':sum(h['resident'] for h in helpers),'helpers':helpers,'first16_rows':rows,
        'limitations':['Running page-by-page capture may differ across frames','Legacy script return still packed32 bits','No64 live participants']}
sample.with_name(sample.stem+'-relation-banks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('helpers','first16_rows')},indent=2))
assert not different,'Mirror differences preserved in report'
