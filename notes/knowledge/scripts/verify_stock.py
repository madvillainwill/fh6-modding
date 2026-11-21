import sys,os,zipfile,collections
sys.path.insert(0,'tools'); import game_path
z=zipfile.ZipFile(game_path.media('UI.zip'))
names={n.lower():n for n in z.namelist()}
diff=same=missing=0
for d,_,fs in os.walk('work/stock/UI'):
    for f in fs:
        rel='/'.join(os.path.relpath(os.path.join(d,f),'work/stock/UI').split(os.sep))
        n=names.get(rel.lower())
        if not n: missing+=1; continue
        if z.read(n)==open(os.path.join(d,f),'rb').read(): same+=1
        else: diff+=1; print('DIFF',rel)
print('same',same,'diff',diff,'missing',missing,'zip entries',len(z.namelist()))
print(collections.Counter(os.path.splitext(n)[1].lower() for n in z.namelist()))
