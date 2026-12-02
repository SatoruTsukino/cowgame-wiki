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
def sparkle(inner=0.13, n=4):
    # flat four-point sparkle filling a unit box: points on the two long axes (Y, Z), thin along X
    pts=[]
    for i in range(2*n):
        ang=i*3.141592653589793/n; r=0.5 if i%2==0 else inner*2**0.5
        pts.append((r*__import__('math').cos(ang), r*__import__('math').sin(ang)))
    v=[]; f=[]
    for x in (-0.5,0.5):
        v.append([x,0,0]); v+=[[x,py,pz] for py,pz in pts]
    m=len(pts)
    for i in range(m):
        j=(i+1)%m
        f+=[0,1+j,1+i]                                  # face at -X
        f+=[m+1,m+2+i,m+2+j]                            # face at +X
        a,b,c,d=1+i,1+j,m+2+i,m+2+j                     # side quad
        f+=[a,b,d,a,d,c]
    return {'v':[c for p in v for c in p],'f':f}
# Windmill at Dusk's Evening Star is a flat union; its scanned hull reads as a diamond, so draw the sparkle
for k in list(UN):
    if k.startswith('WindmillAtDuskEveningStar|'): UN[k]=sparkle()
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
# ---- textures -> atlas pages (256px tiles, 16x16 per 4096px page; dedupe identical) ----
S=256; PER=16; tex={}; uniq={}; order=[]
for f in sorted(glob.glob(D+'wikitex256/*.rgba')):
    b=open(f,'rb').read(); h=hashlib.md5(b).hexdigest()
    if h not in uniq: uniq[h]=len(uniq); order.append(b)
    tex['rbxassetid://'+os.path.basename(f)[:-5]]=uniq[h]
n=len(order); pages=[]
for p in range((n+PER*PER-1)//(PER*PER)):
    chunk=order[p*PER*PER:(p+1)*PER*PER]
    rows=(len(chunk)+PER-1)//PER
    im=Image.new('RGBA',(PER*S,PER*S),(0,0,0,0))
    for k,b in enumerate(chunk): im.paste(Image.frombytes('RGBA',(S,S),b),((k%PER)*S,(k//PER)*S))
    name='atlas%d.webp'%p; im.save(OUT+name,'WEBP',quality=85,method=6); pages.append(name)
cols,rows=PER,PER
print('textures',len(tex),'unique',n,'pages',pages,[os.path.getsize(OUT+p) for p in pages])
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
        e.append([[d[0],tex.get(d[1],-1),d[2],d[3],d[4],d[5],(d[6] if len(d)>6 else 1)] for d in dec] if dec else 0)
        e.append(tex.get(mtex,-1) if mtex else -1)
        rows_.append(e)
    coats[cid]=rows_
# Windmill at Dusk: its art is merged union geometry the client can't export, so the painted faces are
# recreated from an in-game recording (windmill_paint.py) and applied to the torso; the two scanned
# art unions they replace are dropped.
extra={'wm-right':['windmill-art.webp',0,0,1,512/1536],'wm-left':['windmill-art.webp',0,512/1536,1,512/1536],
       'wm-back':['windmill-art.webp',0,1024/1536,0.5,448/1536]}
TORSO='rbxassetid://101400836507146'
for key in [k for k in coats if k=='WindmillAtDusk' or k.startswith('mod:') and k.endswith(':WindmillAtDusk')]:
    rows_=[]
    for e in coats[key]:
        shape,size,cf,mt,ms,mid=G[e[0]]
        if isinstance(mid,str) and (mid.startswith('union:WindmillAtDuskSky') or mid.startswith('union:WindmillAtDuskPanorama')): continue
        if shape=='MeshPart' and mid==TORSO:
            e=list(e); e[4]=[['Right','wm-right','ffffff',0,0,0,5],['Left','wm-left','ffffff',0,0,0,5],['Back','wm-back','ffffff',0,0,0,5]]
        rows_.append(e)
    coats[key]=rows_
json.dump({'geo':G,'coats':coats,'mesh':index,'atlas':{'cols':cols,'rows':rows,'tile':S,'pages':pages,'extra':extra}},open(OUT+'coats.json','w'),separators=(',',':'))
print('coats.json',os.path.getsize(OUT+'coats.json'))
