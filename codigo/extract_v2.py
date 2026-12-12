from pathlib import Path
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
parts,_,data,_,_,_=unpack((ROOT/'raptor16-capacity77-v2.z64').read_bytes())
(ROOT/'capacity77-v2-game.bin').write_bytes(b''.join(parts)+data)
print('Extracted current built code and initialized data:',sum(map(len,parts)),len(data))
