"""Small evidence file: exact verified instructions, never guessed patches."""
from pathlib import Path
import json,struct
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes()
checks=[
    (0x15016378,0x808e0000,'Participant count is read with signed LB; 128 would become negative.'),
    (0x1501639c,0x2463032c,'Actor record stride is 812 bytes.'),
    (0x15016b68,0x95ce2340,'Actor creation reads a 16-bit participant mask at 0x800D2340.'),
    (0x15016b70,0x00d8c804,'Actor creation tests a 32-bit variable shift; indices >=32 alias.'),
    (0x15018700,0xa42018a0,'Reset stores a halfword to the participant mask at 0x800D18A0.'),
    (0x151e2c7c,0x28e10010,'Multiplayer initializer iterates 16 roster slots.'),
    (0x151e2d20,0x28410010,'Another initializer path is explicitly bounded at 16.'),
    (0x151e2e60,0x24010010,'Actor-kind roster is bounded at 16.'),
    (0x151e2f1c,0x24050010,'Result/participant table clears only 16 bytes.'),
    (0x151e8b20,0xa42d0bcc,'Multiplayer state writes a halfword mask at 0x800E0BCC.'),
    (0x1505ed58,0x24060019,'Generic actor allocator reserves record25 as its failure/sentinel slot.'),
    (0x1505ed60,0x28410019,'Generic actor allocation scans at most25 usable records.'),
    (0x15082b64,0x24010019,'Object creation rejects actor index25, even for explicit-slot allocation.'),
    (0x1505f190,0x2483032c,'Actor initialization clears exactly one812-byte record.'),
]
out=[]
for pc,word,reason in checks:
    actual=struct.unpack_from('>I',game,pc-0x15000000)[0]
    if actual!=word: raise ValueError(f'Instruction mismatch at {pc:#x}: {actual:#x}')
    out.append({'pc':hex(pc),'word':f'{word:08x}','finding':reason})
report={'target':64,'status':'not implemented','verified_instructions':out,'estimated_actor_records_bytes':{str(n):n*812 for n in (16,64,128,256,512,1024)},'notes':['Retail allocator and creation instructions confirm25 usable actor records plus a sentinel record. Other iterator and reset paths still need audit.','Existing map objects share the actor array; capacity must cover participants, world objects and a relocated sentinel. Bots require state allocations beyond the812-byte records.','The experimental RAPTOR pilot remains within16 participants and does not resolve these64-participant constraints.']}
(ROOT/'verified-limits.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
