# usage: needs.py OBJDUMP OURDIR UTDIR : symbol versions each of our libraries needs that Ubuntu Touch's do not define
import subprocess,sys,re,os
od,our,ut=sys.argv[1:]
def dump(f): return subprocess.run([od,'-p',f],capture_output=True,text=True).stdout
defs={}
for f in os.listdir(ut):
    t=dump(f'{ut}/{f}'); m=re.search(r'Version definitions:\n(.*?)(\n\n|$)',t,re.S)
    defs[f]=set(re.findall(r'^\d+ 0x\S+ 0x\S+ (\S+)',m[1],re.M)) if m else set()
for r,_,fs in os.walk(our):
    for f in sorted(fs):
        t=dump(f'{r}/{f}'); m=re.search(r'Version References:\n(.*?)(\n\n|$)',t,re.S); bad=[]
        for lib,body in re.findall(r'required from (\S+):\n((?:\s+0x.*\n?)*)',m[1] if m else ''):
            for v in re.findall(r'(\S+)$',body,re.M):
                if lib in defs and v not in defs[lib]: bad.append(f'{lib}:{v}')
        print(f, os.path.getsize(f'{r}/{f}')>>10,'KB','OK' if not bad else 'MISSING '+' '.join(bad))
