"""Read-only comparison of a stopped guest's code and actor memory."""
from pathlib import Path
import json, struct
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
ram=(ROOT/'relocated-v3-invalid-opcode-ram.bin').read_bytes()
parts,_,data,*_=unpack((ROOT/'raptor16-relocated-v3.z64').read_bytes())
code=b''.join(parts)
pc=0x1507c3e0; off=pc-0x15000000
matches=[]
for skip in (4,8,16,32):
    signature=code[off+skip:off+skip+32]
    at=0
    while (at:=ram.find(signature,at))>=0:
        start=at-skip
        matches.append({'skip':skip,'physical':hex(start),'actual_first':ram[start:start+4].hex(),
            'expected_first':code[off:off+4].hex(),'ram_span':ram[start:start+128].hex(),
            'expected_span':code[off:off+128].hex()})
        at+=1
report={'pc':hex(pc),'matches':matches,'osSpTaskLoad':ram[0x3330:0x3334].hex(),
    'fault_pointer':hex(struct.unpack_from('>I',ram,0x2be04)[0]),'participants':ram[0x8fd8c]}
tables=[]
for name in ('stable8-raptor-ram.bin','relocated-v3-ram-a.bin','relocated-v3-ram-b.bin','relocated-v3-invalid-opcode-ram.bin'):
    sample=(ROOT/name).read_bytes()
    entries=[]
    for idx in range(508):
        address,age=struct.unpack_from('>II',sample,0x43b40+idx*8)
        if address and (address%4096 or not 0x100000<=address<0x400000):
            entries.append({'index':idx,'pointer':hex(address),'age':hex(age)})
    tables.append({'sample':name,'nonstandard_entries':entries,
        'page_7c':sample[0x43f20:0x43f28].hex(),'mapped_page_span':sample[0x3e0000:0x3e0040].hex()})
report['guest_page_tables']=tables
(ROOT/'relocated-v3-opcode-diagnosis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
