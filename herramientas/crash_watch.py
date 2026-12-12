"""Wait for a new crash.log in the version folder, then dump RAM+mod of the still-open process.
Usage: VERSION_DIR OUT.bin [max_seconds]"""
import sys,os,time,subprocess
d=sys.argv[1];log=os.path.join(d,'native-test','crash.log');t0=os.path.getmtime(log) if os.path.exists(log) else 0
start=time.time();lim=float(sys.argv[3]) if len(sys.argv)>3 else 3600
while time.time()-start<lim:
    if os.path.exists(log) and os.path.getmtime(log)!=t0:
        out=subprocess.run(['powershell','-NoProfile','-Command',"(Get-Process ConkerRecomp).Id"],capture_output=True,text=True).stdout.split()
        print('cierre detectado, pid',out,flush=True)
        if out:
            subprocess.run([sys.executable,'-X','utf8',os.path.join(os.path.dirname(__file__),'dump_any.py'),d,out[0],sys.argv[2]])
        print(open(log).read());break
    time.sleep(0.2)
