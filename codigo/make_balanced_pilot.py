"""Keep the 2-raptor cap and allow up to 8 cavemen (10 total, ratio 4:1).

Diagnostic stage only: this does not implement the requested 64 participants.
"""
from pathlib import Path
import json
from rom_tool import build,unpack
ROOT=Path(__file__).resolve().parent
rom=(ROOT/'baseline.z64').read_bytes(); parts,_,data,_,_,_=unpack(rom)
addr=0x800AB740; offset=sum(map(len,parts))+addr-0x80082B20
assert data[addr-0x80082B20:addr-0x80082B20+12].hex()=='02000c08000802020708ffff'
manifest=ROOT/'raptor-balanced10.json'
manifest.write_text(json.dumps({'description':'Diagnostic RAPTOR pilot: up to 8 cavemen + 2 raptors, including 1 human player. Target 64 remains unimplemented.','patches':[{'offset':hex(offset+2),'old':'0c','new':'10','reason':'Allow common team size up to 8 while preserving original separate 2-raptor limit'}]},indent=2)+'\n',encoding='utf-8')
build(ROOT/'baseline.z64',manifest,ROOT/'raptor-balanced10.z64')
