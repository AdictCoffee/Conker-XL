"""Compare resident raycast instructions with the tested ROM, read-only."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent
sample=sys.argv[1];ram=(ROOT/sample).read_bytes();assert len(ram)==0x800000
manifest=json.loads((ROOT/'raptor16-raycast77-v1.json').read_text())
page=0x81690//4096;ptr=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
assert ptr==0 or ptr%4096==0 and ptr<0x400000
patches=[p for p in manifest['patches'] if 0x81690<=int(p['offset'],16)<0x81c20]
matching=None
if ptr:
    matching=all(ram[ptr+(int(p['offset'],16)&4095):ptr+(int(p['offset'],16)&4095)+4].hex()==p['new'] for p in patches)
    assert matching,'Resident raycast instructions differ from the tested ROM'
report={'sample':sample,'raycast_page_pointer':hex(ptr),'resident_patch_count':len(patches) if ptr else 0,
    'resident_instructions_match':matching,'actor_capacity':77,'frame_bytes':360,
    'actual_participants':ram[0x8fd8c],
    'limitations':'Resident bytes prove the correct code was loaded, not that every path executed. An evicted page is not a failure.'}
(ROOT/(Path(sample).stem+'-raycast-code.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
