"""Observe resource-release patch and high actor models in an existing sample."""
from pathlib import Path
import json,struct,sys
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
sample=Path(sys.argv[1]);name=sys.argv[2] if len(sys.argv)>2 else 'raptor16-contact77-v2'
ram=sample.read_bytes();assert len(ram)==0x800000
code=b''.join(unpack((ROOT/(name+'.z64')).read_bytes(),511)[0])
u32=lambda at:struct.unpack_from('>I',ram,at)[0]
pc=0x150847d0;offset=pc-0x15000000;page=offset//4096;ptr=u32(0x43b40+page*8)
expected=code[offset:offset+4];actual=ram[ptr+offset%4096:ptr+offset%4096+4] if ptr else None
assert not ptr or actual==expected
actors=[]
for n in range(77):
    at=0x418000+n*0x32c;kind=u32(at);model=ram[at+4]
    if not kind:continue
    primary=u32(0xd19a0+model*4);secondary=u32(0xd1c90+model*4);render=u32(at+0x1d4)
    deps=u32(at+0x2c4);count=ram[at+0x2c9]
    physical=deps&0x1fffffff
    actors.append({'slot':n,'kind':kind,'model':model,'render_pointer':hex(render),
        'primary':hex(primary),'secondary':hex(secondary),
        'dependency_count':count,'dependencies':list(ram[physical:physical+count]) if deps and physical+count<len(ram) else None})
report={'sample':str(sample.resolve()),'rom':name,'participants':ram[0x8fd8c],
        'fault_context':hex(u32(0x2be04)),'patch_pc':hex(pc),'patch_page_physical':hex(ptr),
        'expected_word':expected.hex(),'resident_patch_matches':bool(ptr and actual==expected),
        'active_high_slots':[a for a in actors if a['slot']>=25],
        'rendered_actors_missing_secondary':[a for a in actors if a['model']<187 and a['render_pointer']!='0x0' and a['secondary']=='0x0'],
        'actors':actors,
        'limitations':['A snapshot cannot establish when a resource was loaded or freed','Rendered missing-secondary candidates require per-model interpretation']}
output=sample.with_name(sample.stem+'-resources.json');output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='actors'},indent=2))
