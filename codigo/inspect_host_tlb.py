"""Read-only examination of Project64's page-translation tables.

Identifies tables by the KSEG0 identity-map pattern, never by guessed addresses.
"""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import json,struct,sys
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
ram_base=0x492d0000
marker=struct.pack('<I',(ram_base-0x80000000)&0xffffffff)*8
address=0; tables=[]
while address<0x80000000:
    info=MBI()
    if not k.VirtualQueryEx(h,address,C.byref(info),C.sizeof(info)): break
    base=info.BaseAddress or 0; size=info.RegionSize
    if (info.State==0x1000 and not info.Protect&0x100 and
        info.Protect&0xff in (2,4,8,0x20,0x40,0x80) and size>=0x400000):
        candidate=info.AllocationBase
        if read(candidate+0x200000,32)==marker:
            entries=[]
            for virt in (0x1507c3e0,0x1507c000,0x1507d000,0x80410000,0x800cc2d0):
                raw=read(candidate+(virt>>12)*4,4)
                delta=struct.unpack('<I',raw)[0]
                host=(delta+virt)&0xffffffff
                opcode=read(host,4)
                entries.append({'virtual':hex(virt),'host':hex(host),'physical':hex(host-ram_base),
                    'value':hex(struct.unpack('<I',opcode)[0]) if len(opcode)==4 else None})
            tables.append({'table':hex(candidate),'entries':entries})
    address=base+size
    if not size: break
k.CloseHandle(h)
report={'pid':pid,'identified_tables':tables,'sources':['https://github.com/zeromus/pj64/blob/master/Tlb.cpp',
    'https://github.com/zeromus/pj64/blob/master/Memory.cpp'],'process_writes':False}
(ROOT/'relocated-v3-host-tlb.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
