"""Record the reviewed tail descriptor design without installing any patch."""
from pathlib import Path
import json,hashlib,tomllib
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
assert a.word(0x151C2614)==0x8FAD0200 # incoming arg24: entrySP+0x60
assert a.word(0x151C2624)==0x25AA00B0
assert a.word(0x151C264C)==0xAFAA0024
assert a.word(0x151C0C88)==0x240700D0
assert a.word(0x151C1300)==0x8E0C00CC and a.word(0x151C44B0)==0x8E0C00AC
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
owners=[]
for pc in (0x151C0698,0x151C229C):
    f=a.functions[pc];branches=[];indirect=[]
    assert not any(p.get('func')==f['name'] for kind in ('instruction','hook') for p in config['patches'].get(kind,[]))
    for at in range(pc,pc+f['size'],4):
        w=a.word(at);op=w>>26;rs=w>>21&31
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            assert pc<=at+4+imm*4<pc+f['size'];branches.append(hex(at))
        if op==0 and w&63 in (8,9) and rs!=31:indirect.append(hex(at))
    assert not indirect
    owners.append(dict(name=f['name'],size=f['size'],local_branches=len(branches),indirect_transfers=indirect,native_customizations=[]))
field_reads=[]
for owner,base,offset in ((0x151C1180,16,204),(0x151C43E0,16,172)):
    for pc in range(owner,owner+a.functions[owner]['size'],4):
        w=a.word(pc)
        if w>>26 in (32,33,35,36,37,49,53) and w>>21&31==base and w&65535==offset:
            field_reads.append(dict(owner=hex(owner),pc=hex(pc),word=hex(w)))
assert {r['pc'] for r in field_reads}=={'0x151c1300','0x151c44b0'}
report=dict(status='Reviewed plan and standalone helper codec only; no game integration or installation',
    new_constructor_owners=owners,known_object_field_reads=field_reads,
    descriptor=dict(magic='PP77',bytes=16,words=['magic','low32','upper32','last13bits']),
    allocation_paths=[dict(constructor='0x151c0698',allocation_pc='0x151c0c88',old_extra=208,new_extra=224,
                           original_copy=208,original_mask_field=204,descriptor_offset=208),
                      dict(constructor='0x151c229c',allocation_pc='0x151c2624',old_extra='176 + arg24',new_extra='192 + arg24',
                           original_copy=176,original_mask_field=172,descriptor_offset='176 + arg24',extra_argument_load='0x151c2614')],
    forwarding=['151C196C ->151C1D5C forwards a u32 unchanged','151C4B0C forwards a u32 unchanged; the other direct caller passes zero'],
    proposal=['Capture the full published producer mask immediately after its call, into caller-owned locals',
              'Retain original payload copies and all caller-provided extra bytes',
              'Append a16-byte descriptor after the complete original payload, including extras',
              'Store its pointer into the existing CC/AC mask field after checking the copied low word',
              'Pass a local descriptor to the first pre-allocation raycast; copied fields then own a tail descriptor',
              'Replace the actual81910 exclusion AND with a descriptor query, preserving the surrounding branch and registers',
              'Reject unrecognized descriptor pointers visibly; keep zero and all-excluded constants explicit',
              'Before77 scans, replace the independent retail producer AND so high indices cannot alias low32'],
    limitations=['All object-copy aliases and destructor callback paths still need a final integration review',
                 'Original-field type changes require converting every nonzero path together',
                 'Standalone helper proof is not a native package or gameplay proof',
                 'The currently installed producer pilot still returns scalar32; participants remain16'])
(ROOT/'native-ray-filter-pipeline-plan.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(status=report['status'],constructors=len(owners),known_field_reads=len(field_reads),descriptor_bytes=16),indent=2))
