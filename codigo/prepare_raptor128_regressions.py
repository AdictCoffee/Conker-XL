"""Adapt frozen55 bounded regression fixtures with explicit dimensional edits."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;manifest=[]
def create(name,changes):
 p=R/name;s=p.read_text();original=hashlib.sha256(p.read_bytes()).hexdigest()
 for old,new in changes:
  assert old in s,(name,old);s=s.replace(old,new)
 dest=R/name.replace('check_native_','check_128_');dest.write_text('# Adapted from v55 for224; see raptor128-regression-provenance.json\n'+s)
 manifest.append(dict(source=name,source_sha256=original,adapted=dest.name,edits=changes))
create('check_native_wall_floor.py',[('n=64','n=224'),('range(64)','range(224)'),('index<51','index<179'),('(2,65)','(2,225)')])
create('check_native_instant_weapons.py',[('n=64','n=224'),('(2,65)','(2,225)')])
create('check_native_armed_goal.py',[('0x8008FD8C,64,1','0x8008FD8C,224,1'),('r+16,64,4','r+16,224,4'),('range(64)','range(224)'),('*64+','*224+'),('==59','==219'),('armed_bot_cases=59','armed_bot_cases=219')])
create('check_native_weapon_navigation.py',[('0x8008FD8C,64,1','0x8008FD8C,224,1'),('r+16,64,4','r+16,224,4'),('links+20,64,4','links+20,224,4'),('*64+','*224+'),('51:[0,0,0]','51:[0,0,0],178:[0,0,0]'),('(31,39,47)','(31,39,47,178)'),('weapon_route\']+16,4)==3',"weapon_route']+16,4)==4"),('reroutes=3','reroutes=4'),('+32+64*44','+32+224*44')])
create('check_native_spawn_points.py',[('range(64)','range(224)'),('63,64)','63,64,96,127,128,178,179,223,224)'),('(17,64)','(17,224)'),('((0x2430,51),(0x2450,13))','((0x2430,179),(0x2450,45))')])
create('check_native_numeric_goal100.py',[('==64 and','==224 and'),("R/'native-numeric-goal100-check.json'","R/'raptor128-numeric-check.json'")])
(R/'raptor128-regression-provenance.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('Prepared',len(manifest),'adapted224 regressions')
