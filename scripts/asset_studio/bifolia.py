"""Parameterised folio: a double-sided, individually closed sheet with punched fold holes, units mm."""
from math import pi,cos,sin
import numpy as np
from lune import surface
from camera_finish import material
from hide import lattice
from lute_wood import strips
STATIONS=np.array([-72.,-48.,-13.,13.,48.,72.])
NQ=11;NF=4;RAD=[.324,.494,.664,.834];PITCH=1.865;XC=.995;BASE=3.72;WIDTH=118.;HEAD=86.;THICK=.133
def stock(out):
    rng=np.random.default_rng(876);n=2048;lo=lattice(rng,18);sm=lattice(rng,625);hair=strips(rng,290,526)
    v=(np.arange(n,dtype=np.float32)+.5)[:,None]/n
    laid=np.maximum(0.,np.cos(2*np.pi*(143*v+.042*lo+.051*hair)))**2.8
    tone=(1.+.012*lo+.014*sm+.012*hair+.006*laid)
    return material(out,'Natural laid writing paper',tone[...,None]*np.array([.879,.846,.747]),.729+.066*sm+.025*laid,.0043*sm+.0068*hair+.003*laid,96.)
def point(q,k,u,y,h,edge=False):
    r=RAD[k];ar=r*pi*.5;t=np.clip(u/r,-pi*.5,pi*.5);dist=max(0.,abs(u)-ar)
    side=np.sign(u);phase=.73*q+.83*k
    x=XC-(r+h)*cos(t)+dist;z=BASE+q*PITCH+(r+h)*sin(t)
    if dist:
        a=min(1.,dist/(WIDTH-ar));arc=sin(pi*a)
        # Dry sheet cockling is shared at gathering scale so adjacent leaves do not cross.
        x+=a**8*(.17*sin(.100*y+.45*q)+.062*sin(.69*y+phase)+.081*sin(.8*q+.9*k))
        z+=.108*arc*sin(.031*y+.04*q)+.068*a*sin(.034*y+.16*q)-side*.064*min(1.,a*4.)
        y+=a*a*(.036*sin(phase+.05*y)+.018*sin(.28*y+.3*q))
    return np.array([x,y,z])
def folio(q,k,mat):
    r=RAD[k];ar=r*pi*.5;cut=.48;hy=.61
    grid=np.r_[-WIDTH,-100.,-73.,-46.,-21.,-10.,-4.,-1.8,-1.3,-.92,-.71,
        np.linspace(-ar,ar,29),-cut,0.,cut,.71,.92,1.3,1.8,4.,10.,21.,46.,73.,100.,WIDTH]
    us=np.array(sorted(set(round(float(x),6) for x in grid)))
    ys=np.array(sorted(set([*np.arange(-85.,86.,9.),-HEAD,HEAD,*[float(v+d) for v in STATIONS for d in [-hy,-.36,0.,.36,hy]]])))
    V=[];F=[];uv=[];lut={};edges={}
    def vid(u,y,layer):
        key=(round(float(u),7),round(float(y),7),layer)
        if key not in lut:lut[key]=len(V);V.append(point(q,k,u,y,(.5 if layer else -.5)*THICK))
        return lut[key]
    def flat(coords):
        ids=[(vid(u,y,1),vid(u,y,0)) for u,y in coords]
        f=[x for x,_ in ids];g=[y for _,y in reversed(ids)];F.extend([f,g])
        for pair in [coords,coords[::-1]]:
            for u,y in pair:uv.append(((u+WIDTH)/(2*WIDTH),(y+HEAD)/(2*HEAD)))
        for i,(x,X) in enumerate(ids):
            z,Z=ids[(i+1)%len(ids)];key=(min(x,z),max(x,z))
            if key in edges:del edges[key]
            else:edges[key]=(x,z,Z,X)
    for i,(u,w) in enumerate(zip(us,us[1:])):
        for j,(a,b) in enumerate(zip(ys,ys[1:])):
            if abs((u+w)/2)<cut and min(abs((a+b)*.5-STATIONS))<hy:continue
            flat([(u,a),(w,a),(w,b),(u,b)])
    cu=us[(us>=-cut)&(us<=cut)]
    for y0 in STATIONS:
        yy=ys[(ys>=y0-hy-1.e-7)&(ys<=y0+hy+1.e-7)]
        peri=[(x,yy[0]) for x in cu]+[(cu[-1],y) for y in yy[1:]]+[(x,yy[-1]) for x in cu[-2::-1]]+[(cu[0],y) for y in yy[-2:0:-1]]
        inn=[]
        for x,y in peri:
            ang=np.arctan2((y-y0)/hy,x/cut);inn.append((r*np.arcsin(.255/r)*cos(ang),y0+.46*sin(ang)))
        for j,o in enumerate(peri):
            h=(j+1)%len(peri);flat([o,peri[h],inn[h],inn[j]])
    for x,z,Z,X in edges.values():
        F.append([z,x,X,Z]);a=V[x];b=V[z];d=float(np.linalg.norm(a-b))/96
        uv.extend([(d,1.),(0.,1.),(0.,0.),(d,0.)])
    return surface('Gathering %02d folio %d'%(q+1,k+1),(np.array(V)*.001).tolist(),F,uv,mat)
