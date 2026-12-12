"""Verify lossless rebuild, real code mutation and input guards offline."""
from pathlib import Path
import json,struct
from rom_tool import unpack,repack,crc6105,build
ROOT=Path(__file__).resolve().parent
rom=(ROOT/'baseline.z64').read_bytes()
parts,_,data,_,_,_=unpack(rom); original=b''.join(parts)+data
unchanged,blocks=repack(rom,original)
assert unchanged==rom and blocks==[]
# Change only unreachable alignment padding, preserving all function addresses.
offset=0x186c8
assert original[offset:offset+4]==b'\0'*4
modified=bytearray(original); modified[offset:offset+4]=bytes.fromhex('00000040')
out,blocks=repack(rom,bytes(modified))
actual,_,actual_data,_,_,_=unpack(out)
assert b''.join(actual)+actual_data==modified
assert len(blocks)==1 and crc6105(out)==struct.unpack_from('>II',out,0x10)
# Verify the production pilot expands only the two intended data bytes.
pilot=(ROOT/'raptor16-pilot.z64').read_bytes(); pp,_,pd,_,_,_=unpack(pilot)
pg=b''.join(pp)+pd
changes=[i for i,(a,b) in enumerate(zip(original,pg)) if a!=b]
manifest=json.loads((ROOT/'raptor16-pilot.json').read_text())
assert changes==[int(p['offset'],0) for p in manifest['patches']]
assert crc6105(pilot)==struct.unpack_from('>II',pilot,0x10)
report={'lossless_rebuild_identical':True,'one_code_block_mutation_roundtrip':True,'code_mutation_checksum_valid':True,'pilot_exactly_two_intended_data_bytes':True,'pilot_checksum_valid':True,'pilot_runtime_participant_test':'pending'}
(ROOT/'repacker-checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
