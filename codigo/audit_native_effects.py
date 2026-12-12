"""Review effect-array relocation against prepared native code, without edits."""
from pathlib import Path
import json,struct,hashlib
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
inventory=json.loads((ROOT/'cfg-actor-effects-refs.json').read_text())
groups=[];owners=set();sites=set()
for group in inventory['actor_lui_groups']:
    assert not group['mixed_addresses'] and len(group['targets'])==1
    hi=int(group['lui_pc'],16);target=group['targets'][0];lo=int(target['pc'],16)
    address=int(target['address'],16);h=actors.word(hi);w=actors.word(lo)
    assert h>>26==15 and w>>26 in actors.low_opcodes
    immediate=w&65535;immediate-=65536 if immediate&32768 else 0
    assert ((h&65535)<<16)+immediate==address
    assert 0x800C6660<=address<0x800C67F0
    assert actors.owner(hi)==actors.owner(lo)
    assert hi not in sites and lo not in sites;sites.update((hi,lo));owners.add(actors.owner(hi))
    prior=actors.word(hi-4) if hi>actors.owner(hi) else 0
    groups.append(dict(lui_pc=hex(hi),low_pc=hex(lo),old_address=hex(address),
        byte_offset=address-0x800C6660,register=h>>16&31,
        delay_slot=prior>>26 in (1,2,3,4,5,6,7,20,21,22,23),indexed=target['indexed']))
functions=[]
for owner in sorted(owners):
    f=actors.functions[owner];indirect=[];external=[];calls=[]
    for pc in range(owner,owner+f['size'],4):
        w=actors.word(pc);op=w>>26;rs=w>>21&31;fn=w&63
        if op==0 and fn in (8,9) and rs!=31:indirect.append(hex(pc))
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            target=pc+4+imm*4
            if not owner<=target<owner+f['size']:external.append(dict(pc=hex(pc),target=hex(target)))
        if op in (2,3):
            target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
            if not owner<=target<owner+f['size']:calls.append(dict(pc=hex(pc),target=hex(target),tail=op==2))
    functions.append(dict(name=f['name'],vram=hex(owner),size=f['size'],already_replaced=owner in actors.affected,
        indirect=indirect,external_branches=external,external_calls=calls))
assert actors.word(0x15004E20)==0x3C02800C and actors.word(0x15004E24)==0x244267F0
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes();pe=struct.unpack_from('<I',raw,0x3C)[0]
imagebase=struct.unpack_from('<Q',raw,pe+24+24)[0];opt=pe+24;sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,max(vs,size),start))
def file_offset(rva):
    rva0,size,start=next(s for s in sections if s[0]<=rva<s[0]+s[1]);return start+rva-rva0
for f in functions:
    if f['already_replaced']:continue
    offset=int(f['vram'],16)-0x15000000
    matches=[]
    for at in range(0x1F373A0,0x1F4CD20,16):
        ptr,delta,size=struct.unpack_from('<QII',raw,at)
        if delta==offset and size==f['size']:matches.append((at,ptr-imagebase))
    assert len(matches)==1,(f['name'],matches)
    at,rva=matches[0];off=file_offset(rva);is_ilt=raw[off]==0xE9
    body=rva+5+struct.unpack_from('<i',raw,off+1)[0] if is_ilt else rva
    f['native_entry']=dict(table_file_offset=hex(at),entry_rva=hex(rva),body_rva=hex(body),short_ilt=is_ilt,
        body_prefix=raw[file_offset(body):file_offset(body)+32].hex())
report=dict(status='Reviewed literal pairs and control-flow inventory; not runtime-tested',
    executable_sha256=hashlib.sha256(raw).hexdigest(),groups=groups,functions=functions,
    literal_sites=len(sites),new_replacements=sum(not f['already_replaced'] for f in functions),
    effects_stride=16,original_effect_records=25,reserve_proposed_records=77,
    clearing_endpoint_pair=['0x15004e20','0x15004e24'],
    remaining=['Audit computed references and embedded data pointers',
        'Preserve native instruction hooks for new functions','Compile and test effect clear/access before installation'])
(ROOT/'native-effects-relocation-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('groups','functions')},indent=2))
print(json.dumps(functions,indent=2))
