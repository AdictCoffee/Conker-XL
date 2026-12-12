"""Reviewed reserve-only layout and wide-mask producer/storage plan."""
from pathlib import Path
import json,struct
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
patches=json.loads((ROOT/'capacity-scratch-draft.json').read_text())['patches']
layout=[];limits=[]
for p in patches:
    pc=0x15000000+int(p['offset'],16)
    if not 0x15081690<=pc<0x15081C20:continue
    old,new=int(p['old'],16),int(p['new'],16)
    assert a.word(pc)==old
    row=dict(pc=hex(pc),old=p['old'],new=p['new'],reason=p['reason'])
    (limits if old&65535==25 and new&65535==77 else layout).append(row)
assert len(layout)==55 and len(limits)==6
known={int(p['pc'],16) for p in layout}
unshifted=[]
for pc in range(0x15081690,0x15081C20,4):
    w=a.word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;imm=w&65535
    if rs==29 and op in (9,32,33,35,36,37,40,41,43,49,53,57,61) and 0xF0<=imm<0x200:
        assert pc in known,(hex(pc),hex(w))
    if rs==29 and op in (32,33,35,36,37,40,41,43,49,53,57,61) and 0xD0<=imm<0xF0:unshifted.append(dict(pc=hex(pc),word=hex(w)))
assert not unshifted # parent writes use computed pointers, not immediate slots
checks={0x151C0A14:0xAFA30238,0x151C0A28:0x8FA30238,0x151C0A44:0xAFA30214,
    0x151C0CB0:0x24440170,0x151C0CB8:0x27A50148,0x151C0CBC:0x240600D0,
    0x151C24DC:0xAFA80140,0x151C2688:0x24440110,0x151C2694:0x27A50094,
    0x151C269C:0x240600B0}
for pc,w in checks.items():assert a.word(pc)==w,(hex(pc),hex(a.word(pc)),hex(w))
assert 0x214-0x148==0xCC and 0x140-0x94==0xAC
report=dict(status='Reviewed draft only; not compiled or installed',participants=16,actor_capacity=25,
    raycast_frame_bytes=360,parent_map_offset=208,parent_records_reserved=77,
    first_shifted_local=304,guard_gap_bytes=19,reserve_only_changes=layout,
    six_scan_and_clear_limits_retained25=limits,all_direct_high_stack_accesses_accounted_for=True,
    mask_producer=dict(function='0x151d5b6c',init='0x151d5bb8',clear='0x151d5d0c..0x151d5d14',
        limit='0x151d5d20',representation='Three u32 words,77 valid bits',
        initial_words=['0xffffffff','0xffffffff','0x00001fff'],
        semantics='One means excluded; clear only the eligible intersecting actor bit'),
    copied_mask_paths=[dict(constructor='0x151c0698',producer_call='0x151c0998',
        intermediate_stack_store='0x151c0a14',intermediate_stack_offset=568,
        template_mask_store='0x151c0a44',template_start=328,template_mask_offset=532,
        object_field=204,allocation_extra_bytes=208,object_data_offset=368,
        copy_call='0x151c0cc0',copy_source=328,copy_bytes=208,
        raycast_consumer='0x151c1304',consumer_field=204),
        dict(constructor='0x151c229c',producer_call='0x151c2454',
        template_mask_store='0x151c24dc',template_start=148,template_mask_offset=320,
        object_field=172,allocation_extra_bytes=176,object_data_offset=272,
        copy_call='0x151c2698',copy_source=148,copy_bytes=176,
        raycast_consumer='0x151c44b8',consumer_field=172)],
    proposal=['Keep the existing low32 fields intact and extend both allocated payloads by8 for upper words',
        'Capture producer upper words before further geometry calls and copy them with their projectile payload',
        'Widen mask forwarding through151C196C/151C1D5C and151C4B0C without treating a mask value as an unverified pointer',
        'Handle constant zero and all-excluded masks explicitly across all77 actors',
        'Audit payload allocation, copies and teardown before changing sizes; the copy chain alone is not allocation proof'],
    next='Compile reserve-only55 layout changes with six loops still25, or integrate full mask producer and payload ownership first',
    limitations=['No raycast capacity or masks changed in the installed event pilot','Allocation and payload lifecycle still require audit',
        'Indirect callbacks and packed script aggregates remain outside this draft'])
(ROOT/'native-raycast77-draft.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(status=report['status'],layout_changes=len(layout),retained_limits=len(limits),copied_mask_paths=len(report['copied_mask_paths'])),indent=2))
