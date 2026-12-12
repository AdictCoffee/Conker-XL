"""Report remaining25 literals near pool references for manual review."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'raptor16-capacity77-v1.json').read_text())
patched={int(p['offset'],16)+0x15000000 for p in manifest['patches'] if p.get('target','game')=='game'}
inventory=json.loads((ROOT/'pool-capacity-candidates.json').read_text())
remaining=[]
for row in inventory['candidates']:
    word=int(row['word'],16); pc=int(row['pc'],16)
    if word&65535!=25 or ((word>>21)&31)==29 or pc in patched: continue
    remaining.append(row)
report={'status':'Candidates only: identifiers and other constants must not be changed blindly',
    'rom':'raptor16-capacity77-v1.z64','remaining':remaining}
(ROOT/'remaining-capacity-candidates.json').write_text(json.dumps(report,indent=2)+'\n')
for row in remaining: print(row['pc'],row['word'])
