"""Grow only the short final code page inside the existing paging allocation.

Retail has507 code pages and508 table entries. The final304-byte block may be
extended to4096 bytes without changing either count. Initialized data remains
separate. Runtime paging must be verified on each experimental ROM.
"""
import struct,zlib
from rom_tool import START,END,KEY,unpack,compress,crc6105

def repack_final_page(rom,code,data):
    parts,packed,original_data,packed_data,_,data_start=unpack(rom)
    assert len(parts)==507 and all(len(p)==4096 for p in parts[:-1])
    assert len(parts[-1]) in (304,4096)
    assert len(code)==507*4096 and len(data)==len(original_data)
    c=bytearray(0x800);offsets=[];changed=[]
    for n,original in enumerate(parts):
        updated=code[n*4096:(n+1)*4096]
        offsets.append(len(c))
        block=packed[n] if original==updated else compress(updated)
        # Pager DMA rounds to16 and uses a4096-byte staging buffer.
        assert (len(block)+15)&~15<=4096, ('Compressed page exceeds staging buffer',n,len(block))
        c.extend(block)
        if original!=updated:changed.append(n)
    offsets.append(len(c));new_data_start=len(c)
    if len(c)<=data_start:
        c.extend(rom[START+len(c):START+data_start]);new_data_start=data_start
    c.extend(packed_data if data==original_data else compress(data))
    if len(c)>END-START:
        d=zlib.decompressobj(-15);d.decompress(c[new_data_start+4:])
        assert len(c)-len(d.unused_data)<=END-START,'Live compressed payload exceeds reserved region'
        del c[END-START:]
    c.extend(b'\0'*(END-START-len(c)))
    struct.pack_into('>I',c,0,new_data_start)
    for n,offset in enumerate(offsets,1):struct.pack_into('>I',c,n*4,offset^KEY)
    out=bytearray(rom);out[START:END]=c
    struct.pack_into('>II',out,0x10,*crc6105(out))
    actual,_,actual_data,_,actual_offsets,_=unpack(out)
    assert b''.join(actual)==code and actual_data==data and len(actual_offsets)==508
    assert out[:0x10]==rom[:0x10] and out[0x18:START]==rom[0x18:START] and out[END:]==rom[END:]
    return bytes(out),changed
