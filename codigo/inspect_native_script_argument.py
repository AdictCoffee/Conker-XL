import json,struct
from pathlib import Path
R=Path(__file__).resolve().parent
d=json.loads((R/'native-roster64-v39-script-exception.json').read_text())
print('WRITES',len(d['writes']))
for i,w in enumerate(d['writes']):
    if not w.get('context_candidates'):continue
    rec=bytes.fromhex(w['actor'])
    print('EVENT',i,w['rip'],'type',rec[0x232],'current',w['current_actor'])
    for n,c in w['context_candidates'].items():
        gpr=struct.unpack_from('<32Q',bytes.fromhex(c))
        print('CTX',n,[hex(x) for x in gpr])
    for n,v in w['guest_records'].items():
        print('RECORD',n,v['address'],v['data'][:160])
        if n.endswith('_r16'):
            b=bytes.fromhex(v['data']);print('WORDS',[hex(x) for x in struct.unpack_from('>16I',b)])
print('FAULT',d['exceptions'][0]['registers'])
