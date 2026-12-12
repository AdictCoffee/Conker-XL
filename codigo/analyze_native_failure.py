"""Resolve captured RIP/stack through exact PE unwind ranges and FuncEntry data."""
import struct,tomllib,json,bisect,sys
from pathlib import Path
R=Path(__file__).resolve().parent
p=R/sys.argv[1];d=json.loads(p.read_text());raw=(R/'native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24
base=struct.unpack_from('<Q',raw,opt+24)[0]
sec=opt+struct.unpack_from('<H',raw,pe+20)[0]
sections=[struct.unpack_from('<8s6I',raw,sec+i*40) for i in range(struct.unpack_from('<H',raw,pe+6)[0])]
def off(rv):return next((s[4]+rv-s[2] for s in sections if s[2]<=rv<s[2]+s[3]),None)
index={}
for s in tomllib.loads((R/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())['section']:
    for f in s.get('functions',[]):index.setdefault((f['vram']-s['vram'],f['size']),[]).append(dict(section=s['name'],**f))
entries={}
for s in sections:
    if s[0].startswith(b'.text'):continue
    for at in range(s[4],s[4]+s[3]-15,8):
        ptr,delta,size=struct.unpack_from('<QII',raw,at);rv=ptr-base
        if not 0<=rv<0x1000000 or (delta,size) not in index:continue
        for _ in range(8):
            loc=off(rv)
            if loc is None or raw[loc]!=0xE9:break
            rv+=5+struct.unpack_from('<i',raw,loc+1)[0]
        entries[rv]=index[(delta,size)]
unwind_rva,unwind_size=struct.unpack_from('<II',raw,opt+112+24)
unwind=[struct.unpack_from('<III',raw,off(unwind_rva)+at)[:2] for at in range(0,unwind_size,12)]
unwind.sort();starts=[a for a,b in unwind]
main=int(next(m['base'] for m in d['modules'] if m['main']),16)
def resolve(address):
    rv=address-main;i=bisect.bisect_right(starts,rv)-1
    if i<0 or not unwind[i][0]<=rv<unwind[i][1]:return None
    a,b=unwind[i]
    return dict(rva=hex(rv),entry_rva=hex(a),end_rva=hex(b),offset=rv-a,possible_guest_functions=entries.get(a,[]))
sys.path.insert(0,str(R/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
md=Cs(CS_ARCH_X86,CS_MODE_64)
out=[]
for e in d['exceptions']:
    r=e.get('registers',{});rip=int(r.get('rip',e['address']),16)
    item=dict(code=e['code'],first_chance=e['first_chance'],rip=hex(rip),mapping=resolve(rip),parameters=[hex(x) for x in e['parameters']],registers=r)
    loc=off(rip-main)
    if loc is not None:
        item['disassembly_from_fault']=[dict(address=hex(x.address),mnemonic=x.mnemonic,operands=x.op_str) for x in md.disasm(raw[loc:loc+128],rip)]
    stack=bytes.fromhex(e.get('stack',''));frames=[]
    for at in range(0,len(stack)-7,8):
        address=struct.unpack_from('<Q',stack,at)[0];mapping=resolve(address)
        if mapping:frames.append(dict(stack_offset=at,address=hex(address),**mapping))
    item['stack_code_candidates']=frames # Candidates, not a reconstructed call stack.
    for name,encoded in e.get('contexts',{}).items():
        data=bytes.fromhex(encoded)
        if len(data)>=256:item.setdefault('context_candidate_u64',{})[name]=[hex(x) for x in struct.unpack_from('<32Q',data)]
    files=e.get('snapshot',{})
    if 'ram' in files:
        ram=Path(files['ram']).read_bytes();mod=Path(files['mod']).read_bytes();gap=Path(files['matrix-gap']).read_bytes()
        at=mod.find(b'MX64\0\0\0\2\0\0\x10\0')
        if at>=0:item['matrices']=dict(zip(('magic','version','capacity','frames','active','legacy_capacity','original0','original1','selection','redirects','failures','before','used','peak','reserved0','reserved1'),struct.unpack_from('>16I',mod,at)))
        item['participants']=ram[0x8fd8c];item['resource']=hex(struct.unpack_from('>I',ram,0xd23b0)[0])
        item['matrix_globals']=dict(capacity=struct.unpack_from('>H',ram,0xc3e7c)[0],buffers=[hex(x) for x in struct.unpack_from('>2I',ram,0xc3e80)],cursor=hex(struct.unpack_from('>I',ram,0xc3e88)[0]),base=hex(struct.unpack_from('>I',ram,0xc3e8c)[0]))
        item['matrix_gap_guards']=[gap[x:x+4].hex() for x in (0,0x40040,0x40080,0x800c0)]
    out.append(item)
dest=p.with_name(p.stem+'-analysis.json');dest.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
