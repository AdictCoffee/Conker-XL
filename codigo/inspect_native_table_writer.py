import json,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent
d=json.loads((R/(sys.argv[1] if len(sys.argv)>1 else 'native-roster64-v39-table-writer-exception.json')).read_text())
print('WRITES',len(d['writes']),'detach',d.get('detach_ok'),'restore',d.get('debug_registers_restored'))
for i,w in enumerate(d['writes']):
    print('EVENT',i,'RIP',w['rip'],'bits',w['watch_bits'],'TABLE',w.get('table_words'),'RESOURCE',w.get('resource_pointer'),'WATCH',w.get('watched_table_address'))
    b=bytes.fromhex(w['resource_words'])
    for off in (0x4,0x1edc,0x1ee4):print('FIELD',hex(off),hex(struct.unpack_from('>I',b,off)[0]))
    for name,data in w.get('context_candidates',{}).items():
        g=struct.unpack_from('<32Q',bytes.fromhex(data));print('CTX',name,[hex(x&0xffffffff) for x in g])
    print('CODE',w['code_bytes'])
