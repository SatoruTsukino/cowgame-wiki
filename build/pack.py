import json,os,struct,math,glob,hashlib
import numpy as np
from PIL import Image
D='dumps/'
OUT='site/'
geo=json.load(open('geo.json'))
# merge accessory + coat-mod captures (geo3) into the same part table
g3=json.load(open('geo3.json'))
off_=len(geo['Geo']); geo['Geo']+=g3['Geo']
for k,parts in g3['Coats'].items():
    geo['Coats'][k]=[[p[0]+off_]+p[1:] for p in parts]
geo['Textures']=sorted(set(geo['Textures'])|set(g3['Textures']))
# ---- meshes -> binary ----
meshes={}
for f in glob.glob(D+'wikimesh/*.json'):
    m=json.load(open(f)); meshes[m['id']]=m
# union parts: convex hulls rebuilt from a live raycast scan (unions expose no mesh data)
UN=json.load(open('unions.json'))
for k,u in UN.items():
    meshes['union:'+k]={'id':'union:'+k,'v':u['v'],'u':[],'f':[x for i in u['f'] for x in (i,-1)]}
index={}; chunks=[]; off=0
def add(b):
    global off
    o=off; chunks.append(b); off+=len(b)
    pad=(4-len(b)%4)%4
    if pad: chunks.append(b'\0'*pad); off+=pad
    return o
tot_v=0
for mid,m in meshes.items():
    P=np.array(m['v'],dtype=np.float32).reshape(-1,3); U=np.array(m['u'],dtype=np.float32).reshape(-1,2) if m['u'] else np.zeros((0,2),np.float32)
    F=np.array(m['f'],dtype=np.int64).reshape(-1,2)  # (v,uv) per corner
    keys={}; pos=[]; uv=[]; idx=[]
    for v,u in F:
        k=(int(v),int(u))
        if k not in keys:
            keys[k]=len(pos); pos.append(P[v]); uv.append(U[u] if u>=0 and len(U) else (0,0))
        idx.append(keys[k])
    pos=np.array(pos,np.float32); uv=np.array(uv,np.float32)
    lo,hi=pos.min(0),pos.max(0); c=(lo+hi)/2; sz=np.maximum(hi-lo,1e-4)
    pos=pos/sz  # scale by MeshSize; keep the mesh origin offset (Roblox does not recenter)
    idx=np.array(idx,np.uint32 if len(pos)>65535 else np.uint16)
    index[mid]={'p':add(pos.tobytes()),'n':len(pos),'u':add(uv.tobytes()),'i':add(idx.tobytes()),'c':len(idx),'w':4 if idx.dtype==np.uint32 else 2}
    tot_v+=len(pos)
open(OUT+'meshes.bin','wb').write(b''.join(chunks))
print('meshes',len(index),'verts',tot_v,'bytes',off)
# ---- textures -> atlas (dedupe identical) ----
S=128; tex={}; uniq={}
for f in glob.glob(D+'wikitex/*.rgba'):
    b=open(f,'rb').read(); h=hashlib.md5(b).hexdigest()
    num=os.path.basename(f)[:-5]
    if h not in uniq: uniq[h]=len(uniq)
    tex['rbxassetid://'+num]=uniq[h]
n=len(uniq); cols=math.ceil(math.sqrt(n)); rows=math.ceil(n/cols)
atlas=Image.new('RGBA',(cols*S,rows*S),(0,0,0,0))
byh={}
for f in glob.glob(D+'wikitex/*.rgba'):
    b=open(f,'rb').read(); h=hashlib.md5(b).hexdigest()
    if h in byh: continue
    byh[h]=1; i=uniq[h]
    atlas.paste(Image.frombytes('RGBA',(S,S),b),((i%cols)*S,(i//cols)*S))
atlas.save(OUT+'atlas.webp','WEBP',quality=82,method=6)
print('textures',len(tex),'unique',n,'atlas',atlas.size,os.path.getsize(OUT+'atlas.webp'))
# ---- coats ----
def short(c): return c
G=[]
for g in geo['Geo']:
    name,shape,size,cf,mt,ms,mid=g
    if shape=='UnionOperation':
        k='%s|%.3f,%.3f,%.3f'%(name,size[0],size[1],size[2])
        if k in UN: shape,mid='MeshPart','union:'+k
    G.append([shape,size,cf,mt,ms if ms else 0,mid])
coats={}
texlist=sorted(set(tex)); 
for cid,parts in list(geo['Coats'].items())+[('__base',geo['Base'])]:
    rows_=[]
    for p in parts:
        e=[p[0]-1,p[1],p[2],p[3]]
        dec=p[4] if len(p)>4 and isinstance(p[4],list) else None
        mtex=p[5] if len(p)>5 else None
        e.append([[d[0],tex.get(d[1],-1),d[2],d[3],d[4],d[5]] for d in dec] if dec else 0)
        e.append(tex.get(mtex,-1) if mtex else -1)
        rows_.append(e)
    coats[cid]=rows_
json.dump({'geo':G,'coats':coats,'mesh':index,'atlas':{'cols':cols,'rows':rows,'tile':S}},open(OUT+'coats.json','w'),separators=(',',':'))
print('coats.json',os.path.getsize(OUT+'coats.json'))
