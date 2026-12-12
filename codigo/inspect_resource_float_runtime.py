"""Read-only snapshot verification for resident helpers and low16 mirrors."""
from pathlib import Path
import struct,json,sys
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
sample=Path(sys.argv[1]);name=sys.argv[2] if len(sys.argv)>2 else 'raptor16-floats64-v1'
ram=sample.read_bytes();meta=json.loads((ROOT/(name+'.json')).read_text());assert len(ram)==0x800000
u32=lambda at:struct.unpack_from('>I',ram,at)[0]
assert u32(0x2be04)==0,'Guest fault context present'
resident=[]
for h in [*meta['float_bank_helpers'],meta['float_bank_init']]:
    offset=int(h['offset'],16);page=offset//4096;physical=u32(0x43b40+page*8);expected=bytes.fromhex(h['new'])
    assert offset%4096+len(expected)<=4096
    match=bool(physical and ram[physical+offset%4096:physical+offset%4096+len(expected)]==expected)
    assert not physical or match,(h.get('memory_pc','initializer'),hex(physical))
    resident.append({'offset':hex(offset),'page':page,'resident':bool(physical),'matches':match})
ptr=u32(0xd23b0);base=ptr&0x1fffffff;marker=u32(0x434400);count=ram[0x8fd8c]
banks=[]
if ptr:
    assert base+0x18a8<=len(ram)
    for old,new in meta['float_banks'].items():
        legacy=base+int(old,16);current=int(new,16)&0x1fffffff
        match=ram[legacy:legacy+64]==ram[current:current+64]
        banks.append({'resource_offset':old,'new_bank':new,'low16_matches_asset':match,
                      'different_rows':[{'index':n,'asset':hex(u32(legacy+n*4)),'expanded':hex(u32(current+n*4))} for n in range(16) if u32(legacy+n*4)!=u32(current+n*4)],
                      'first16_words':[hex(u32(current+n*4)) for n in range(16)],
                      'extra48_nonzero_rows':sum(bool(u32(current+n*4)) for n in range(16,64))})
if count==16:
    assert ptr and marker==0x464c5434,'Float banks not initialized during match'
report={'rom':name,'sample':str(sample.resolve()),'participants':count,'resource_pointer':hex(ptr),
        'init_marker':hex(marker),'resident_helpers':sum(v['resident'] for v in resident),'helper_count':len(resident),
        'resident_helpers_match':True,'banks':banks,'helpers':resident,
        'limitations':['Low16 mirror equality is point-in-time, not proof of all aliases','64 rows are not64 live participants']}
sample.with_name(sample.stem+'-float-banks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='helpers'},indent=2))
assert all(b['low16_matches_asset'] for b in banks),'Low16 mirror differences saved to report'
