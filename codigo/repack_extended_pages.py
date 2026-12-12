"""Explicit three-page loader extension; retail repacking remains strict."""
import struct, zlib
from rom_tool import START,END,KEY,unpack,compress,crc6105

def repack_extended_pages(rom,code,data,source_offsets=508):
    parts,packed,old_data,packed_data,_,data_start=unpack(rom,source_offsets)
    assert len(parts)==source_offsets-1 and all(len(p)==4096 for p in parts)
    assert len(code)==510*4096 and len(data)==len(old_data)
    c=bytearray(0x800);offsets=[];changed=[]
    for n in range(510):
        updated=code[n*4096:(n+1)*4096]
        original=parts[n] if n<len(parts) else None
        block=packed[n] if updated==original else compress(updated)
        assert (len(block)+15)&~15<=4096,(n,len(block))
        offsets.append(len(c));c.extend(block)
        if original!=updated:changed.append(n)
    offsets.append(len(c));assert len(offsets)==511
    new_data_start=len(c)
    if len(c)<=data_start:
        c.extend(rom[START+len(c):START+data_start]);new_data_start=data_start
    c.extend(packed_data if data==old_data else compress(data))
    if len(c)>END-START:
        d=zlib.decompressobj(-15);d.decompress(c[new_data_start+4:])
        assert len(c)-len(d.unused_data)<=END-START,'Live compressed payload too large'
        del c[END-START:]
    c.extend(b'\0'*(END-START-len(c)))
    struct.pack_into('>I',c,0,new_data_start)
    for n,offset in enumerate(offsets,1):struct.pack_into('>I',c,n*4,offset^KEY)
    out=bytearray(rom);out[START:END]=c
    struct.pack_into('>II',out,0x10,*crc6105(out))
    actual,_,actual_data,_,actual_offsets,_=unpack(out,511)
    assert b''.join(actual)==code and actual_data==data and len(actual_offsets)==511
    assert out[:0x10]==rom[:0x10] and out[0x18:START]==rom[0x18:START] and out[END:]==rom[END:]
    return bytes(out),changed
