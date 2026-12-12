"""Determine native function boundaries for the preserved four-bank inventory."""
from pathlib import Path
import bisect,collections,json,struct,tomllib
ROOT=Path(__file__).resolve().parent
symbols=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in symbols['section'] for f in s.get('functions',[])}
starts=sorted(functions);game=(ROOT/'game.bin').read_bytes()
plan=json.loads((ROOT/'resource-float-bank-plan.json').read_text())
found=collections.defaultdict(list)
for item in plan['bank_candidates']:
    pc=int(item['pc'],16);start=starts[bisect.bisect_right(starts,pc)-1]
    assert start<=pc<start+functions[start]['size']
    assert int.from_bytes(game[pc-0x15000000:pc-0x15000000+4],'big')==int(item['word'],16)
    found[start].append(item)
reports=[]
for start,items in sorted(found.items()):
    f=functions[start];indirect=[];external=[]
    for pc in range(start,start+f['size'],4):
        w=struct.unpack_from('>I',game,pc-0x15000000)[0];op=w>>26;rs=w>>21&31
        if op==0 and w&63==8 and rs!=31:indirect.append(hex(pc))
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            delta=(w&65535)-(65536 if w&32768 else 0)
            if not start<=pc+4+delta*4<start+f['size']:external.append(hex(pc))
    reports.append({'function':f['name'],'start':hex(start),'size':f['size'],'sites':items,
        'indirect_jumps':indirect,'external_branches':external})
report={'status':'Audit only','sites':len(plan['bank_candidates']),'functions':reports}
(ROOT/'native-float-banks-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'sites':report['sites'],'functions':[
    {k:v for k,v in f.items() if k!='sites'} for f in reports]},indent=2))
