"""Four participant cache bounds64; ACT6 queries and64-row storage required."""
import native_actor_pool_support as a
changes={}
for pc in (0x150A1608,0x150A2A00,0x150A2B20,0x150A2CF8):
    assert a.word(pc)&65535==16
    changes[pc]=(a.word(pc)&0xFFFF0000)|64
def c_state(source):
    return source.replace('1,64,0,16,0,','1,64,0,64,0,').replace('row<16','row<64')
