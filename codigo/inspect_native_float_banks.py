"""Inspect a consistent float-bank snapshot for missing legacy writers."""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
meta=json.loads((ROOT/'native-float-banks-match-a-read.json').read_text())['found'][0]
ram=(ROOT/'native-float-banks-match-a-ram.bin').read_bytes()
mod=(ROOT/'native-float-banks-match-a-mod.bin').read_bytes()
state=meta['native_float_banks'];base=int(state['address'],16)-0x81000000
resource=state['resource']-0x80000000
report=[]
for bank,offset in enumerate((0x17A8,0x17E8,0x1828,0x1868)):
    for index in range(16):
        old=ram[resource+offset+index*4:resource+offset+index*4+4]
        new=mod[base+40+(bank*64+index)*4:base+44+(bank*64+index)*4]
        if old!=new:report.append({'bank':hex(offset),'index':index,'legacy_word':old.hex(),
            'expanded_word':new.hex(),'legacy_float':struct.unpack('>f',old)[0],
            'expanded_float':struct.unpack('>f',new)[0]})
(ROOT/'native-float-banks-v2-mismatches.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
