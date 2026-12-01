# world map image: colour scan + hillshade from heights + outlines where height jumps (buildings, cliffs)
import json,sys,numpy as np
from PIL import Image,ImageFilter
binf,jsf,out,hscale=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4])
m=json.load(open(jsf)); W,H,step=m['W'],m['H'],m['Step']
a=np.frombuffer(open(binf,'rb').read(),np.uint8).reshape(H,W,5)
rgb=a[:,:,:3].astype(float); y=a[:,:,3:5].copy().view('<i2')[:,:,0].astype(float)/hscale
up=int(sys.argv[5]) if len(sys.argv)>5 else 1
gy,gx=np.gradient(y,step)
L=np.array([-1,-1,1.4]);L/=np.linalg.norm(L)
nz=1/np.sqrt(gx**2+gy**2+1); shade=(-gx*L[0]-gy*L[1]+L[2])*nz
shade=np.clip(0.75+0.45*(shade-shade.mean()),0.55,1.25)
img=rgb*shade[:,:,None]
edge=np.maximum(np.abs(np.diff(y,axis=0,prepend=y[:1])),np.abs(np.diff(y,axis=1,prepend=y[:,:1])))
img[edge>2.5]*=0.55
im=Image.fromarray(np.clip(img,0,255).astype(np.uint8),'RGB')
if up>1: im=im.resize((W*up,H*up),Image.NEAREST).filter(ImageFilter.SMOOTH)
im.save(out,'WEBP',quality=88); print(im.size)
