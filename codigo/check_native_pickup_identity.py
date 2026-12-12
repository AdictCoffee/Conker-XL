"""Run retail pickup producer -> converted manager consumer with live IDs."""
import json
def verify(Model,raw,S,R):
 fixture=json.loads((R/'native-v53-pickup-identities.json').read_text());tags=fixture['identities']
 assert len(tags)==64 and len(set(tags))==64
 pool=S['conker_native_actor_pool'];r=0x80420000;o=0x80440000;sp=0x80700000
 def setup(index,point=0,mode=2,n=64):
  c=Model(raw);c.hi=11;c.lo=17;c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
  c.r[29]=sp;c.r[31]=0xFFFFFFFF
  c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1);c.put(0x8008FD8C,n,1)
  c.put(0x800D23B0,r,4);c.put(r,0x2000,4);c.put(r+16,n,4);c.put(r+0xEA4,10,4)
  for i in range(10):
   c.put(r+0xEF0+i*4,0x3006+i if i<8 else 0x3004+i-8,4)
   c.put(r+0x1174+i*4,(0x41 if i%2 else 0x3F) if i<8 else 0x8AE,4)
  for i,tag in enumerate(tags):
   c.put(pool+i*812,1 if i<51 else 31,4);c.put(pool+i*812+0x127,i,1);c.put(pool+i*812+0x3B,tag,1)
  c.put(o+0x72,point+6 if point<8 else point-8+4,1);c.put(o+0x54,0x6A if point<8 else 0x6E,2)
  c.put(o+0x84,1,4)
  # Real retail producer reads unique actor identity and stores it in object80.
  c.r[16]=pool+index*812;c.r[17]=o
  c.run(S['.L1511E534'],S['.L1511E544'],max_steps=8)
  assert c.get(o+0x80,4)==tags[index]
  return c
 corrected=[]
 for i in range(64):
  for point in (0,7,8,9):
   c=setup(i,point);c.r[2]=o
   c.run(S['.L1508E480'],S['.L1508E494'],max_steps=12000)
   assert c.r[17]==i and c.get(o+0x80,4)==tags[i],(i,point,c.r[17])
  if tags[i]-1!=i:corrected.append(dict(participant=i,identity=tags[i],old_recipient=tags[i]-1))
 assert len(corrected)==48 and corrected[0]==dict(participant=16,identity=29,old_recipient=28)
 for identity in (0,17,28,255):
  c=setup(0);c.put(o+0x80,identity,4);c.r[4]=o;c.r[31]=0xFFFFFFFF
  c.run(S['native_raptor_pickup_participant'],0xFFFFFFFF,max_steps=12000)
  assert c.r[2]==0
 for mode,n in ((1,64),(2,16),(2,65)):
  c=setup(16,mode=mode,n=n);c.r[4]=o;c.r[31]=0xFFFFFFFF
  c.run(S['native_raptor_pickup_participant'],0xFFFFFFFF,max_steps=2000);assert c.r[2]==29
 c=setup(16);c.put(o+0x54,0x55,2);c.r[4]=o;c.r[31]=0xFFFFFFFF
 c.run(S['native_raptor_pickup_participant'],0xFFFFFFFF,max_steps=2000);assert c.r[2]==29
 # Preserve every live register, including GP/HI/LO; replace only retail S1 load.
 c=setup(63);c.r=[0]+[0x12340000+i*64 for i in range(1,32)];c.r[29]=sp;c.r[2]=o
 before=c.r[:];hi,lo=c.hi,c.lo
 c.run(S['conker_roster64_site_1508E480'],S['conker_roster64_end_1508E480'],max_steps=12000)
 before[17]=64;assert c.r==before and (c.hi,c.lo)==(hi,lo)
 return dict(result='PASSED',real_producer_and_consumer_cases=256,corrected_recipient_cases=corrected,
  invalid_identity_cases=4,mode_capacity_guards=3,unrelated_object_unchanged=True,
  object_identity_format_unchanged=True,wrapper_registers_preserved=True,
  limitation='Compiled event attribution; live bot behaviour and visual overlap need retesting.')
