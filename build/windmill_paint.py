# Recreate the Windmill at Dusk body art from the user's in-game recording: perspective-correct each
# visible torso face into a flat texture. Corner points are in the 2000-wide preview coords (x1.03 = source px).
import numpy as np
from PIL import Image
R='recordings/'
def coeffs(dst, src):
    A=[];B=[]
    for (x,y),(X,Y) in zip(dst,src):
        A.append([x,y,1,0,0,0,-X*x,-X*y]); B.append(X)
        A.append([0,0,0,x,y,1,-Y*x,-Y*y]); B.append(Y)
    return np.linalg.solve(np.array(A,float),np.array(B,float)).tolist()
def rect(frame, quad, size, inset=0.012):
    im=Image.open(R+frame).convert('RGB'); k=im.width/2000
    q=[(x*k,y*k) for x,y in quad]
    W,H=size; ix,iy=W*inset,H*inset
    dst=[(-ix,-iy),(W+ix,-iy),(W+ix,H+iy),(-ix,H+iy)]
    return im.transform((W,H),Image.PERSPECTIVE,coeffs(dst,q),Image.BICUBIC)
right=rect('f16.png',[(400,430),(1490,412),(1525,1025),(368,935)],(1024,512))
left =rect('f7.png', [(500,385),(1505,440),(1535,912),(520,1035)],(1024,512))
back =rect('f10.png',[(1015,330),(1535,385),(1605,960),(1030,1005)],(512,448))
right.save('paint_right.png'); left.save('paint_left.png'); back.save('paint_back.png')
sheet=Image.new('RGB',(1024,1024+448),(0,0,0)); sheet.paste(right,(0,0)); sheet.paste(left,(0,512)); sheet.paste(back,(0,1024))
sheet.resize((512,736)).save('paint_check.png')

# remove the mouse cursor / tail: fill each row of a box by blending the pixels just outside it
def fill_rows(im, x0, y0, x1, y1, left_only=False):
    a=np.asarray(im).astype(float).copy()
    for y in range(max(0,y0), min(a.shape[0],y1)):
        L=a[y,max(0,x0-3)]; Rr=L if left_only else a[y,min(a.shape[1]-1,x1+3)]
        for x in range(max(0,x0), min(a.shape[1],x1)):
            t=(x-x0)/max(1,(x1-x0)); a[y,x]=L*(1-t)+Rr*t
    return Image.fromarray(a.astype(np.uint8))
right=fill_rows(right, 975, 235, 1024, 325, True)
back =fill_rows(back, 405, 255, 450, 320)
back =fill_rows(back, 240, 0, 375, 448)
right.save('paint_right.png'); left.save('paint_left.png'); back.save('paint_back.png')
sheet=Image.new('RGB',(1024,1024+448),(0,0,0)); sheet.paste(right,(0,0)); sheet.paste(left,(0,512)); sheet.paste(back,(0,1024))
sheet.resize((512,736)).save('paint_check.png')

# left side: frontal frame (f8) as the base; its cursor patch is replaced from an angled frame (f6)
# where that spot is uncovered, after mapping both into the same face texture space
left=rect('f8.png', [(415,372),(1530,402),(1585,945),(365,985)],(1024,512))
alt =rect('f6.png', [(790,405),(1400,455),(1420,830),(840,1100)],(1024,512))
a=np.asarray(left).astype(float); b=np.asarray(alt).astype(float)
sub=a[150:450,850:1024]
white=sub.min(axis=2)>225
ys,xs=np.nonzero(white)
y0,y1,x0,x1=ys.min()+150-8,ys.max()+150+9,xs.min()+850-8,xs.max()+850+9
print('cursor box',x0,y0,x1,y1)
# match the angled frame's brightness to the frontal one around the patch, then feather it in
ring=np.zeros(a.shape[:2],bool); ring[y0-10:y1+10,x0-10:x1+10]=True; ring[y0:y1,x0:x1]=False
gain=(a[ring].mean(0)+1)/(b[ring].mean(0)+1)
m=np.zeros(a.shape[:2]); m[y0:y1,x0:x1]=1
from scipy import ndimage
m=ndimage.gaussian_filter(m,3)[...,None]
out=a*(1-m)+np.clip(b*gain,0,255)*m
left=Image.fromarray(out.astype(np.uint8)); left.save('paint_left.png'); alt.save('paint_left_alt.png')
# back: straight-on frame (f11), tail columns filled from both sides
back=rect('f11.png', [(650,400),(1424,396),(1436,1070),(612,1070)],(512,448))
back=fill_rows(back, 222, 0, 296, 448)
back.save('paint_back.png')
sheet=Image.new('RGB',(1024,1024+448),(0,0,0)); sheet.paste(right,(0,0)); sheet.paste(left,(0,512)); sheet.paste(back,(0,1024))
sheet.resize((512,736)).save('paint_check.png')

# trim the rounded-edge shading at the side faces' far ends by extending the last clean column
def extend_edge(im, x_from):
    a=np.asarray(im).copy(); a[:,x_from:]=a[:,x_from-1:x_from]; return Image.fromarray(a)
right=extend_edge(right, 1006); right.save('paint_right.png')
# pack the three faces into one texture page for the site (sides 1024x512, back 512x448)
page=Image.new('RGBA',(1024,1536),(0,0,0,0))
page.paste(right,(0,0)); page.paste(left,(0,512)); page.paste(back,(0,1024))
page.save('site/windmill-art.webp','WEBP',quality=88)
print('page',page.size)
