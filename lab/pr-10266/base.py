"""Rebuild every object depending on the two engine files changed since eb6613f."""
from pathlib import Path
import re,subprocess,sys
W=Path(sys.argv[1])
PR=Path(sys.argv[2])
B=W/'q4'
P=B/'base'
P.mkdir(exist_ok=True)
def run(*args,cwd=PR):
    return subprocess.check_output(args,cwd=cwd)
head='423943b60bfdeb528a0eed41f30a4675ba96dafd'
base='eb6613fa60b2cf8ce565bd240950988ff67baf22'
files=['engine/include/strata/core/conversation_cache.hpp','engine/src/core/conversation_cache_test.cpp','engine/src/program/generate.cpp','terminal/serve/test_monitor.py']
assert run('git','diff','--name-only',base,head).decode().splitlines()==files
assert run('git','rev-parse','HEAD',cwd=W/'src').decode().strip()==head
for file in (files[0],files[2]):
    to=P/('generate.cpp' if file==files[2] else 'strata/core/conversation_cache.hpp')
    to.parent.mkdir(parents=True,exist_ok=True)
    to.write_bytes(run('git','show',base+':'+file))
deps=[]
for ln in run('ninja','-t','deps',cwd=B).decode().splitlines():
    if ': #deps' in ln: obj=ln.split(': #deps')[0]
    if ln.strip().endswith('conversation_cache.hpp'): deps.append(obj.replace('/','\\'))
assert len(deps)==4 and len(set(deps))==4
cmd=run('ninja','-t','commands','strata',cwd=B).decode().splitlines()
lib,=[x for x in cmd if '/out:strata_engine.lib ' in x]
link=cmd[-1]
steps=[]
for obj in deps:
    cl,=[x for x in cmd if '/Fo'+obj in x]
    new='base\\'+obj.split('\\')[-1]
    cl=cl.replace('/nologo','/nologo /Ibase /I'+str(W/'src/engine/src/program')).replace('/showIncludes','').replace(obj,new)
    cl=cl.replace(str(W/'src'/files[2]),r'base\generate.cpp')
    cl=re.sub(r'/Fd\S+ ',r'/Fdbase\\compile.pdb ',cl)
    steps.append(cl)
    assert obj in lib or obj in link
    lib=lib.replace(obj,new)
    link=link.replace(obj,new)
steps.append(lib.replace('/out:strata_engine.lib','/out:base\\strata_engine.lib'))
steps.append(link.replace('strata_engine.lib','base\\strata_engine.lib').replace('--intdir=CMakeFiles\\strata.dir','--intdir=base').replace('/out:strata.exe','/out:base\\strata.exe').replace('implib:strata.lib','implib:base\\strata.lib').replace('pdb:strata.pdb','pdb:base\\strata.pdb'))
assert all(len(s)<8100 for s in steps)
(P/'compile.cmd').write_text('@echo off\n'+'\nif errorlevel 1 exit /b 1\n'.join(steps)+'\n',encoding='ascii')
print(deps)
