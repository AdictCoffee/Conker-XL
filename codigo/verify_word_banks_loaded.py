"""Check immutable wrapper prefixes and the expanded-bank guards in a snapshot."""
from pathlib import Path
import json,re,sys
import native_word_banks_support as support
R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_roster64/build'
compiled=(B/'mod_binary.bin').read_bytes()
S={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
p=Path(sys.argv[1]);d=json.loads(p.read_text(encoding='utf-8-sig'));s=d['found'][0]
w=s['native_word_banks'];assert w['capacity']==64 and w['version']==3
assert w['offsets']==[hex(o) for o in support.OFFSETS]
assert w['canaries']==['57424131','57424132']
loaded=Path(s['mod_output']).read_bytes();bias=int(w['address'],16)-S['conker_native_word_banks']
count=0
for pc in support.sites:
    suffixes=('_taken',) if pc in support.delays and support.a.word(pc-4)>>26>=20 else ('_fall','_taken') if pc in support.delays else ('',)
    for suffix in suffixes:
        name=f'conker_word_site_{pc:08X}{suffix}';address=S[name]
        off=address+bias-0x81000000
        assert loaded[off:off+16]==compiled[address-0x81000000:address-0x81000000+16],name
        count+=1
import native_input_banks_support as inputs
ib=s['native_input_banks'];assert ib['capacity']==64 and ib['version']==1
assert ib['canaries']==['494e4131','494e4132']
assert int(ib['address'],16)-S['conker_native_input_banks']==bias
for pc in inputs.sites:
    name=f'conker_input_site_{pc:08X}';address=S[name];off=address+bias-0x81000000
    assert loaded[off:off+16]==compiled[address-0x81000000:address-0x81000000+16],name
mx=s['native_matrix_pool'];assert mx['version']==2 and mx['capacity']==4096
assert int(mx['address'],16)-S['conker_native_matrix_pool']==bias
assert mx['canaries'][0]=='4d584831' and mx['failures']==0
for name in ('reserve_native_matrix_buffers','redirect_native_matrix_pool','compare_native_matrix_pool'):
    address=S[name];off=address+bias-0x81000000
    assert loaded[off:off+16]==compiled[address-0x81000000:address-0x81000000+16],name
if mx['reserved0']:
    assert mx['canaries']==['4d584831','4d584131','4d584132','4d584231','4d584232']
assert mx['buffers']==['0x80e00040','0x80e400c0']
report=dict(pid=d['pid'],snapshot=str(p),banks=len(w['offsets']),wrapper_prefixes_loaded=count,input_wrapper_prefixes_loaded=len(inputs.sites),matrix_helpers_loaded=3,matrix_version=mx['version'],matrix_failures=mx['failures'],input_frames=ib['frames'],input_mismatches=ib['mismatches'],guards_intact=True,frames=w['frames'],mismatches=w['mismatches'],gameplay_verified=False)
(R/(p.stem.replace('-read','')+'-word-code.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
