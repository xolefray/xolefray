import sys; sys.path.insert(0,'/home/user/xolefray/static-shock')
import shots_c as C, numpy as np, fx_ss as FX
SP=FX.SPACE; E=np.array(SP['earth']); M=np.array(SP['moon'])
best=[]
for dy in (-120,-80,-40,0,40,80):
  for dz in (180,220,260,300):
    for dx in (-60,-20,20,60):
      for fov in (46,54):
        pos=E+(dx,dy,dz)
        for ty in np.arange(-80,100,6):
          tg=E+(10,ty,0)
          c=C.cam(pos,tg,fov)
          e=C.pt_px(c,tuple(E),30); m=C.pt_px(c,tuple(M),12.5)
          if e[1]+e[2]<=1075 and m[1]-m[2]>=190 and 120<e[0]<900 and 120<m[0]<900 and e[1]-e[2]>m[1]+m[2]:
            best.append((e[2],dx,dy,dz,fov,ty,e,m))
for r in sorted(best)[-6:]: print(r)
c=C.cam(E+(10,50,300),E+(10,40,0),54)
print(C.pt_px(c,tuple(E),30), C.pt_px(c,tuple(M),12.5))
c=C.cam(E+(10,-80,300),E+(10,40,0),54)
print(C.pt_px(c,tuple(E),30), C.pt_px(c,tuple(M),12.5))
