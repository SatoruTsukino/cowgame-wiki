# voxel occupancy from live ray crossings -> smoothed surface mesh (union parts)
import json,numpy as np
U=json.load(open('dumps/wiki_unions2.json'))
print('errors',U['Errors'])
out={}
for u in U['Unions']:
    sx,sy,sz=u['size']; ny,nz=u['ny'],u['nz']; step=sy/ny
    nx=max(2,int(np.ceil(sx/step)))
    xc=(np.arange(nx)+.5)/nx*sx-sx/2
    occ=np.zeros((nx,ny,nz),bool)
    for idx,(f,b) in enumerate(u['rays']):
        j,k=divmod(idx,nz)
        cr=sorted(f+b); m=[]
        for c in cr:
            if not m or abs(c-m[-1])>0.01: m.append(c)
        for a in range(0,len(m)-1,2):
            occ[(xc>=m[a])&(xc<=m[a+1]),j,k]=True
    # surface quads between filled and empty voxels
    P=np.pad(occ,1); verts={}; V=[]; F=[]
    def vid(p):
        if p not in verts: verts[p]=len(V); V.append(p)
        return verts[p]
    dirs=[((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),
          ((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),
          ((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)])]
    filled=np.argwhere(occ)
    for (i,j,k) in filled:
        for (d,quad) in dirs:
            if not P[i+1+d[0],j+1+d[1],k+1+d[2]]:
                q=[vid((i+a,j+b,k+c)) for a,b,c in quad]
                F.append([q[0],q[1],q[2]]); F.append([q[0],q[2],q[3]])
    V=np.array(V,float); F=np.array(F)
    # Laplacian smoothing over the surface graph
    nb=[set() for _ in V]
    for a,b,c in F: nb[a]|={b,c}; nb[b]|={a,c}; nb[c]|={a,b}
    for _ in range(4):
        V=np.array([V[list(n)].mean(0)*.6+V[i]*.4 if n else V[i] for i,n in enumerate(nb)])
    pos=np.stack([V[:,0]/nx*sx-sx/2, V[:,1]/ny*sy-sy/2, V[:,2]/nz*sz-sz/2],1)
    key='%s|%.3f,%.3f,%.3f'%(u['name'],sx,sy,sz)
    out[key]={'v':(pos/np.array([sx,sy,sz])).round(4).ravel().tolist(),'f':F.ravel().tolist()}
    print(key,'voxels',int(occ.sum()),'/',occ.size,'verts',len(V),'tris',len(F))
json.dump(out,open('unions.json','w'))
