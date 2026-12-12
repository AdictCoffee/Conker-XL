"""Build a bounded RAPTOR pilot within the engine's existing 16-slot tables."""
from pathlib import Path
import json
from rom_tool import build,unpack
ROOT=Path(__file__).resolve().parent
rom=(ROOT/'baseline.z64').read_bytes()
parts,_,data,_,_,_=unpack(rom)
code_size=sum(map(len,parts))
addr=0x800AB710+4*12
offset=code_size+addr-0x80082B20
expected='02000c08000802020708ffff'
assert data[addr-0x80082B20:addr-0x80082B20+12].hex()==expected
patches=[{'offset':hex(offset+2),'old':'0c','new':'10','reason':'RAPTOR team-menu maximum total: 12 -> 16'}, {'offset':hex(offset+7),'old':'02','new':'00','reason':'Remove separate 2-raptor team cap; existing per-team clamp stays at 8'}]
manifest=ROOT/'raptor16-pilot.json'
manifest.write_text(json.dumps({'description':'Experimental RAPTOR pilot, up to 16 total participants; not the 64-participant mod','patches':patches},indent=2)+'\n',encoding='utf-8')
build(ROOT/'baseline.z64',manifest,ROOT/'raptor16-pilot.z64')
