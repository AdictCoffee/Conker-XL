"""Verify a captured table-relocation RAM sample; no process access or writes."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent
label=sys.argv[1]
filename=sys.argv[2] if len(sys.argv)>2 else 'ram-18796.bin'
name=sys.argv[3] if len(sys.argv)>3 else 'raptor16-tables64-v1'
ram=(ROOT/filename).read_bytes();assert len(ram)==0x800000
assert struct.unpack_from('>I',ram,0x431750)[0]==0x54424c40,'New helper did not initialize the table marker'
assert struct.unpack_from('>I',ram,0x2be04)[0]==0,'Guest fault context present'
assert ram[0x3330:0x3334].hex()=='27bdffd8'
rom_manifest=json.loads((ROOT/(name+'.json')).read_text())
page_entries=rom_manifest.get('page_table_entries',508)
for page in range(page_entries):
    v=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
    assert v==0 or v%4096==0 and v<0x400000,(page,hex(v))
helper=bytes.fromhex(rom_manifest['extension']['new'])
helper_page=int(rom_manifest['extension']['offset'],16)//4096
physical=struct.unpack_from('>I',ram,0x43b40+helper_page*8)[0]
helper_offset=int(rom_manifest['extension']['offset'],16)&4095
resident_match=bool(physical and ram[physical+helper_offset:physical+helper_offset+len(helper)]==helper)
assert not physical or resident_match,'Resident extension differs from ROM'
count=ram[0x8fd8c];assert 1<=count<=16
report={'label':label,'rom':name,'ram_bytes':len(ram),'participants':count,'humans':ram[0x8fd90],
    'mode':ram[0xe0b94],'boot_helper_marker':hex(struct.unpack_from('>I',ram,0x431750)[0]),
    'final_code_page':hex(physical),'resident_helper_matches_rom':resident_match,
    'roster':list(ram[0x430000:0x430000+count]),'teams':list(ram[0x430040:0x430040+count]),
    'types':list(ram[0x430080:0x430080+count]),'event_mask':hex(struct.unpack_from('>H',ram,0x431748)[0]),
    'all_code_page_pointers_valid':True,'guest_fault_context':0,'graphics_task_entry_intact':True,
    'limitations':'Reserved64-entry tables are not64 live participants. Helper marker proves execution at boot; it does not prove all computed table accesses.'}
if name.startswith(('raptor16-floats64-','raptor16-candidates64-','raptor16-relations64-','raptor16-ranking64-','raptor16-vectors64-')) or name in ('raptor16-tables64-v2','raptor16-tables64-v3','raptor16-raycast77-v1','raptor16-status64-v1','raptor16-pages510-v1','raptor16-contact77-v1','raptor16-contact77-v2','raptor16-render77-v1'):
    low,high=struct.unpack_from('>II',ram,0x431800)
    assert low==struct.unpack_from('>H',ram,0x431748)[0] and high==0,'16-person activation mask changed unexpectedly'
    report['expanded_mask_words']=[hex(low),hex(high)]
    page=0x17300//4096;ptr=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
    from rom_tool import unpack
    code=b''.join(unpack((ROOT/(name+'.z64')).read_bytes(),page_entries)[0])
    expected=code[0x17300:0x17304].hex()
    report['mask_initializer_page']=hex(ptr)
    report['resident_mask_initializer_matches_rom']=bool(ptr and ram[ptr+0x300:ptr+0x304].hex()==expected)
if name.startswith(('raptor16-floats64-','raptor16-candidates64-','raptor16-relations64-','raptor16-ranking64-','raptor16-vectors64-')) or name in ('raptor16-tables64-v3','raptor16-raycast77-v1','raptor16-status64-v1','raptor16-pages510-v1','raptor16-contact77-v1','raptor16-contact77-v2','raptor16-render77-v1'):
    cache=ram[0x432000:0x432600]
    report['cache_base']='0x80432000'
    report['cache_active_rows_with_data']=sum(any(cache[i*24:(i+1)*24]) for i in range(count))
    report['cache_unused_rows_zero']=not any(cache[count*24:])
if name.startswith(('raptor16-floats64-','raptor16-candidates64-','raptor16-relations64-','raptor16-ranking64-','raptor16-vectors64-')) or name in ('raptor16-status64-v1','raptor16-pages510-v1','raptor16-contact77-v1','raptor16-contact77-v2','raptor16-render77-v1'):
    status={}
    for bank,base in rom_manifest['banks'].items():
        low,high=struct.unpack_from('>II',ram,int(base,16)&0x1fffffff)
        old=struct.unpack_from('>H',ram,int(rom_manifest['legacy'][bank],16)&0x1fffffff)[0]
        assert low&65535==old and high==0 and low>>16==0,(bank,hex(low),hex(high),hex(old))
        status[bank]={'words':[hex(low),hex(high)],'low16_mirror':hex(old),'mirror_matches':True}
    report['expanded_status_masks']=status
if name.startswith(('raptor16-floats64-','raptor16-candidates64-','raptor16-relations64-','raptor16-ranking64-','raptor16-vectors64-')) or name in ('raptor16-pages510-v1','raptor16-contact77-v1','raptor16-contact77-v2','raptor16-render77-v1'):
    marker=struct.unpack_from('>I',ram,0x433018)[0]
    assert marker==0x50414733,hex(marker)
    report['new_page_probe_marker']=hex(marker)
    report['page_table_entries']=page_entries
    resident=[]
    for probe in rom_manifest['probes']:
        pc=int(probe['pc'],16);page=(pc-0x15000000)//4096
        ptr=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
        expected=bytes.fromhex(probe['new'])
        match=bool(ptr and ram[ptr:ptr+len(expected)]==expected)
        # Contact helpers intentionally reuse free bytes in page507;
        # the original probe at page start remains unchanged.
        assert ptr==0 or match,(page,hex(ptr))
        resident.append({'page':page,'physical':hex(ptr),'resident_matches':match})
    report['new_code_pages']=resident
    # ALHeap base/length layout is checked separately; keep a raw sample here.
    audio=struct.unpack_from('>IIII',ram,0x3e370)
    assert audio[0]==0x80044b40 and audio[2]==0x3dfe0,audio
    assert audio[0]<=audio[1]<=audio[0]+audio[2],audio
    report['audio_heap_header_words']=[hex(v) for v in audio]
if 'interaction_bank' in rom_manifest:
    contact=struct.unpack_from('>III',ram,int(rom_manifest['interaction_bank'],16)&0x1fffffff)
    mirror=struct.unpack_from('>I',ram,0xcc268)[0]
    assert contact[0]==mirror and contact[2]>>13==0,(contact,hex(mirror))
    report['contact_mask_words']=[hex(v) for v in contact]
    report['contact_mask_low32_mirror']=hex(mirror)
if 'render_dependency_bank' in rom_manifest:
    render=struct.unpack_from('>III',ram,int(rom_manifest['render_dependency_bank'],16)&0x1fffffff)
    mirror=struct.unpack_from('>I',ram,0xc3e74)[0]
    assert render[0]==mirror and render[2]>>13==0,(render,hex(mirror))
    report['render_dependency_mask_words']=[hex(v) for v in render]
    report['render_dependency_low32_mirror']=hex(mirror)
(ROOT/(label+'-ram.bin')).write_bytes(ram)
(ROOT/(label+'-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))


