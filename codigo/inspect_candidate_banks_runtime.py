"""Verify captured candidate matrices and their resident helper code."""
from pathlib import Path
import json,struct,sys
ROOT=Path(__file__).resolve().parent;sample=Path(sys.argv[1])
name=sys.argv[2] if len(sys.argv)>2 else 'raptor16-candidates64-v1'
ram=sample.read_bytes();meta=json.loads((ROOT/(name+'.json')).read_text())
assert len(ram)==0x800000
u32=lambda at:struct.unpack_from('>I',ram,at)[0]
assert u32(0x2be04)==0
helpers=[]
for h in meta['candidate_helpers']:
    offset=int(h['offset'],16);page=offset//4096;physical=u32(0x43b40+page*8)
    blob=bytes.fromhex(h['new']);match=bool(physical and ram[physical+offset%4096:physical+offset%4096+len(blob)]==blob)
    assert not physical or match,(h['kind'],hex(physical))
    helpers.append({'kind':h['kind'],'resident':bool(physical),'matches':match})
ptr=u32(0xd23b0);resource=ptr&0x1fffffff;count=ram[0x8fd8c];marker=u32(0x43d000)
banks=[]
if ptr:
    assert resource+0x1800<=len(ram)
    for label,old,new in (('ids',0x5dc,0x435000),('weights',0x9dc,0x439000)):
        different=[]
        for row in range(16):
            for col in range(16):
                a=u32(resource+old+(row*16+col)*4);b=u32(new+(row*64+col)*4)
                if a!=b:different.append({'row':row,'column':col,'legacy':hex(a),'expanded':hex(b)})
        banks.append({'bank':label,'low16x16_matches':not different,'different_entries':different,
                      'rows_with_data':sum(any(ram[new+row*256:new+(row+1)*256]) for row in range(64))})
if count==16:assert ptr and marker==0x43414e44,'Candidate matrices not initialized'
report={'rom':name,'sample':str(sample.resolve()),'participants':count,'resource_pointer':hex(ptr),
        'marker':hex(marker),'resident_helpers_match':True,'helpers':helpers,'banks':banks,
        'limitations':['Running page-by-page captures may differ across frames','64x64 storage is not64 live participants']}
sample.with_name(sample.stem+'-candidate-banks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
assert all(b['low16x16_matches'] for b in banks),'Mirror differences preserved in report'
