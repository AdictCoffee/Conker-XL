"""Verified US retail ROM patch/repack tool. Standard library only.

Only explicit old/new byte replacements are accepted. This tool alone does
not increase bot capacity. Sources: mkst/conker compression research and the
documented N64 CIC-6105 checksum algorithm (n64dev.org/n64crc.html).
"""
from pathlib import Path
import argparse, hashlib, json, struct, zlib

SHA1='4cbadd3c4e0729dec46af64ad018050eada4f47a'
START, END, KEY=0x42450,0x19EA88,0x8039CCCA
def canonical(raw):
    magic=raw[:4]
    if magic==bytes.fromhex('80371240'): return raw
    out=bytearray(raw)
    if magic==bytes.fromhex('37804012'):
        out[0::2],out[1::2]=raw[1::2],raw[0::2]
    elif magic==bytes.fromhex('40123780'):
        for i in range(4): out[i::4]=raw[3-i::4]
    else: raise ValueError('Unknown byte order')
    return bytes(out)
def unpack(rom,expected_offsets=508):
    c=rom[START:END]; offsets=[]
    for pos in range(4,0x800,4):
        val=struct.unpack_from('>I',c,pos)[0]
        if not val: break
        offsets.append(val^KEY)
    if expected_offsets not in (508,511) or len(offsets)!=expected_offsets or offsets[0]!=0x800:
        raise ValueError('Unexpected code offset table')
    parts=[]; packed=[]
    for lo,hi in zip(offsets,offsets[1:]):
        d=zlib.decompressobj(-15); b=d.decompress(c[lo+4:hi])
        if not d.eof or len(b)!=struct.unpack_from('>I',c,lo)[0]: raise ValueError('Invalid code block')
        parts.append(b); packed.append(c[lo:hi])
    data_start=struct.unpack_from('>I',c)[0]
    d=zlib.decompressobj(-15); data=d.decompress(c[data_start+4:])
    if not d.eof or len(data)!=struct.unpack_from('>I',c,data_start)[0]: raise ValueError('Invalid data block')
    return parts,packed,data,c[data_start:],offsets,data_start
def compress(b):
    z=zlib.compressobj(9,zlib.DEFLATED,-15)
    out=struct.pack('>I',len(b))+z.compress(b)+z.flush()
    return out+b'\0'*(len(out)%2)
def crc6105(rom):
    # Implemented from the checksum definition; arithmetic wraps at 32 bits.
    if zlib.crc32(rom[0x40:0x1000])!=0x98BC2C86: raise ValueError('Unexpected CIC bootcode')
    mask=0xffffffff; a=b=c=d=e=f=0xdf26f436
    for pos in range(0x1000,0x101000,4):
        word=struct.unpack_from('>I',rom,pos)[0]
        if f+word>mask: d=(d+1)&mask
        f=(f+word)&mask; c^=word
        n=word&31; rot=((word<<n)|(word>>(32-n)))&mask
        e=(e+rot)&mask
        b^=rot if b>word else f^word
        boot=struct.unpack_from('>I',rom,0x750+(pos&255))[0]
        a=(a+(boot^word))&mask
    return f^d^c,e^b^a
def repack(rom,modified):
    parts,packed,data,packed_data,old_offsets,data_start=unpack(rom)
    if len(modified)!=sum(map(len,parts))+len(data): raise ValueError('Code resizing needs a separate loader change')
    c=bytearray(0x800); offsets=[]; at=0; changed=[]
    for i,(original,compressed) in enumerate(zip(parts,packed)):
        updated=modified[at:at+len(original)]; at+=len(original)
        offsets.append(len(c))
        if updated!=original:
            compressed=compress(updated); changed.append(i)
        c.extend(compressed)
    offsets.append(len(c)); new_data_start=len(c)
    # The loader expects data at table[0], independently of the code end.
    # Preserve the gap before initialized data even when only data changes.
    if len(c)<=data_start:
        c.extend(rom[START+len(c):START+data_start]); new_data_start=data_start
    if modified[at:]==data:
        c.extend(packed_data)
    else: c.extend(compress(modified[at:]))
    if len(c)>END-START:
        # Original tail padding may be discarded, but never truncate payloads.
        d=zlib.decompressobj(-15)
        d.decompress(c[new_data_start+4:])
        live_end=len(c)-len(d.unused_data)
        if live_end>END-START: raise ValueError('Compressed patch exceeds reserved ROM space')
        del c[END-START:]
    c.extend(b'\0'*(END-START-len(c)))
    struct.pack_into('>I',c,0,new_data_start)
    for i,offset in enumerate(offsets,1): struct.pack_into('>I',c,i*4,offset^KEY)
    out=bytearray(rom); out[START:END]=c
    struct.pack_into('>II',out,0x10,*crc6105(out))
    actual,_,actual_data,_,_,_=unpack(out)
    if b''.join(actual)+actual_data!=modified: raise ValueError('Repack verification failed')
    return bytes(out),changed
def build(source,manifest,output):
    rom=canonical(source.read_bytes())
    if hashlib.sha1(rom).hexdigest()!=SHA1: raise ValueError('Source is not the expected unmodified US retail ROM')
    if crc6105(rom)!=struct.unpack_from('>II',rom,0x10): raise ValueError('Original checksum verification failed')
    parts,_,data,_,_,_=unpack(rom); game=bytearray(b''.join(parts)+data)
    patches=json.loads(manifest.read_text(encoding='utf-8'))
    used=set(); kernel=bytearray(rom); kernel_patch_count=0
    for p in patches['patches']:
        offset=int(p['offset'],0); new=bytes.fromhex(p['new'])
        target=p.get('target','game')
        if target not in ('game','rom'): raise ValueError('Unknown patch target')
        buf=game if target=='game' else kernel
        end=offset+len(new)
        if target=='rom' and not (0x1000<=offset and end<=START):
            raise ValueError('Raw ROM patches are restricted to the uncompressed kernel')
        if offset<0 or end>len(buf): raise ValueError('Invalid patch range')
        region={(target,i) for i in range(offset,end)}
        if region&used: raise ValueError('Overlapping patches')
        original=buf[offset:end]
        if 'old_sha256' in p:
            matches=hashlib.sha256(original).hexdigest()==p['old_sha256']
        else:
            matches=original==bytes.fromhex(p['old'])
        if not matches: raise ValueError(f'Unexpected bytes at {target}:{offset:#x}')
        used|=region; buf[offset:end]=new
        if target=='rom': kernel_patch_count+=1
    out,changed=repack(bytes(kernel),bytes(game))
    if output.resolve()==source.resolve(): raise ValueError('Refusing to overwrite source ROM')
    output.write_bytes(out)
    report={'manifest':str(manifest),'changed_code_blocks':changed,'source_canonical_sha1':SHA1,'output_sha256':hashlib.sha256(out).hexdigest(),'crc1_crc2':out[0x10:0x18].hex(),'verified_decompression':True,'patch_count':len(patches['patches']),'kernel_patch_count':kernel_patch_count}
    output.with_name(output.name+'.build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path); ap.add_argument('manifest',type=Path); ap.add_argument('output',type=Path)
    ns=ap.parse_args(); build(ns.source,ns.manifest,ns.output)
