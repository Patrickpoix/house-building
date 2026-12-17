"""Curved keratin ribbon sections and an original display-feather colour field; units mm."""
from math import pi
import numpy as np,bpy
from lune import surface
from camera_finish import material
from lute_wood import strips
from hide import lattice
from worsted import plain
L=239.
def shaftline(y):
    t=np.asarray(y)/L
    return np.stack((2.13*np.sin(1.34*pi*t)-.83*t,np.asarray(y),
        1.28+3.4*np.sin(pi*t)+1.57*np.sin(1.72*pi*t)**2+.70*t),axis=-1)
def quill_radius(y):
    s=np.asarray(y)/L
    return .091+1.08*(1-s)**1.17
def barb_line(y,sgn,i,t):
    t=np.asarray(t);f=np.clip((y-132.)/100.,0,1)
    if y<145.:width=15.6+17.1*np.sin(np.pi*np.clip((y-20.)/177.,0.,1.))+.9*np.sin(i*.93)
    else:width=5.7+32.3*np.sqrt(max(0.,1.-((y-159.)/75.)**2))
    width*=1.+.034*np.sin(y*.084+sgn*1.14)
    reach=(42.8-16.4*f +2.89*np.sin(.71*i+.6*sgn))*(.85+.15*np.clip((231.-y)/55.,0,1))
    smo=np.clip((y-132.)/29.,0.,1.);smo=smo*smo*(3-2*smo)
    reach+=(2.89*np.sin(.092*i+.6*sgn)-2.89*np.sin(.71*i+.6*sgn))*smo
    tip=np.clip((y-216.)/17.,0.,1.)
    width*=1.-.81*tip*tip;reach*=1.-.74*tip*tip
    base=shaftline(y);fade=np.sin(pi*t)
    x=base[0]+sgn*width*(.93*t+.12*fade+.063*t*t)
    yy=y+reach*(.67*t+.33*t*t)+1.84*np.sin(pi*t)*((1.-smo)*np.sin(i*.37+sgn)+smo*np.sin(i*.065+sgn))
    z=base[2]+.83*fade+.67*np.sin(2.4*pi*t+i*.24)*t+.048*sgn*(x-base[0])*.68
    return np.stack((x,yy,z),axis=-1)
def region(x,y):
    # Distinct, offset rings rather than a single regular ellipse. The pattern emerges
    # only from separately rooted ribbons, never from an opaque eyespot on a plate.
    Y=y-204.;X=x-1.38-.056*Y
    outer=np.sqrt((X/(25.3*(1.-.12*np.clip(Y/32.,-1,1))))**2+((Y+1.4)/32.4)**2)
    sea=np.sqrt(((X+.38)/17.7)**2+((Y+2.5)/23.4)**2)
    ink=np.sqrt(((X-.34)/(11.45*(1.-.18*np.clip(Y/13.,-1,1))))**2+((Y+2.9)/15.2)**2)
    notch=np.exp(-(X/2.95)**2-((Y-9.57)/4.5)**2)
    ink+=.40*notch
    if ink<1.:return 2
    if sea<.93:return 3
    if sea<1.085:return 4
    if outer<.83:return 6
    if outer<.96:return 5
    if outer<1.075:return 7
    return 1
def optics(out):
    n=2048;rng=np.random.default_rng(937);s=(np.arange(n,dtype=np.float32)+.5)/n
    f=strips(rng,37,485);noise=lattice(rng,282);v=s[:,None];u=s[None,:]
    xi=np.cos(2*pi*(67*v+.39*np.sin(7*u)+.11*f))
    col=np.array([.471,.390,.253],np.float32)*(1.+.054*f+.038*xi+.028*noise)[...,None]
    ker=material(out,'Brown longitudinal rachis',col,.415+.073*f,.0061*f+.0018*noise+.0023*xi,79.)
    backs=plain('Dun barbule reverse',(.048,.042,.022),.55)
    palette=[('Loose olive filament',(.040,.102,.059),358.,.32),('Ocellus midnight',(.006,.015,.047),305.,.28),
        ('Ocellus cobalt',(.008,.088,.250),339.,.27),('Ocellus turquoise',(.017,.190,.167),386.,.28),
        ('Ocellus bronze',(.192,.092,.026),484.,.312),('Ocellus verdigris',(.039,.125,.082),453.,.288),
        ('Feather gold green',(.145,.162,.047),420.,.31)]
    mats=[backs]
    for nm,rgb,thick,rough in palette:
        m=plain(nm,rgb,rough);s=m.node_tree.nodes['Principled BSDF'];s.inputs['IOR'].default_value=1.5
        # Appearance surrogate for structure colour. These are shader settings, not
        # measurements or a reconstruction of the peacock's rod-and-air nanolattice.
        s.inputs['Metallic'].default_value=.42;s.inputs['Thin Film Thickness'].default_value=400.
        s.inputs['Thin Film IOR'].default_value=1.86+.0028*(thick-400.)
        # Native Thin Film alone is dropped by this glTF exporter unless its standard
        # auxiliary material output also exposes the portable iridescence factor.
        from io_scene_gltf2.blender.imp.pbrMetallicRoughness import get_settings_group
        group=m.node_tree.nodes.new('ShaderNodeGroup');group.node_tree=get_settings_group()
        group.inputs['Iridescence Factor'].default_value=1.
        group.inputs['Iridescence Thickness Minimum'].default_value=400.
        # Use a common 400 nm display thickness and vary optical contrast instead:
        # Blender 5.2.3 imports nondefault maximum thickness as 400 nm. This keeps
        # both standard glTF and that importer on the same, explicitly approximate surface.
        mats.append(m)
    return ker,mats
class Batch:
    def __init__(self):self.v=[];self.f=[];self.uv=[];self.mi=[]
    def record(self,pos,faces,groups,uvs):
        off=len(self.v);self.v.extend(pos);self.f.extend(tuple(off+x for x in f) for f in faces)
        self.mi.extend(groups);self.uv.extend(uvs)
    def finish(self,label,mats):
        v=np.asarray(self.v,np.float32);ob=surface(label,(v*.001).tolist(),self.f,self.uv,mats[0])
        for m in mats[1:]:ob.data.materials.append(m)
        ob.data.polygons.foreach_set('material_index',np.asarray(self.mi,np.int32));return ob
def sweep(batch,points,rx,rz,k=7):
    p=np.asarray(points);f=[];g=[];uv=[];v=[];ss=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    for i in range(len(p)):
        d=p[min(len(p)-1,i+1)]-p[max(0,i-1)];d/=np.linalg.norm(d)
        side=np.cross(d,[0.,0.,1.]);side/=np.linalg.norm(side);up=np.cross(d,side);a=np.arange(k)*2*pi/k
        v.extend(p[i]+np.cos(a)[:,None]*side*rx[i]+np.sin(a)[:,None]*up*rz[i])
    for i in range(len(p)-1):
        for j in range(k):
            h=(j+1)%k;f.append([i*k+j,i*k+h,(i+1)*k+h,(i+1)*k+j]);g.append(0)
            uv.extend([(ss[i]/81.,j/k),(ss[i]/81.,(j+1)/k),(ss[i+1]/81.,(j+1)/k),(ss[i+1]/81.,j/k)])
    for i,rev in [(0,True),(len(p)-1,False)]:
        c=len(v);v.append(p[i])
        for j in range(k):
            ids=[c,i*k+j,i*k+(j+1)%k];f.append(ids[::-1] if rev else ids);g.append(0)
            for h in f[-1]:uv.append((.5,.5) if h==c else (.5+.5*np.cos(2*pi*(h%k)/k),.5+.5*np.sin(2*pi*(h%k)/k)))
    batch.record(v,f,g,uv)
