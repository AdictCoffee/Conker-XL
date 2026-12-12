"""Decode the retail OS fault context from an already captured RAM image."""
from pathlib import Path
import sys, struct, json
ram=Path(sys.argv[1]).read_bytes()
u32=lambda at:struct.unpack_from('>I',ram,at)[0]
pointer=u32(0x2be04)
report={'ram_capture':str(Path(sys.argv[1]).resolve()),'faulted_thread':hex(pointer)}
if pointer:
    at=pointer&0x1fffffff
    if not 0<=at<len(ram)-0x1b0: raise ValueError('Invalid faulted thread pointer')
    names='at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 gp sp s8 ra lo hi'.split()
    report.update(state=struct.unpack_from('>H',ram,at+0x10)[0],flags=struct.unpack_from('>H',ram,at+0x12)[0],
        thread_id=u32(at+0x14),pc=hex(u32(at+0x11c)),cause=hex(u32(at+0x120)),bad_address=hex(u32(at+0x124)),
        registers={name:hex(struct.unpack_from('>Q',ram,at+0x20+8*i)[0]) for i,name in enumerate(names)})
if len(sys.argv)>2: Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
