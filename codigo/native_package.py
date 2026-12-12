"""Make experimental packages opt-in, including on first discovery by the runtime."""
import json,zipfile,os
from pathlib import Path

def make_opt_in(path):
    path=Path(path)
    temporary=path.with_suffix('.pending.nrm')
    with zipfile.ZipFile(path) as source,zipfile.ZipFile(temporary,'w') as dest:
        for info in source.infolist():
            data=source.read(info.filename)
            if info.filename=='mod.json':
                manifest=json.loads(data)
                manifest['enabled_by_default']=False
                data=(json.dumps(manifest,indent=2)+'\n').encode()
            dest.writestr(info,data)
    with zipfile.ZipFile(temporary) as check:
        assert check.testzip() is None
        assert json.loads(check.read('mod.json'))['enabled_by_default'] is False
    os.replace(temporary,path)

if __name__=='__main__':
    import sys
    for package in sys.argv[1:]:make_opt_in(package)
