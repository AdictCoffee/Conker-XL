"""Read-only evidence for the extra-memory rehearsal; not a capacity patch."""
from pathlib import Path
import json,struct,sys
ROOT=Path(__file__).resolve().parent
ram=Path(sys.argv[1]).read_bytes()
def word(at): return struct.unpack_from('>I',ram,at)[0]
report={'captured_rdram_bytes':len(ram),'expansion_region_available':len(ram)==0x800000,
        'kernel_heap_end_pointer':hex(word(0x38098)),
        'kernel_heap_first_block':hex(word(0x380b4)),
        'proposed_actor_pool':{'start':'0x80410000','bytes_for_existing26_records':26*812},
        'limitations':['Readable extra RAM and an observed heap bound do not prove every access has been relocated.',
                       'The pool and every initializer must be audited before participant count64.']}
if len(ram)==0x800000:
    upper=ram[0x400000:]
    report['upper4mb_nonzero_bytes']=sum(b!=0 for b in upper)
    report['proposed_pool_initially_zero']=not any(ram[0x410000:0x410000+26*812])
    report['heap_outside_proposed_pool']=word(0x38098)<=0x80410000
(ROOT/'expansion-ram-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
