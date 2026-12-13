#!/usr/bin/env python3
"""Endless Emerald: measures flicker in a film of emu_run.py taken while walking (film PREFIX 60 1 KEY).

    python3 tools/endless/flicker.py PREFIX [OUT.png] [THRESHOLD]

Keeps the distinct renders, registers each with the next by a whole-pixel shift, and counts the pixels that change
in one render and come back in the next (A, B, A): texels that blink as the camera moves, translucent layers that
fight. Prints the mean per render; OUT.png marks them (magenta) on the worst render. THRESHOLD: RGB sum (90).
"""
import sys, glob, numpy as np
from PIL import Image
T=int(sys.argv[3]) if len(sys.argv)>3 else 90
files=sorted(glob.glob(sys.argv[1]+'_*.png'))
F=[np.asarray(Image.open(f).convert('RGB'))[:192].astype(int) for f in files]
# keep distinct renders
R=[F[0]]
for f in F[1:]:
    if np.abs(f-R[-1]).sum()>0: R.append(f)
def shift(a,b):
    best=None
    for dy in range(-6,7):
        for dx in range(-6,7):
            d=np.abs(a[16+dy:176+dy,16+dx:240+dx]-b[16:176,16:240]).sum(2)
            s=d.sum()
            if best is None or s<best[0]: best=(s,dx,dy)
    return best[1:]
tot=0; n=0; maps=[]
for i in range(1,len(R)-1):
    a,b,c=R[i-1],R[i],R[i+1]
    dx1,dy1=shift(a,b); dx2,dy2=shift(b,c)  # a shifted by (dx1,dy1) matches b
    A=a[16+dy1:176+dy1,16+dx1:240+dx1]; B=b[16:176,16:240]
    C=c[16-dy2:176-dy2,16-dx2:240-dx2]
    spike=(np.abs(B-A).sum(2)>T)&(np.abs(B-C).sum(2)>T)&(np.abs(A-C).sum(2)<T/3)
    tot+=spike.sum(); n+=1; maps.append(spike)
print(sys.argv[1],'renders',len(R),'flicker px/frame',tot/max(n,1))
if len(sys.argv)>2:
    k=int(np.argmax([m.sum() for m in maps])); img=R[k+1][16:176,16:240].copy(); img[maps[k]]=[255,0,255]
    Image.fromarray(img.astype(np.uint8)).resize((448,320),Image.NEAREST).save(sys.argv[2])
