"""Read internal actor allocation from an existing captured RAM image."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent
ram=Path(sys.argv[1]).read_bytes();assert len(ram)==0x800000
base=0x418000;cap=77;stride=0x32c
states=[struct.unpack_from('>I',ram,base+i*stride)[0] for i in range(cap+1)]
assert states[-1]==0,'Sentinel record became active'
pages=[struct.unpack_from('>I',ram,0x43b40+i*8)[0] for i in range(508)]
assert all(not at or at%4096==0 and at<0x400000 for at in pages)
assert not any(ram[0xcc2d0:0xd1548])
report={'capture':Path(sys.argv[1]).name,'participants':ram[0x8fd8c],
    'internal_capacity':cap,'active_actor_slots':[i for i,v in enumerate(states[:-1]) if v],
    'sentinel_inactive':True,'old_pool_zero':True,'guest_page_table_valid':True,
    'actor_pool_end':hex(0x80000000+base+(cap+1)*stride),'effects_base':'0x80428000',
    'heap_end':hex(struct.unpack_from('>I',ram,0x38098)[0]),
    'limitation':'Observed16-participant match; does not establish64-participant gameplay.'}
(ROOT/'capacity77-runtime-layout.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
