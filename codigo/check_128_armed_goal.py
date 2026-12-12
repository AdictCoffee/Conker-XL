# Adapted from v55 for224; see raptor128-regression-provenance.json
"""Compiled armed-bot preference alignment; no weapon or ammo is granted."""
def verify(Model,raw,S):
 class GoalModel(Model):
  def simple(self,w):
   if w>>26==0 and w&63==0x18:
    a=self.r[w>>21&31];b=self.r[w>>16&31]
    a=a-0x100000000 if a&0x80000000 else a;b=b-0x100000000 if b&0x80000000 else b
    v=(a*b)&0xFFFFFFFFFFFFFFFF;self.hi=v>>32;self.lo=v&0xFFFFFFFF
   else:super().simple(w)
 r=0x80420000;pool=S['conker_native_actor_pool'];wb=S['conker_native_word_banks'];sb=S['conker_native_script_participants']
 def setup():
  c=GoalModel(raw);c.hi=1;c.lo=2;c.r[31]=0xFFFFFFFF;c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
  c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1);c.put(0x8008FD8C,224,1);c.put(0x800D23B0,r,4)
  c.put(r,0x2000,4);c.put(r+16,224,4);c.put(wb+12,r,4);c.put(sb+12,r,4)
  for i in range(224):
   a=pool+i*812;st=0x80450000+i*512;c.put(a,1,4);c.put(a+0x127,i,1);c.put(a+0x1CA,6,1);c.put(a+0x31C,st,4);c.put(st+0x75,0xC1,1)
   c.put(S['conker_native_roster']+i,254,1);c.put(wb+40+(26*224+i)*4,0,4);c.put(sb+32+(5*224+i)*4,0x3F,4)
  c.put(r+0x1174,0x41,4);return c
 c=setup()
 # Independent exclusions: human, raptor, dead, unassigned, changing weapon.
 c.put(S['conker_native_roster'],0,1);c.put(pool+51*812,31,4);c.put(pool+25*812+0x1CA,0,1)
 c.put(wb+40+(26*224+32)*4,0xFFFFFFFF,4);c.put(0x80450000+33*512+0x75,3,1)
 c.run(S['native_raptor_armed_goal'],0xFFFFFFFF,max_steps=100000)
 excluded={0,25,32,33,51}
 for i in range(224):assert c.get(sb+32+(5*224+i)*4,4)==(0x3F if i in excluded else 0x41),i
 assert c.get(S['conker_native_armed_goal']+12,4)==219
 for i in range(224):assert c.get(0x80450000+i*512+0x75,1)==(3 if i==33 else 0xC1)
 c=setup();c.put(0x80410042,1,1);c.run(S['native_raptor_armed_goal'],0xFFFFFFFF,max_steps=1000)
 assert c.get(S['conker_native_armed_goal']+12,4)==0
 return dict(result='PASSED',armed_bot_cases=219,exclusions=sorted(excluded),human_and_raptor_unchanged=True,
  weapon_ammo_not_granted=True,other_mode_unchanged=True,limitation='Preference consistency only; bot combat and departure from pickup points await gameplay.')
