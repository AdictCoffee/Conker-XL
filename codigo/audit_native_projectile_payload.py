"""Bounded allocation ABI and heap lifecycle checks for the two mask payloads.

Original MIPS runs here, not native gameplay. Allocation dispatch tests end at
the real kernel boundary with a failure callback. Heap tests execute both real
kernel functions; only interrupt masking is stubbed. No game files are patched.
"""
from pathlib import Path
import hashlib,json,struct
import native_actor_pool_support as a
from mips_test_cpu import CPU

ROOT=Path(__file__).resolve().parent
SP=0x80700000;RET=0xFFFFFFFF;OBJ=0x80500000;HEAP=0x80600004

class OriginalCPU(CPU):
    def __init__(self):super().__init__(b'');self.allowed=[(0x80000000,0x80800000)]
    def word(self,pc):return a.word(pc)
    def simple(self,w):
        if w>>26==0 and w&63==0x2A:
            x=self.r[w>>21&31];y=self.r[w>>16&31]
            self.r[w>>11&31]=int((x-0x100000000 if x&0x80000000 else x)<(y-0x100000000 if y&0x80000000 else y))
            self.r[0]=0
        else:super().simple(w)

def base():
    c=OriginalCPU();c.r[31]=RET
    return c

allocations=[]
for extra in (0xD0,0xD8,0xE0):
    for flags in (0,0x4000,0x400000,0x404000):
        c=base();c.r[4:8]=[OBJ,3,255,extra]
        c.put(OBJ+0x50,flags,4);c.put(SP+0x10,0,4);c.put(SP+0x14,0,4)
        seen=[]
        def fail_kernel(m):
            seen.append(m.r[4:8]+[m.get(m.r[29]+0x10,4)]);m.r[2]=0
        c.callbacks[0x10003C6C]=fail_kernel
        c.run(0x15132A4C,RET)
        assert len(seen)==1 and seen[0][0]==0x170+extra
        assert c.r[2]==0 and c.r[29]==SP
        allocations.append(dict(family='CC',extra=extra,flags=hex(flags),kernel_bytes=seen[0][0],arguments=seen[0]))
for extra in (0xB0,0xB8,0xC0):
    for flags in (0,0x00800000,0x02000000,0x80000000):
        c=base();c.r[4:8]=[OBJ,0,22,0]
        c.put(OBJ+0x40,flags,4);c.put(SP+0x24,extra,4)
        seen=[]
        def fail_kernel(m):
            seen.append(m.r[4:8]+[m.get(m.r[29]+0x10,4)]);m.r[2]=0
        c.callbacks[0x10003C6C]=fail_kernel
        c.run(0x1513D2F0,RET)
        assert len(seen)==1 and seen[0][0]==0x110+extra
        assert c.r[2]==0 and c.r[29]==SP
        allocations.append(dict(family='AC',extra=extra,flags=hex(flags),kernel_bytes=seen[0][0],arguments=seen[0]))

# Alignment constants are initialized kernel data, outside the function-only
# source mapping. Preserve and attribute their coherent boot snapshot source.
fixture=ROOT/'native-ray-scratch-return-ram.bin'
ram=fixture.read_bytes();constants=ram[0x2AC34:0x2AC4A]
heap_cases=[]
for requested in (0x240,0x248,0x250,0x1C0,0x1C8,0x1D0):
    for alignment in (1,2):
        c=base()
        for n,v in enumerate(constants):c.put(0x8002AC34+n,v,1)
        for at in (0x800380B0,0x800380B4,0x800380B8,0x800380BC):c.put(at,HEAP,4)
        c.put(HEAP+8,0x10000,4);c.put(0x8002AC30,0x10000,4)
        c.callbacks[0x10024880]=lambda m:m.r.__setitem__(2,0) # interrupt mask only
        c.r[4:8]=[requested,1,alignment,0];c.put(SP+0x10,0,4)
        c.run(0x10003C6C,RET)
        pointer=c.r[2];assert HEAP+12<=pointer<HEAP+0x10000
        header=pointer-12;tagged_size=c.get(header+8,4)
        actual=tagged_size&0xFFFFFF
        assert tagged_size>>24==1 and actual>=requested
        # Write all16 descriptor bytes inside the allocation tail.
        for at in range(pointer+requested-16,pointer+requested):c.store(at,0x5B,1)
        c.r[4]=pointer;c.r[31]=RET
        c.run(0x10004074,RET)
        assert c.r[29]==SP and c.get(HEAP+8,4)==0x10000
        assert c.get(0x800380B8,4)==HEAP and c.get(0x800380BC,4)==HEAP
        heap_cases.append(dict(requested=requested,alignment=alignment,actual_bytes=actual,pointer=hex(pointer),free_block_restored=True))

checks={0x151C0C88:0x240700D0,0x151C0CBC:0x240600D0,
        0x151C0CB0:0x24440170,0x151C0CB8:0x27A50148,
        0x151C2614:0x8FAD0200,0x151C2624:0x25AA00B0,0x151C264C:0xAFAA0024,0x151C269C:0x240600B0,
        0x151C2688:0x24440110,0x151C2694:0x27A50094}
for pc,w in checks.items():
    if w is not None:assert a.word(pc)==w,(hex(pc),hex(a.word(pc)))
report=dict(status='PASSED bounded allocation and heap fixtures; no patch installed',
    allocation_abi_cases=allocations,heap_allocate_free_cases=heap_cases,
    fixture_constants_source=str(fixture),fixture_sha256=hashlib.sha256(ram).hexdigest(),
    constants_address='0x8002ac34',constants_hex=constants.hex(),
    destructor_dispatch_base='0x8008b4d0',
    payloads=[dict(family='CC',extra_argument='a3 of15132A4C',base_bytes=368,old_payload_bytes=208,new_payload_bytes=224,
                  old_mask_offset=204,descriptor_offset=208,descriptor_bytes=16,copy_bytes_retained=208),
              dict(family='AC',extra_argument='callerSP+0x24 of1513D2F0',base_bytes=272,old_payload_bytes=176,new_payload_bytes=192,
                  old_mask_offset=172,descriptor_offset='176 + original caller arg24',descriptor_bytes=16,copy_bytes_retained=176)],
    findings=['Both allocator chains add their fixed header to the caller-provided payload size',
              'Kernel free accepts the allocation pointer and reads its header; it has no fixed payload-size argument',
              'Original memcpy lengths must remain D0/B0; the descriptor requires explicit writes after the copy',
              'AC family reserves additional caller arg24 bytes; a descriptor must follow those extras rather than overwrite them',
              'Game object retirement first moves objects to a linked list; it is not immediate heap free'],
    limitations=['Heap fixtures use a synthetic single free block and initialized alignment constants from the recorded snapshot',
                 'Game destructor callback tables and all garbage collection interleavings are not dynamically exercised',
                 'No native gameplay, extended projectile payload or77 actor scan verified by these checks'])
(ROOT/'native-projectile-payload-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(status=report['status'],allocation_abi_cases=len(allocations),heap_cases=len(heap_cases)),indent=2))
