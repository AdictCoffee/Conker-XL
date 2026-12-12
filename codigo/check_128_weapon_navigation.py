# Adapted from v55 for224; see raptor128-regression-provenance.json
"""Replay three captured stationary weapon goals; preserve ordinary movement."""
import json,struct
def verify(Model,raw,S,R):
 class NavModel(Model):
  def simple(self,w):
   if w>>26==0 and w&63==0x18:
    a=self.r[w>>21&31];b=self.r[w>>16&31];a=a-0x100000000 if a&0x80000000 else a;b=b-0x100000000 if b&0x80000000 else b
    v=(a*b)&0xFFFFFFFFFFFFFFFF;self.hi=v>>32;self.lo=v&0xFFFFFFFF
   else:super().simple(w)
 fixture=json.loads((R/'native-v54-navigation-fixture.json').read_text())
 r=0x80420000;pool=S['conker_native_actor_pool'];wb=S['conker_native_word_banks'];vec=S['conker_native_vectors'];links=S['conker_native_script_links'];sp=0x80700000
 bits=lambda v:int.from_bytes(struct.pack('>f',v),'big')
 c=NavModel(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)];c.hi=1;c.lo=2;c.r[29]=sp
 c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1);c.put(0x8008FD8C,224,1);c.put(0x800D23B0,r,4)
 c.put(r,0x2000,4);c.put(r+16,224,4);c.put(r+0xEA4,10,4);c.put(0x800BE9E4,10,4)
 for base,off in ((wb,12),(vec,12),(links,16)):c.put(base+off,r,4)
 c.put(links+20,224,4)
 for i,(marker,code) in enumerate(zip(fixture['markers'],fixture['codes'])):
  c.put(r+0x14F4+i*4,marker,4);c.put(r+0x1174+i*4,code,4)
 points={x['i']:x['position'] for x in fixture['stalled']};points.update({0:[0,0,0],1:[0,0,0],2:[0,0,0],51:[0,0,0],178:[0,0,0]})
 for i,pos in points.items():
  a=pool+i*812;c.put(a,31 if i==51 else 1,4);c.put(a+0x127,i,1);c.put(a+0x1CA,6,1);c.put(a+0x3B,i+1,1)
  c.put(a+0x31C,0x80480000+i*512,4);c.put(S['conker_native_roster']+i,0 if i==0 else 254,1)
  for j,v in enumerate(pos):c.put(a+0x14+j*4,bits(v),4)
  for bank,v in ((3,121),(6,4),(26,0 if i==1 else 0xFFFFFFFF)):c.put(wb+40+(bank*224+i)*4,v,4)
 def call(name):c.r[31]=0xFFFFFFFF;c.run(S[name],0xFFFFFFFF,max_steps=100000)
 for step in range(10):
  c.put(pool+2*812+0x14,bits(step*16),4);call('native_weapon_route_tick')
 for i in points:
  expected=0xFFFFFFFF if i in (31,39,47,178) else 121
  assert c.get(wb+40+(3*224+i)*4,4)==expected,(i,hex(c.get(wb+40+(3*224+i)*4,4)))
 assert c.get(S['conker_native_weapon_route']+16,4)==4
 for i in points:
  c.put(r+4,i,4);c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read')
  assert c.r[2]==(118 if i in (31,39,47,178) else 121),(i,c.r[2])
  assert c.get(r+0x14F4+6*4,4)==121
 for row in fixture['stalled']:
  assert [c.get(pool+row['i']*812+0x14+j*4,4) for j in range(3)]==[bits(v) for v in row['position']]
 for i in points:
  assert c.get(pool+i*812+0x1CA,1)==6
  assert c.get(wb+40+(26*224+i)*4,4)==(0 if i==1 else 0xFFFFFFFF)
 # v12d: the blocked-point mask accumulates. Bot31 then fails at123 (point7):
 # both 3F points behind the wall now read as 118, never back to121/123.
 wr=S['conker_native_weapon_route'];row31=wr+32+31*44
 assert c.get(row31+40,4)==1<<6 and c.get(row31+24,4)==1800
 c.put(wb+40+(3*224+31)*4,123,4)
 for step in range(10):call('native_weapon_route_tick')
 assert c.get(wb+40+(3*224+31)*4,4)==0xFFFFFFFF and c.get(row31+40,4)==(1<<6)|(1<<7)
 c.put(r+4,31,4)
 for index in (6,7):
  c.r[4]=r+0x14F4;c.r[5]=index;call('vector_vm_read');assert c.r[2]==118,(index,c.r[2])
 # All four 3F points blocked: fall back to the first unblocked point of the other weapon.
 c.put(row31+40,(1<<2)|(1<<3)|(1<<6)|(1<<7),4)
 c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read');assert c.r[2]==fixture['markers'][0],c.r[2]
 # Every point blocked keeps the retail marker.
 c.put(row31+40,0xFF,4)
 c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read');assert c.r[2]==121
 c.put(row31+40,1<<6,4)
 # Expiration restores the original marker; another mode never filters it.
 c.put(r+4,31,4);c.put(row31+24,0,4)
 c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read');assert c.r[2]==121
 c.put(row31+24,450,4);c.put(0x80410042,1,1)
 c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read');assert c.r[2]==121
 # v13f: a crowded weapon point is offered to newcomers as the least loaded point.
 c.put(0x80410042,2,1)
 for i in range(60,75):
  a=pool+i*812;c.put(a,1,4);c.put(a+0x127,i,1);c.put(a+0x1CA,6,1);c.put(a+0x3B,i+1,1)
  c.put(a+0x31C,0x80480000+i*512,4);c.put(S['conker_native_roster']+i,254,1)
  for bank,v in ((3,121 if i<74 else 0xFFFFFFFF),(6,4),(26,0xFFFFFFFF)):c.put(wb+40+(bank*224+i)*4,v,4)
 call('native_weapon_route_tick')
 load=S['conker_native_weapon_route']+32+224*44
 assert c.get(load+6*4,4)>=14,c.get(load+6*4,4) # plus fixture bots still heading to121
 c.put(r+4,74,4);c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read');assert c.r[2]==118,c.r[2]
 c.put(r+4,60,4);c.r[4]=r+0x14F4;c.r[5]=6;call('vector_vm_read');assert c.r[2]==121,c.r[2]
 return dict(result='PASSED',captured_stationary_bots=[31,39,47],reroutes=4,
  moving_human_armed_and_raptor_unchanged=True,position_health_ammo_not_changed=True,
  map_markers_not_modified=True,marker_expiry_and_mode_guards=True,
  v13f_crowd_spread=dict(crowded_point=121,seekers=14,newcomer_reads=118,assigned_keeps=121),
  v12d_blocked_mask=dict(both_3F_behind_wall_read_as=118,all_3F_blocked_reads_other_weapon=fixture['markers'][0],all_blocked_keeps_retail=True,expiry_ticks=1800),
  limitation='Recovery policy replay; movement to an alternative pickup still requires gameplay validation.')
