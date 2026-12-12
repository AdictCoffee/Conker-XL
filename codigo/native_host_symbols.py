"""Map retail guest functions to native PE function pointers, without a PDB."""
from pathlib import Path
import struct,tomllib,json
ROOT=Path(__file__).resolve().parent
def native_symbols():
    raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
    pe=struct.unpack_from('<I',raw,0x3c)[0]
    assert raw[pe:pe+4]==b'PE\0\0'
    count=struct.unpack_from('<H',raw,pe+6)[0]
    opt_size=struct.unpack_from('<H',raw,pe+20)[0]
    opt=pe+24
    assert struct.unpack_from('<H',raw,opt)[0]==0x20b
    base=struct.unpack_from('<Q',raw,opt+24)[0]
    sections=[]
    for i in range(count):
        at=opt+opt_size+i*40
        name=raw[at:at+8].split(b'\0')[0].decode()
        virtual_size,rva,size,start=struct.unpack_from('<4I',raw,at+8)
        flags=struct.unpack_from('<I',raw,at+36)[0]
        sections.append((name,rva,virtual_size,size,start,flags))
    syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
    guest={f['vram']:f for s in syms['section'] for f in s.get('functions',[]) if 0x15000000<=f['vram']<0x15200000}
    code=[(base+rva,base+rva+length) for _,rva,length,_,_,flags in sections if flags&0x20000000]
    found={}
    for name,rva,_,size,start,flags in sections:
        if flags&0x20000000:continue
        for at in range(start,start+size-15,8):
            ptr,offset,rom_size=struct.unpack_from('<QII',raw,at)
            pc=0x15000000+offset
            if pc in guest and rom_size==guest[pc]['size'] and any(lo<=ptr<hi for lo,hi in code):
                found[ptr-base]={'guest_pc':hex(pc),'name':guest[pc]['name'],'guest_size':rom_size}
    assert len(found)>1000, 'Native FuncEntry layout did not match enough original functions'
    # MSVC incremental linking stores ILT jump thunks in FuncEntry. Resolve
    # those before comparing an executing RIP against actual function ranges.
    resolved={}
    for thunk,item in found.items():
        address=thunk
        for _ in range(8):
            file_at=next(start+address-rva for _,rva,_,size,start,_ in sections if rva<=address<rva+size)
            if raw[file_at]!=0xE9:break
            address+=5+struct.unpack_from('<i',raw,file_at+1)[0]
        resolved[address]={**item,'entry_thunk_rva':thunk}
    found=resolved
    exception_rva,exception_size=struct.unpack_from('<II',raw,opt+112+3*8)
    exception_start=next(start+exception_rva-rva for _,rva,_,size,start,_ in sections if rva<=exception_rva<rva+size)
    for at in range(exception_start,exception_start+exception_size,12):
        begin,end,_=struct.unpack_from('<III',raw,at)
        if begin in found:found[begin]['native_end_rva']=end
    return base,found
if __name__=='__main__':
    base,symbols=native_symbols()
    (ROOT/'native-host-function-map.json').write_text(json.dumps({'image_base':hex(base),'functions':{hex(k):v for k,v in symbols.items()}},indent=2)+'\n')
    print(json.dumps({'image_base':hex(base),'mapped_functions':len(symbols)},indent=2))
