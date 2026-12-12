import sys,struct,time,collections,subprocess
sys.path.insert(0,r"<carpeta-del-proyecto>\experimental-war224-v59\prueba-v12")
import capturar_prueba_v12 as cap
pid=int(subprocess.run(['powershell','-NoProfile','-Command','(Get-Process ConkerRecomp).Id'],capture_output=True,text=True).stdout.split()[0])
src=cap.LiveSource(pid,cap.ROOT/'native-test'/'ConkerRecomp.exe');assert src.locate()
m=src.read(cap.MOD_REGION,cap.MOD_SIZE);pool=cap.Layout(m,True).pool
def blkinfo(p):
    h=p-12
    if not 0x80000000<=h<0x80800000:return None
    st=struct.unpack_from('>I',src.read((h+8)&0x7FFFFF,4))[0];return st>>24,st&0xFFFFFF
prev={};events=collections.Counter();pending=[];t0=time.time();ex=collections.defaultdict(list);n=0;kinds=collections.Counter()
while time.time()-t0<float(sys.argv[1] if len(sys.argv)>1 else 60):
    blk=src.read(cap.MOD_REGION+pool,224*812);n+=1
    for i in range(224):
        a=blk[i*812:(i+1)*812];k=struct.unpack_from('>I',a,0)[0]
        cur=(k,struct.unpack_from('>I',a,0x28C)[0],struct.unpack_from('>I',a,0x290)[0],a[0x2C9],a[4])
        p=prev.get(i)
        if p:
            if p[0]!=cur[0]:kinds[(p[0],cur[0])]+=1
            for j,(old,new) in enumerate(((p[1],cur[1]),(p[2],cur[2]))):
                if old and old!=new:pending.append((time.time(),i,old,p[0],cur[0],j,new,p[3],cur[3],p[4],cur[4]))
        prev[i]=cur
    now=time.time();keep=[]
    for e in pending:
        if now-e[0]>0.6:
            bi=blkinfo(e[2]);f=bi[0] if bi else None
            tag=('fuga' if f==1 else 'liberado' if f==0 else 'estado:%s'%f)
            key=(tag,'tipo %d->%d'%(e[3],e[4]),'nuevo=0' if e[6]==0 else 'nuevo=ptr','modelo %d->%d'%(e[9],e[10]))
            events[key]+=1
            if len(ex[key])<2:ex[key].append((e[1],hex(e[2]),bi,'campo',e[5],'mallas',e[7],e[8]))
        else:keep.append(e)
    pending=keep;time.sleep(0.02)
r32=lambda a:struct.unpack('>I',src.read(a&0x7FFFFF,4))[0]
print('lecturas',n,'frame',r32(0x800BE9AC))
print('cambios de tipo',kinds.most_common(8))
for k,v in events.most_common(14):print(k,v,ex[k])
