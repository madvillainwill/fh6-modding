import os,sys,xml.etree.ElementTree as ET
root=sys.argv[1]; bad=[]
n=0
for d,_,fs in os.walk(root):
    for f in fs:
        if f.endswith(('.xaml','.xml')):
            p=os.path.join(d,f); n+=1
            try: ET.parse(p)
            except Exception as e: bad.append((os.path.relpath(p,root),str(e)))
print(n,len(bad))
for b in bad: print(b)
