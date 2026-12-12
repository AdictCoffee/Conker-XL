"""Save actual unpacked code/data for branch-aware inventories."""
import sys
from pathlib import Path
from rom_tool import unpack
root=Path(__file__).resolve().parent
name=sys.argv[1]
parts,_,data,_,_,_=unpack((root/(name+'.z64')).read_bytes(),int(sys.argv[2]) if len(sys.argv)>2 else 508)
out=root/(name+'-game.bin')
out.write_bytes(b''.join(parts)+data)
print(out.name,len(b''.join(parts)),len(data))
