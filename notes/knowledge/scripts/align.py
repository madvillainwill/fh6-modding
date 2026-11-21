import sys,struct,zipfile,collections
sys.path.insert(0,'tools'); import game_path
p=game_path.media('UI.zip'); z=zipfile.ZipFile(p); f=open(p,'rb')
c=collections.Counter(); ex=collections.Counter(); meth=collections.Counter()
for i in z.infolist():
    f.seek(i.header_offset); h=f.read(30)
    n,e=struct.unpack('<HH',h[26:30]); extra=f.read(n+e)[n:]
    off=i.header_offset+30+n+e
    c[off%4096==0]+=1; meth[i.compress_type]+=1
    j=0
    while j+4<=len(extra):
        hid,ln=struct.unpack('<HH',extra[j:j+4]); ex[hex(hid)]+=1; j+=4+ln
print('entries',len(z.infolist()),'data on 4096 boundary',dict(c),'local extra ids',dict(ex),'methods',dict(meth))
