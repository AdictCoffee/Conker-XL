"""Read-only inspection of Project64's emulated RDRAM; no process writes."""
import ctypes as C
from ctypes import wintypes as W
import sys, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
k=C.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; k.OpenProcess.restype=W.HANDLE
k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]; k.ReadProcessMemory.restype=W.BOOL
k.VirtualQueryEx.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t]; k.VirtualQueryEx.restype=C.c_size_t
k.CloseHandle.argtypes=[W.HANDLE]
class MBI(C.Structure):
    _fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('PartitionId',W.WORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
pid=int(sys.argv[1]); h=k.OpenProcess(0x410,False,pid)
if not h: raise OSError(C.get_last_error(),'OpenProcess')
def read(address,size):
    buf=C.create_string_buffer(size); got=C.c_size_t()
    if not k.ReadProcessMemory(h,address,buf,size,C.byref(got)): return b''
    return buf.raw[:got.value]
info=json.loads((ROOT/'rom_inventory.json').read_text())
game=(ROOT/'game.bin').read_bytes()
sig=game[info['code_size']+0x60:info['code_size']+0x80]
def swap32(b):
    out=bytearray(b)
    for i in range(0,len(out)-3,4): out[i:i+4]=out[i:i+4][::-1]
    return bytes(out)
sig=swap32(sig)
regions=[]; found=[]; address=0
while address<0x80000000:
    mbi=MBI()
    if not k.VirtualQueryEx(h,address,C.byref(mbi),C.sizeof(mbi)): break
    base=mbi.BaseAddress or 0; size=mbi.RegionSize
    if mbi.State==0x1000 and not mbi.Protect&0x100 and mbi.Protect&0xff in (2,4,8,0x20,0x40,0x80) and size>=0x200000:
        regions.append({'base':hex(base),'size':size,'protect':mbi.Protect})
        # The initialized data starts at physical RDRAM offset 0x82B20.
        chunk=read(base,size) if size<=0x800000 else b''
        marker=chunk.find(sig) if chunk else -1
        if marker>=0:
            rdram=base+marker-0x82b80
            if rdram == mbi.AllocationBase:
                # Verify every page of the upper4MB belongs to this allocation
                # and is committed/readable before calling it8MB RDRAM.
                upper_readable=True
                for page in range(0x400000,0x800000,0x1000):
                    page_info=MBI()
                    if (not k.VirtualQueryEx(h,rdram+page,C.byref(page_info),C.sizeof(page_info))
                        or page_info.AllocationBase!=rdram
                        or page_info.State!=0x1000
                        or page_info.Protect&0x100
                        or page_info.Protect&0xff not in (2,4,8,0x20,0x40,0x80)):
                        upper_readable=False
                        break
                ram=bytearray(0x800000 if upper_readable else 0x400000)
                for page in range(0,len(ram),0x1000):
                    data=read(rdram+page,0x1000)
                    if data: ram[page:page+len(data)]=data
                out=ROOT/f'ram-{pid}.bin'; out.write_bytes(swap32(ram))
                found.append({'rdram_base':hex(rdram),'size':len(ram),'output':str(out),'participants':ram[0x8fd8c^3],'humans':ram[0x8fd90^3]})
    address=base+size
    if not size: break
k.CloseHandle(h)
print(json.dumps({'pid':pid,'found':found,'large_region_count':len(regions)},indent=2))
if not found: sys.exit(2)
