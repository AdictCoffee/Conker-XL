"""Native participant query-cache:64 rows reserved,16-row callers retained."""
from pathlib import Path
import json
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
plan=json.loads((ROOT/'native-participant-cache-plan.json').read_text())
owners={int(f['vram'],16) for f in plan['functions']}
new_owners={int(f['vram'],16) for f in plan['functions'] if not f['already_replaced']}
assert new_owners=={0x15017930,0x150A2864}
relocations={}
for g in plan['groups']+[dict(high='0x150a28d0',low='0x150a28d4',offset=64*24)]:
    hi,lo=int(g['high'],16),int(g['low'],16);h,w=a.word(hi),a.word(lo)
    assert h>>26==15 and w>>26 in (9,35)
    symbol='conker_native_query_cache+'+str(g['offset'])
    relocations[hi]=f'lui ${h>>16&31},%hi({symbol})'
    relocations[lo]=(f'addiu ${w>>16&31},${w>>21&31},%lo({symbol})' if w>>26==9 else f'lw ${w>>16&31},%lo({symbol})(${w>>21&31})')
assert len(relocations)==16 and not set(relocations)&set(a.relocations)
def c_state():return r'''
typedef struct {u32 magic,version,capacity,frames,limit,used,before,reserved;u8 rows[64*24];u32 after;} QueryCache;
volatile QueryCache conker_native_query_cache_state __attribute__((aligned(16)))={0x43434836,1,64,0,16,0,0x43434231,0,{0},0x43434232};
__asm__(".global conker_native_query_cache\n.set conker_native_query_cache,conker_native_query_cache_state+32");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_query_cache(void){u32 row,i;volatile QueryCache* c=&conker_native_query_cache_state;c->frames++;c->used=0;for(row=0;row<16;row++){for(i=0;i<24;i++)if(c->rows[row*24+i]){c->used++;break;}}}
'''
