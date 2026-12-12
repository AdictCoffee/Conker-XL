from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent
ram=Path(sys.argv[1]).read_bytes()
count=ram[0x8fd8c]; humans=ram[0x8fd90]
actor_base=int(sys.argv[3],0) if len(sys.argv)>3 else 0xcc2d0
if actor_base>=0x80000000: actor_base-=0x80000000
records=int(sys.argv[4],0) if len(sys.argv)>4 else 26
if not 1<=records<=1025: raise ValueError('Invalid record count')
if actor_base+records*0x32c>len(ram): raise ValueError('Actor pool is outside captured RDRAM')
actors=[]
for i in range(records):
    at=actor_base+i*0x32c
    actors.append({'index':i,'state':struct.unpack_from('>i',ram,at)[0], 'kind':ram[at+4], 'unique_id':ram[at+0x3b], 'position':struct.unpack_from('>3f',ram,at+0x14), 'state_pointer':hex(struct.unpack_from('>I',ram,at+0x31c)[0])})
report={'participants':count,'humans':humans,'bots':count-humans,'slot_configuration':ram[0x8fe44:0x8fe54].hex(),'teams':list(ram[0xe0c00:0xe0c10]), 'multiplayer_mode':ram[struct.unpack_from('>I',ram,0x8fdd4)[0]-0x80000000+0x42], 'actors':actors}
report['actor_base']=hex(0x80000000+actor_base)
report['records_inspected']=records
out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'current-census.json'
out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='actors'},indent=2))
