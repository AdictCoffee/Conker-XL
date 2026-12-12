"""Preserve the tested v41 build and audit the additional owner lookup switch."""
from pathlib import Path
import json, shutil
import native_actor_pool_support as a
R=Path(__file__).resolve().parent
B=R/'cbfd-native-source/mods/participant_vectors_roster64'
D=R/'native-failed-roster64-v41'
if D.exists():raise SystemExit('The v41 archive already exists; do not overwrite it with a later build.')
D.mkdir()
files=[B/'mod.toml',B/'src/vectors.c',B/'src/vectors.s']
files += [B/'build'/n for n in ('conker_participant_vectors.nrm','mod_binary.bin','mod_syms.bin','mod.elf','mod.map','mod.json')]
files += [R/'build_native_vectors.py',R/'native-roster64-build.json']
files += list(R.glob('native*support.py'))+list(R.glob('check_native*.py'))+list(R.glob('native-roster64-*-check.json'))
for p in files:
    if p.exists():shutil.copy2(p,D/p.name)
lo=0x151C9BA0
f=a.functions[lo]
data={'functions':[{'function':f['name'],'vram':hex(lo),'size':f['size'],
 'indirect_jumps':[{'pc':'0x151c9c30','word':f'{a.word(0x151C9C30):08x}','register':24}],
 'external_branches':[]}]}
(R/'native-onebased-dispatch-input.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps({'archive':str(D),'copied_files':sum(p.exists() for p in files),'new_dispatch':data},indent=2))
