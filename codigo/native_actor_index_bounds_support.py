"""Prepared eight actor-index guards; not integrated, built or installed.

These sites index actor rows, derive an index by dividing by812, or cycle
through actor flags. Identifier constants and other literal25 values stay.
"""
import native_actor_pool_support as a
changes={}
for pc in (0x1503F98C,0x1503F9CC,0x1505457C,0x1508E18C,0x15156088,0x15156134,0x1515614C,0x151896C8):
    assert a.word(pc)&65535==25
    assert a.owner(pc) in a.affected
    changes[pc]=(a.word(pc)&0xFFFF0000)|77
