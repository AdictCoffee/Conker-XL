# Adapted from v55 for224; see raptor128-regression-provenance.json
"""Replay captured roof projection through the compiled integer guard."""
import struct,json
def verify(Model,raw,S,R):
    class WallModel(Model):
        def simple(self,w):
            if w>>26==0 and w&63==0x18:
                rs=w>>21&31;rt=w>>16&31
                a=self.r[rs];b=self.r[rt];a=a-0x100000000 if a&0x80000000 else a;b=b-0x100000000 if b&0x80000000 else b
                value=(a*b)&0xFFFFFFFFFFFFFFFF;self.hi=value>>32;self.lo=value&0xFFFFFFFF
            else:super().simple(w)
    fixture=json.loads((R/'native-wall-jump-v51-fixture.json').read_text())
    a,b=[bytes.fromhex(row['actor']) for row in fixture]
    actor=S['conker_native_actor_pool'];frame=0x80700000
    def bits(value):return int.from_bytes(struct.pack('>f',value),'big')
    def setup(index=0,mode=2,n=224):
        c=WallModel(raw);c.hi=7;c.lo=11;c.r[29]=frame-0x800;c.r[31]=0xFFFFFFFF
        c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
        c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1);c.put(0x8008FD8C,n,1)
        c.put(0x800D23B0,0x80420000,4);c.put(0x80420000,0x2000,4);c.put(0x80420010,n,4)
        p=actor+index*812
        for j,v in enumerate(a):c.put(p+j,v,1)
        c.put(p,1 if index<179 else 31,4);c.put(p+0x127,index,1);c.put(p+0x1CA,6,1)
        # The captured transition has already integrated X/Z, before floor snap.
        for j in range(3):c.put(p+0x2C+j*4,int.from_bytes(a[0x14+j*4:0x18+j*4],'big'),4)
        c.r[4]=p;c.run(S['native_wall_floor_capture'],0xFFFFFFFF,max_steps=5000)
        for o in (0x14,0x1C):c.put(p+o,int.from_bytes(b[o:o+4],'big'),4)
        return c,p
    def project(c,p,height=997):
        for o in range(0x180,0x1C8,4):c.put(p+o,int.from_bytes(b[o:o+4],'big'),4)
        c.put(frame+0xBC,bits(height),4);c.put(p+0x118,bits(20000),4)
    def check(c,p):
        c.r[4]=p;c.r[5]=frame;c.r[31]=0xFFFFFFFF
        c.run(S['native_wall_floor_check'],0xFFFFFFFF,max_steps=12000)
    for i in range(224):
        c,p=setup(i);project(c,p);check(c,p)
        assert c.get(frame+0xBC,4)==int.from_bytes(a[0x180:0x184],'big')
        assert c.get(p+0x14,4)==int.from_bytes(a[0x14:0x18],'big')
        assert c.get(p+0x1C,4)==int.from_bytes(b[0x1C:0x20],'big')
        assert bytes(c.get(p+j,1) for j in range(0x180,0x1C8))==a[0x180:0x1C8]
        assert c.get(p+0x18,4)==int.from_bytes(a[0x18:0x1C],'big')
        assert c.get(p+0x1CA,1)==6 and c.get(p+0x127,1)==i
    # A head-on step retains the prior position. Deny an unproven surface.
    c,p=setup();project(c,p);c.put(p+0x1C,int.from_bytes(a[0x1C:0x20],'big'),4)
    check(c,p)
    assert c.get(p+0x14,4)==int.from_bytes(a[0x14:0x18],'big')
    assert c.get(p+0x1C,4)==int.from_bytes(a[0x1C:0x20],'big')
    assert c.get(frame+0xBC,4)==int.from_bytes(a[0x180:0x184],'big')
    c,p=setup();project(c,p)
    saved_triangle=S['conker_native_wall_floor']+32+28+12
    # Replace the prior cached vertices with an invalid (degenerate) triangle.
    for i in range(5):c.put(saved_triangle+i*4,0,4)
    check(c,p)
    assert c.get(p+0x14,4)==int.from_bytes(a[0x14:0x18],'big')
    assert c.get(p+0x1C,4)==int.from_bytes(a[0x1C:0x20],'big')
    # The perpendicular case transposes X/Z and the valid floor vertices.
    c,p=setup();project(c,p)
    for i in range(3):
        vx,vy,vz=struct.unpack_from('>3h',a,0x18C+i*6)
        for j,value in enumerate((vz,vy,vx)):c.put(saved_triangle+i*6+j*2,value&65535,2)
    saved_position=S['conker_native_wall_floor']+32+12
    for address,offset in ((saved_position,0x1C),(saved_position+8,0x14)):
        c.put(address,int.from_bytes(a[offset:offset+4],'big'),4)
    c.put(p+0x14,int.from_bytes(b[0x1C:0x20],'big'),4)
    c.put(p+0x1C,int.from_bytes(b[0x14:0x18],'big'),4)
    check(c,p)
    assert c.get(p+0x14,4)==int.from_bytes(b[0x1C:0x20],'big')
    assert c.get(p+0x1C,4)==int.from_bytes(a[0x14:0x18],'big')
    # Repeated head-on steps receive one bounded, supported detour
    # for a bot. Replaying the same steps for P1 retains the normal guard.
    for slot, roster in ((0, 0),(33, 254),(223, 254)):
        c,p=setup(slot)
        resource=0x80420000
        c.put(S['conker_native_roster']+slot,roster,1)
        bank=S['conker_native_word_banks']
        c.put(bank+12,resource,4);c.put(bank+40+(6*224+slot)*4,4 if slot<223 else 5,4)
        c.put(S['conker_native_spawn_spacing']+16,1,4)
        ox,oy,oz=struct.unpack_from('>3f',a,0x14)
        for tick in range(1,15):
            project(c,p)
            c.put(p+0x14,int.from_bytes(b[0x14:0x18],'big'),4);c.put(p+0x1C,bits(oz),4)
            c.put(0x800BE9AC,tick,4);check(c,p)
            px,py,pz=(struct.unpack('>f',c.get(p+off,4).to_bytes(4,'big'))[0] for off in (0x14,0x18,0x1C))
            assert py==oy and c.get(frame+0xBC,4)==bits(oy)
            if slot and tick==14:
                assert 0<abs(px-ox)+abs(pz-oz)<=8,(slot,px,pz)
                assert px>2651 and pz!=oz
            else:
                assert px==ox and pz==oz
        assert c.get(S['conker_native_wall_slide']+24,4)==bool(slot)
    controls=[]
    for name,height,y,x in [('step',100,71,None),('jump',997,980,None),('fall',-20,71,None),
                            ('respawn',997,997,5000),('sentinel',20000,71,None)]:
        c,p=setup();project(c,p,height)
        c.put(p+0x18,bits(y),4)
        if name=='jump':c.put(S['conker_native_wall_floor']+32+12+4,bits(950),4)
        if x is not None:c.put(p+0x14,bits(x),4)
        before=[c.get(p+o,4) for o in (0x14,0x18,0x1C)];check(c,p)
        assert c.get(frame+0xBC,4)==bits(height)
        assert before==[c.get(p+o,4) for o in (0x14,0x18,0x1C)]
        controls.append(name)
    for mode,n in ((3,64),(2,16),(2,225)):   # 1.45: TANK (mode 1) is guarded now; mode 3 is not
        c,p=setup(mode=mode,n=n);project(c,p);check(c,p);assert c.get(frame+0xBC,4)==bits(997)
    # HEIST 1.18: the guard also runs in HEIST with 2..16 players (not with 1).
    for n,guarded in ((8,True),(16,True),(1,False)):
        c,p=setup(mode=0,n=n);project(c,p);check(c,p)
        assert (c.get(frame+0xBC,4)==int.from_bytes(a[0x180:0x184],'big'))==guarded,('heist small',n)
    class WrapperModel(WallModel):
        def simple(self,w):
            if w>>26==49:
                rs=w>>21&31;ft=w>>16&31;imm=w&65535;imm-=65536 if imm&32768 else 0
                self.fp[ft]=self.get((self.r[rs]+imm)&0xFFFFFFFF,4)
            else:super().simple(w)
    for y,old_y in ((330,300),(997,71)):
        c,p=setup();project(c,p);c.put(p+0x18,bits(y),4)
        c.put(S['conker_native_wall_floor']+32+12+4,bits(old_y),4)
        check(c,p)
        assert c.get(frame+0xBC,4)==int.from_bytes(a[0x180:0x184],'big')
        assert c.get(p+0x18,4)==bits(old_y if y-old_y>128 else y)
    for pc in (0x1504CB98,0x1504FE88,0x15050100):
        c,p=setup();project(c,p);c.__class__=WrapperModel;c.fp={}
        c.r=[0]+[0x12340000+i*64 for i in range(1,32)];c.r[16]=p;c.r[4]=p;c.r[29]=frame
        c.put(frame+0x190,0x11223344,4);before=c.r[:];hi,lo=c.hi,c.lo
        c.run(S[f'conker_roster64_site_{pc:08X}'],S[f'conker_roster64_end_{pc:08X}'],max_steps=20000)
        if pc==0x1504CB98:before[29]-=0x1C0
        elif pc==0x1504FE88:assert c.fp[10]==c.get(frame+0xBC,4)
        else:assert c.fp[16]==0x11223344 and c.fp[18]==c.get(p+0x14,4)
        assert c.r==before and (c.hi,c.lo)==(hi,lo),dict(pc=hex(pc),regs=[i for i in range(32) if c.r[i]!=before[i]])
    v12=verify_v12(raw,S,setup,project,check,bits,frame)
    return dict(result='PASSED',v12=v12,captured_floor_before=71.0859375,captured_roof=997,
        participant_cases=224,wall_normal_blocked=True,tangent_axes=['x','z'],bot_detour_slots=[33,223],floor_metadata_restored=True,
        controls_unchanged=controls,mode_capacity_guards=3,wrapper_register_cases=3,airborne_roof_cases=2,
        limitation='Compiled projection guard replay; temple entrance/interior require live verification. Root geometry defect not fully diagnosed.')


# v12: triangles captured live on 2026-11-23 at the temple wall (match probe).
RAMP=[(2492,71,-784),(2651,71,-701),(2492,147,-1169)]       # bots 7/22/39, rejected by v11 flatness
VERTICAL=[(2651,257,-701),(2651,71,-701),(2492,257,-784)]   # bot 63 standing at Y177 on this face
FROZEN=[(2651,71,-701),(2492,71,-784),(2492,257,-784)]      # v12 live: saved floor of frozen bots 47/79 at Y71
def _edge(ax,az,bx,bz,x,z):return (bx-ax)*(z-az)-(bz-az)*(x-ax)
def _plane(t,x,z):
    (x0,y0,z0),(x1,y1,z1),(x2,y2,z2)=t;a=_edge(x0,z0,x1,z1,x2,z2)
    return (_edge(x1,z1,x2,z2,x,z)*y0+_edge(x2,z2,x0,z0,x,z)*y1+_edge(x0,z0,x1,z1,x,z)*y2)/a
def verify_v12(raw,S,setup,project,check,bits,frame):
    def f(c,addr):return struct.unpack('>f',c.get(addr,4).to_bytes(4,'big'))[0]
    def put_tri(c,addr,tri):
        for i,(x,y,z) in enumerate(tri):
            for j,v in enumerate((x,y,z)):c.put(addr+i*6+j*2,v&65535,2)
    def saved(c,slot,x,z,tri):
        row=S['conker_native_wall_floor']+32+slot*100;y=_plane(tri,x,z)
        c.put(row+12,bits(x),4);c.put(row+16,bits(y),4);c.put(row+20,bits(z),4)
        c.put(row+28,bits(y),4);put_tri(c,row+40,tri);return y
    slide=S['conker_native_wall_slide'];vert=S['conker_native_wall_vertical']
    out={}
    # 1-2. Ramp floor (flat part and the 71..147 slope): the tangent axis now slides.
    for name,(ox,oz),(nx,nz),axis in (('ramp_flat',(2560,-752),(2562,-746),'x'),
                                     ('ramp_slope',(2496,-1100),(2488,-1098),'z')):
        c,p=setup();y=saved(c,0,ox,oz,RAMP);project(c,p)
        c.put(p+0x14,bits(nx),4);c.put(p+0x1C,bits(nz),4);c.put(p+0x18,bits(y),4)
        before=[c.get(slide+o,4) for o in (12,16)];check(c,p)
        after=[c.get(slide+o,4) for o in (12,16)]
        if axis=='x':assert after[0]==before[0]+1 and f(c,p+0x14)==nx and f(c,p+0x1C)==oz,(name,after,f(c,p+0x14),f(c,p+0x1C))
        else:assert after[1]==before[1]+1 and f(c,p+0x14)==ox and f(c,p+0x1C)==nz,(name,after,f(c,p+0x14),f(c,p+0x1C))
        assert c.get(frame+0xBC,4)==bits(y)
        out[name]=dict(old=(ox,round(y,2),oz),slide=axis)
    # 3. Head-on step down the slope edge for a bot: bounded detour after 14 ticks.
    slot=39;c,p=setup(slot);resource=0x80420000
    c.put(S['conker_native_roster']+slot,254,1);bank=S['conker_native_word_banks']
    c.put(bank+12,resource,4);c.put(bank+40+(6*224+slot)*4,4,4);c.put(S['conker_native_spawn_spacing']+16,1,4)
    ox,oz=2496,-1100;y=saved(c,slot,ox,oz,RAMP)
    for tick in range(1,15):
        project(c,p);c.put(p+0x14,bits(2488),4);c.put(p+0x1C,bits(oz),4);c.put(p+0x18,bits(y),4)
        c.put(0x800BE9AC,tick,4);check(c,p)
        px_,pz_=f(c,p+0x14),f(c,p+0x1C)
        if tick<14:assert (px_,pz_)==(ox,oz),(tick,px_,pz_)
    assert 0<abs(px_-ox)+abs(pz_-oz)<=8 and px_>2492,(px_,pz_)
    assert c.get(slide+24,4)==1 and c.get(slide+28,4)==slot
    out['ramp_detour']=dict(slot=slot,moved=(round(px_-ox,3),round(pz_-oz,3)))
    # 4. A vertical face selected as floor with a rising projection is rolled back.
    c,p=setup();y=saved(c,0,2560,-752,RAMP)
    c.put(p+0x14,bits(2562),4);c.put(p+0x1C,bits(-746),4);c.put(p+0x18,bits(y),4)
    put_tri(c,p+0x18C,VERTICAL);c.put(frame+0xBC,bits(120),4);c.put(p+0x118,bits(20000),4)
    check(c,p)
    assert c.get(frame+0xBC,4)==bits(y),'vertical rise not rejected'
    assert c.get(vert+12,4)==1 and c.get(vert+16,4)==1 and c.get(vert+20,4)==0
    assert [c.get(p+0x18C+k,2) for k in range(0,18,2)]==[v&65535 for t in RAMP for v in t]
    assert f(c,p+0x1C)==-752
    assert c.get(vert+32,4)==0,'ramp-saved actor must still be rolled back'
    out['vertical_rise']=dict(candidate=120,restored=round(y,2),triangle='VERTICAL')
    # 4b (v12b). Bots 47/79 froze at Y71 with the wall face as *saved* floor.
    # Keep their horizontal step, hold the floor height, do not restore the face.
    c,p=setup();row=S['conker_native_wall_floor']+32
    c.put(row+12,bits(2529.25),4);c.put(row+16,bits(71),4);c.put(row+20,bits(-764),4)
    c.put(row+28,bits(71),4);put_tri(c,row+40,FROZEN)
    c.put(p+0x14,bits(2531),4);c.put(p+0x1C,bits(-760),4);c.put(p+0x18,bits(71),4)
    put_tri(c,p+0x18C,FROZEN);c.put(frame+0xBC,bits(120),4)
    check(c,p)
    assert c.get(frame+0xBC,4)==bits(71),'floor rise on saved vertical face not held'
    assert f(c,p+0x14)==2531 and f(c,p+0x1C)==-760,('frozen bot not allowed to move',f(c,p+0x14),f(c,p+0x1C))
    assert c.get(vert+16,4)==1 and c.get(vert+32,4)==1
    out['vertical_saved_keeps_step']=dict(saved_triangle='FROZEN',candidate=120,held=71,moved_to=(2531,-760))
    # 4c (v12c). v12b live: bots 31/63/54/23 frozen in a line on the face's base
    # edge; the false-roof branch rejected every step into the wall. Slide along
    # the edge and step two units out, away from the wall; restore the saved floor.
    c,p=setup();row=S['conker_native_wall_floor']+32
    c.put(row+12,bits(2531.75),4);c.put(row+16,bits(71),4);c.put(row+20,bits(-763.25),4)
    c.put(row+28,bits(71),4);put_tri(c,row+40,FROZEN)
    project(c,p,257)
    c.put(p+0x14,bits(2531.75),4);c.put(p+0x1C,bits(-759.25),4);c.put(p+0x18,bits(71),4)
    check(c,p)
    assert c.get(frame+0xBC,4)==bits(71),'roof floor not restored'
    assert f(c,p+0x18)==71
    assert (f(c,p+0x14),f(c,p+0x1C))==(2534.0,-763.75),('edge step',f(c,p+0x14),f(c,p+0x1C))
    assert c.get(vert+36,4)==1 and c.get(vert+40,4)==0,'edge step not counted'
    assert [c.get(p+0x18C+k,2) for k in range(0,18,2)]==[v&65535 for t in FROZEN for v in t]
    assert c.get(vert+32,4)==0 and c.get(slide+24,4)==0
    out['vertical_edge_step']=dict(saved_triangle='FROZEN',roof=257,old=(2531.75,-763.25),into=(0,4),moved_to=(2534.0,-763.75))
    # 4d. Same saved face, step purely along the edge: tangent kept, no push.
    c,p=setup();row=S['conker_native_wall_floor']+32
    c.put(row+12,bits(2531.75),4);c.put(row+16,bits(71),4);c.put(row+20,bits(-763.25),4)
    c.put(row+28,bits(71),4);put_tri(c,row+40,FROZEN)
    project(c,p,257)
    c.put(p+0x14,bits(2531.75+15.9),4);c.put(p+0x1C,bits(-763.25+8.3),4);c.put(p+0x18,bits(71),4)
    check(c,p)
    ex_,ez_=f(c,p+0x14)-2531.75,f(c,p+0x1C)+763.25
    assert (ex_,ez_)==(15.75,8.25),('edge tangent',ex_,ez_)
    assert c.get(vert+36,4)==1
    out['vertical_edge_tangent']=dict(moved=(round(ex_,3),round(ez_,3)))
    # v13e: a grounded step past the arena edge (no floor / >800 lower) is a wall.
    FLAT=[(1514,0,1524),(1135,0,1145),(1136,0,1524)]
    void=S['conker_native_wall_void']
    for name,cand,old_y,blocked,md in (('void_step',-32000,0,True,2),('void_deep_drop',-900,0,True,2),
                                    ('ledge_drop_allowed',-500,0,False,2),('jump_into_void_blocked',-32000,300,True,2),
                                    ('war_deep_drop_allowed',-1542,0,False,9),('war_void_step_blocked',-32000,0,True,10),
                                    ('heist_deep_drop_allowed',-1542,0,False,0),('heist_void_step_blocked',-32000,0,True,0),
                                    ('heist_jump_into_void_blocked',-32000,300,True,0)):
        c,p=setup(mode=md);row=S['conker_native_wall_floor']+32
        c.put(row+12,bits(1400),4);c.put(row+16,bits(old_y),4);c.put(row+20,bits(1518),4)
        c.put(row+28,bits(0),4);put_tri(c,row+40,FLAT)
        c.put(p+0x14,bits(1401),4);c.put(p+0x1C,bits(1536),4);c.put(p+0x18,bits(old_y),4)
        put_tri(c,p+0x18C,FLAT);c.put(frame+0xBC,bits(cand),4)
        check(c,p)
        moved=(f(c,p+0x14),f(c,p+0x1C))
        if blocked:
            assert moved==(1400,1518) and c.get(frame+0xBC,4)==bits(0) and c.get(void+12,4)==1,(name,moved)
            assert f(c,p+0x18)==old_y,(name,'vertical motion must stay')
        else:
            assert moved==(1401,1536) and c.get(void+12,4)==0,(name,moved)
        out[name]='blocked' if blocked else 'unchanged'
    # HEIST 1.19: void rescue. The floor vanishes under an actor that did not
    # move (hole edges); it goes back to its safe spot 48..96 units behind.
    rescue=S['conker_native_void_rescue']
    def frames(md,steps):
        c,p=setup(mode=md);row=S['conker_native_wall_floor']+32
        for rx,ax,cand in steps:
            c.put(row+12,bits(rx),4);c.put(row+16,bits(0),4);c.put(row+20,bits(1518),4)
            c.put(row+28,bits(0),4);put_tri(c,row+40,FLAT)
            c.put(p+0x14,bits(ax),4);c.put(p+0x1C,bits(1518),4);c.put(p+0x18,bits(0),4)
            put_tri(c,p+0x18C,FLAT);c.put(frame+0xBC,bits(cand),4)
            check(c,p)
        return c,p
    path=[(1300,1301,0),(1360,1361,0),(1400,1400,-32000)]
    c,p=frames(0,path)
    assert f(c,p+0x14)==1300 and f(c,p+0x18)==0 and c.get(frame+0xBC,4)==bits(0),('heist rescue',f(c,p+0x14))
    assert c.get(rescue+12,4)==1 and c.get(rescue+8,4)==1,(c.get(rescue+12,4),c.get(rescue+8,4))
    out['heist_void_rescue']=dict(back_to=f(c,p+0x14))
    c,p=frames(9,path)
    assert f(c,p+0x14)==1400 and c.get(rescue+12,4)==0,'war unchanged'
    c,p=frames(0,[(1300,1301,0),(1360,1361,0),(1400,1900,-32000)])
    assert f(c,p+0x14)!=1300 and c.get(rescue+12,4)==0 and c.get(rescue+28,4)==1,'far from safe spot: refused'
    out['heist_void_rescue_controls']='war unchanged, far refused'
    # 5-7. Controls: ramp rise, vertical face while falling, oversize triangle.
    for name,tri,cand in (('ramp_rise',RAMP,72),('vertical_falling',VERTICAL,60),
                          ('oversize',[(0,71,0),(9000,71,0),(0,300,0)],120)):
        c,p=setup();y=saved(c,0,2560,-752,RAMP)
        c.put(p+0x14,bits(2562),4);c.put(p+0x1C,bits(-746),4);c.put(p+0x18,bits(y),4)
        put_tri(c,p+0x18C,tri);c.put(frame+0xBC,bits(cand),4)
        check(c,p)
        assert c.get(frame+0xBC,4)==bits(cand),name
        assert f(c,p+0x14)==2562 and f(c,p+0x1C)==-746,name
        assert c.get(vert+12,4)==0,name
        out[name]='unchanged'
    return out
