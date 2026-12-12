"""Execute actual v3 cache indexing/clearing instructions with bounded RAM.

Only library64-bit shifts, bzero, and uncached geometric queries are modeled.
No gameplay, floating-point geometry, or64-player match is simulated.
"""
from pathlib import Path
import json,struct
from rom_tool import unpack,crc6105
from mips_test_cpu import CPU
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent;NAME='raptor16-tables64-v3'
rom=(ROOT/(NAME+'.z64')).read_bytes();parts,_,data,_,_,_=unpack(rom);code=b''.join(parts)
CACHE=0x80432000;END=CACHE+1536;MASK=0x80431800;SP=0x80700000;RET=0x15012340
def shift(cpu,left=False):
    value=(cpu.r[4]<<32)|cpu.r[5];bits=((cpu.r[6]<<32)|cpu.r[7])&63
    value=((value<<bits) if left else value>>bits)&0xffffffffffffffff
    for r in list(range(1,16))+[24,25]:cpu.r[r]=(0xdeaf0000+r)&0xffffffff
    cpu.r[2]=value>>32;cpu.r[3]=value&0xffffffff
def bzero(cpu):
    at,size=cpu.r[4:6]
    for n in range(size):cpu.store(at+n,0,1)
    for r in list(range(1,16))+[24,25]:cpu.r[r]=0xdeaf0000+r
def base():
    # These routines access only explicitly seeded globals, not retail data.
    cpu=CPU(code);cpu.allowed=[(SP-0x200,SP+0x200),(CACHE,END),(0x80650000,0x80650000+192*52)]
    cpu.callbacks[0x10026800]=shift
    cpu.callbacks[0x100268a4]=lambda c:shift(c,True)
    cpu.put(0x800d3094,192,4)
    cpu.put(0x800d3098,0x80650000,4)
    cpu.put(MASK,0xffffffff,4);cpu.put(MASK+4,0xffffffff,4)
    return cpu
def bits(cpu,player,asset):
    at=CACHE+24*player+8*(asset//64);value=1<<(asset%64)
    cpu.put(at,value>>32,4);cpu.put(at+4,value&0xffffffff,4)
def cache_bytes(cpu):return bytes(cpu.mem.get(a,0) for a in range(CACHE,END))
def assert_saved(cpu,before):
    assert cpu.r[29]==SP and cpu.r[31]==RET
    assert cpu.r[16:24]==before[16:24] and cpu.r[30]==before[30]
    assert not any(0x800d30f0<=a<0x800d3274 for a,size in cpu.reads)

# Chained boot initializes every cache byte and preserves the older boot hook.
cpu=base();cpu.allowed +=[(0x80430000,0x80430100),(0x80431000,0x8043174c),(0x80431750,0x80431754)]
for at in range(CACHE,END):cpu.mem[at]=0xa5
cpu.run(0x15007830,0x15007838)
assert cache_bytes(cpu)==bytes(1536) and cpu.r[29]==SP-0x38 and cpu.get(SP-4,4)==RET
assert cpu.get(0x80431750,4)==0x54424c40

# Real resource-initialization tail clears full cache but preserves3270 pointer.
cpu=base();cpu.allowed +=[(0x800d30d0,0x800d30f0)]
cpu.callbacks[0x100226f0]=bzero
cpu.put(0x800d3270,0x80678900,4)
for at in range(CACHE,END):cpu.mem[at]=0xa5
cpu.run(0x15017aec,0x15017b0c)
assert cache_bytes(cpu)==bytes(1536) and cpu.get(0x800d3270,4)==0x80678900
assert cpu.calls[0][1][:2]==[CACHE,1536]

checks=0
for player in range(64):
    for asset in (0,31,32,63,64,95,127,128,159,191):
        for present in (False,True):
            cpu=base();cpu.r[4]=player;cpu.r[5]=asset
            if present:bits(cpu,player,asset)
            # A conflicting cache entry at player modulo32 must not alias.
            other=player^32
            if not present:bits(cpu,other,asset)
            before=cpu.r[:];cpu.run(0x150a29c8,RET)
            assert cpu.r[2]==int(not present),(player,asset,present,cpu.r[2])
            assert_saved(cpu,before)
            assert all(CACHE+player*24<=a and a+size<=CACHE+player*24+24
                       for a,size in cpu.reads if CACHE<=a<END)
            checks+=1

# Lookup from a list, including rows32 and63, executes original list loop.
lookup=0
for player in (0,15,16,31,32,47,63):
    for found in (False,True):
        cpu=base();cpu.r[4]=player;cpu.r[5]=3;cpu.r[6]=0x80600000
        for i,asset in enumerate((7,65,191)):cpu.put(0x80600000+4*i,asset,4)
        if found:bits(cpu,player,191)
        before=cpu.r[:];cpu.run(0x150a2aec,RET)
        assert cpu.r[2]==(191 if found else 0xffffffff)
        assert_saved(cpu,before);lookup+=1

# Scan64 participants: force matching cache only at the requested row.
scans=0
for player in range(64):
    cpu=base();cpu.r[4]=128;bits(cpu,player,128);before=cpu.r[:]
    cpu.run(0x150a2ca4,RET);assert cpu.r[2]==player;assert_saved(cpu,before);scans+=1
cpu=base();cpu.r[4]=191;cpu.run(0x150a2ca4,RET);assert cpu.r[2]==0xffffffff;scans+=1

# Original cache invalidation clears exactly one asset bit in all64 rows.
invalidations=0
for asset in (0,31,32,63,64,127,128,191):
    cpu=base();cpu.r[4]=asset;cpu.r[5]=1
    for at in range(CACHE,END):cpu.mem[at]=255
    expected=bytearray(bytes([255])*1536)
    for player in range(64):
        offset=24*player+8*(asset//64);value=0xffffffffffffffff^(1<<(asset%64))
        expected[offset:offset+8]=value.to_bytes(8,'big')
    before=cpu.r[:];cpu.run(0x150a2864,RET)
    assert cache_bytes(cpu)==expected;assert_saved(cpu,before)
    assert len([1 for a,size in cpu.writes if CACHE<=a<END])==128
    invalidations+=1

# Original population block must select row63 rather than skip or alias it.
population=0
for player in (0,15,16,31,32,63,64):
    cpu=base();cpu.put(SP+0x50,player,4)
    for at in range(CACHE,END):cpu.mem[at]=255
    cpu.run(0x150a15fc,0x150a1648)
    assert cpu.r[21]==(CACHE+player*24 if player<64 else 0)
    if player<64:
        assert cpu.get(CACHE+player*24,8)==0
        assert cpu.get(CACHE+player*24+8,8)==0xffffffffffffffff
    else:assert cache_bytes(cpu)==bytes([255])*1536
    population+=1

# Inactive row63 falls back to its own actor, without reading any cache row.
cpu=base();cpu.put(MASK+4,0x7fffffff,4);cpu.r[4]=63;cpu.r[5]=10
cpu.put(0x800d3098,0x80650000,4)
cpu.callbacks[0x150a1da0]=lambda c:c.r.__setitem__(2,1)
cpu.run(0x150a29c8,RET)
assert cpu.calls[-1][1][:3]==[0x80418000+63*812,0x80650000+10*52,1]
assert not any(CACHE<=a<END for a,size in cpu.reads)
for guard in GUARDS:
    checksum=reduce_words(code[guard['start']:guard['end']],guard['operation'])
    hi,lo=struct.unpack_from('>II',code,guard['constant'])
    assert checksum==((hi&65535)<<16)|(lo&65535)
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
report={'rom':NAME,'cache_bytes':1536,'single_queries':checks,'list_lookups':lookup,
    'participant_scans':scans,'all64_row_invalidations':invalidations,'population_cases':population,
    'boot_and_resource_clear_passed':True,'old_adjacent_pointer_preserved':True,
    'code_guards_and_crc_passed':True,'actual_participant_limit':16,
    'limitations':'Synthetic integer execution; library shifts/bzero and geometric fallback modeled. No64-player gameplay.'}
(ROOT/'participant64-cache-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
