"""Verify decoded ROM guard values, retaining its corruption-detection path."""
from pathlib import Path
import struct,json
from rom_tool import unpack,crc6105
ROOT=Path(__file__).resolve().parent
results=[]
for name,expected_match in [('raptor16-relocated-v2.z64',False),('raptor16-relocated-v3.z64',True)]:
    rom=(ROOT/name).read_bytes()
    parts,*_=unpack(rom)
    code=b''.join(parts)
    span=code[0x1ddc20:0x1de7d4]
    checksum=sum(struct.unpack('>'+str(len(span)//4)+'I',span))&0xffffffff
    high,low=struct.unpack_from('>II',code,0x1e7f38)
    assert high&0xffff0000==0x3c010000 and low&0xffff0000==0x34210000
    expected=((high&65535)<<16)|(low&65535)
    assert (checksum==expected)==expected_match
    assert code[0x1e7f40:0x1e7f50].hex()=='106100033c0f100025ef3330ade00000'
    assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
    damaged=bytearray(span); damaged[0]^=1
    altered_sum=sum(struct.unpack('>'+str(len(span)//4)+'I',damaged))&0xffffffff
    if expected_match: assert altered_sum!=expected
    results.append({'rom':name,'code_checksum':hex(checksum),'expected_checksum':hex(expected),
        'matches':checksum==expected,'failure_path_unchanged':True,'crc_verified':True})
(ROOT/'relocation-integrity-offline-check.json').write_text(json.dumps({'cases':results,
    'modified_code_passes_guard':True,'synthetic_corruption_still_fails_guard':True,
    'scope':'Decoded-ROM comparison and retained guard instructions, not runtime gameplay'},indent=2)+'\n')
print(json.dumps({'v2_guard_failed':True,'v3_guard_passes':True,'corruption_guard_retained':True}))
