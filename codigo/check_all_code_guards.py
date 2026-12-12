"""Check actual decompressed ROMs, checker dependencies and failure paths."""
from pathlib import Path
import json,struct,sys
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
original=(ROOT/'game.bin').read_bytes()
reports=[]
names=sys.argv[1:] or ['raptor16-numeric-p1.z64','raptor16-relocated-v3.z64','raptor16-relocated-v4.z64','raptor16-capacity77-v1.z64','raptor16-capacity77-v2.z64']
for name in names:
    rom=(ROOT/name).read_bytes(); parts,_,data,*_=unpack(rom); game=b''.join(parts)+data
    assert struct.unpack_from('>II',rom,0x10)==crc6105(rom)
    guards=[]
    for guard in GUARDS:
        at=guard['constant']
        expected=((struct.unpack_from('>I',game,at)[0]&65535)<<16)|(struct.unpack_from('>I',game,at+4)[0]&65535)
        actual=reduce_words(game[guard['start']:guard['end']],guard['operation'])
        assert game[at+8:at+28]==original[at+8:at+28],guard['name']+' failure path changed'
        corrupted=bytearray(game[guard['start']:guard['end']]); corrupted[3]^=1
        assert reduce_words(corrupted,guard['operation'])!=actual
        guards.append({'name':guard['name'],'actual':hex(actual),'expected':hex(expected),
            'matches':actual==expected,'failure_path_preserved':True,'synthetic_corruption_detected':True})
    if name!='raptor16-relocated-v3.z64': assert all(g['matches'] for g in guards)
    else: assert [g['matches'] for g in guards]==[True,False,True,False]
    reports.append({'rom':name,'guards':guards})
(ROOT/'all-code-guards-check.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports,indent=2))
