"""Machined spreaders, seized end loops and compact stainless clew triangles."""
import numpy as np
from math import pi
from camera_finish import material
from hide import lattice
from lune import surface
from lute_wood import strips
from meridian import turn
from knots import LANES,STEP,BRIDLE,frame,local,lane
from saddler import edging
from silk_path import rounded
from worsted import plain


def ash(out):
    rng=np.random.default_rng(6451)
    t=np.arange(2048,dtype=np.float32)/2048.
    swirl=lattice(rng,5)
    a=2.*np.pi*(62.*t[:,None]+1.88*strips(rng,3,14)+.44*swirl+.48*lattice(rng,9))
    rays=np.clip((strips(rng,198,1247)-.78)*1.38,0.,1.)
    grain=strips(rng,21,674)
    pores=(.5+.5*np.cos(a))**3.6*(.29+.71*rays)
    wash=strips(rng,7,59)
    line=1.+.071*grain-.192*pores+.084*wash-.074*rays+.044*swirl
    rough=.388+.063*swirl+.071*rays+.022*wash
    wood=material(out,"Oiled ash",np.array([.691,.472,.253],np.float32)*line[...,None],
                  rough,.007*grain-.021*pores-.007*rays,262.)
    shader=wood.node_tree.nodes["Principled BSDF"].inputs
    shader["Coat Weight"].default_value=.159
    shader["Coat Roughness"].default_value=.267
    return wood


def spreader(end,wood):
    # Concentric rings grow out of each bore to a shared rectangular atlas.
    # Weld only the coincident cell edges, add the external shell once.
    n=48
    a=np.arange(n)*2.*pi/n
    circle=np.stack([np.cos(a),np.sin(a)],axis=1)
    rect=circle/np.abs(circle).max(axis=1,keepdims=True)*[19.,16.]
    indices={}
    pts=[]
    faces=[]
    def index(point):
        key=tuple(np.round(point,6))
        if key not in indices:
            indices[key]=len(pts)
            pts.append(point)
        return indices[key]
    def bridge(prev,curr):
        for j in range(n):
            m=(j+1)%n
            faces.append([prev[j],prev[m],curr[m],curr[j]])
    outer=[]
    for i in range(LANES):
        y=STEP*lane(i)
        def contour(x,curve):
            return [index([x,y+b,z]) for b,z in curve]
        sections=[(21.,rect),(21.,13.8*circle),(20.74,12.07*circle),
                  (20.19,10.681*circle),(19.27,9.372*circle),(17.08,7.47*circle),
                  (14.29,5.95*circle),(10.8,5.11*circle),(7.18,4.83*circle)]
        chain=[contour(x,r) for x,r in sections]
        chain.extend(contour(-x,r) for x,r in reversed(sections))
        for p,q in zip(chain,chain[1:]):
            bridge(p,q)
        for j in range(n):
            m=(j+1)%n
            b,c=chain[-1][j],chain[-1][m]
            if (abs(pts[b][2])>15.99 and abs(pts[c][2])>15.99 or
                    abs(pts[b][1])>569.99 and abs(pts[c][1])>569.99):
                outer.append((b,c))
    def bevel(j,x,r):
        _,y,z=pts[j]
        return index([x,y+np.sign(y)*r*(abs(y)>569.99),z+np.sign(z)*r*(abs(z)>15.99)])
    profile=[(-17.-4.*np.cos(t),4.*np.sin(t)) for t in np.linspace(0.,pi/2,7)]
    profile.extend([(-x,r) for x,r in reversed(profile)])
    for b,c in outer:
        lines=[(bevel(b,x,r),bevel(c,x,r)) for x,r in profile]
        for (left,right),(p,q) in zip(lines,lines[1:]):
            faces.append([left,right,q,p])
    rows=np.array(faces)
    if end<0:
        rows=rows[:,::-1]
    p=np.asarray(pts)[rows]
    normal=np.cross(p[:,1]-p[:,0],p[:,3]-p[:,0])
    major=np.argmax(np.abs(normal),axis=-1)
    x,y,z=p.transpose(2,0,1)
    u=np.where(major[:,None]==1,x,y)
    v=np.where(major[:,None]==2,x,z)
    uv=np.stack([u/413.,v/212.+.223*major[:,None]+.084*end],axis=-1)
    return surface("Spreader",(.001*local(end,pts)).tolist(),rows.tolist(),uv,wood)


def seizing(end,i,wrap):
    # One continuous binding around both the tail and the standing part.
    # Straight runs separate the semicircular arcs of this capsule.
    corners=np.linspace(-pi,0.,12)
    upper=np.linspace(0.,pi,12)
    side=4.074*np.cos(np.r_[corners,upper])
    up=4.074*np.sin(np.r_[corners,upper])+np.r_[np.zeros(12),np.full(12,7.57)]
    arc=np.cumsum(np.r_[0.,np.hypot(np.diff(side),np.diff(up))])
    pitch=1.246
    shift=pitch*arc/(arc[-1]+7.57)
    x=np.concatenate([417.69+k*pitch+shift for k in range(14)])
    path=np.stack([x,BRIDLE*lane(i)+np.tile(side,14),np.tile(up,14)],axis=-1)
    edging("Seizing",local(end,path),frame(end)[0],.569,wrap,9)


def endpiece(end,wood,metal):
    spreader(end,wood)
    along,across,up=frame(end)
    collar=plain("Friction sleeve",(.053,.041,.033),.703)
    wrap=plain("Indigo whipping",(.011,.067,.085),.612)
    trace=plain("Ochre whipping",(.466,.118,.026),.624)
    for i in range(LANES):
        turn("Lining",[(3.58,-4.7),(4.12,-5.2),(4.92,-4.6),(4.92,4.6),(4.12,5.2),(3.58,4.7)],
             collar,hollow=True,origin=local(end,[0.,STEP*lane(i),0.]),axis=along,count=28)
        seizing(end,i,trace if min(i,LANES-i-1) in (1,4,14) else wrap)
    turn("Clew spindle",[(6.91,-198.),(6.91,198.)],metal,
         axis=across,origin=local(end,[483.,0.,0.]),count=68)
    curve=rounded([[483.,-195.,0.],[512.,-195.,0.],[608.,0.,0.],
                   [512.,195.,0.],[483.,195.,0.]],28.)
    edging("Fore bow",local(end,curve),up,6.72,metal,32)
    for side in [-1,1]:
        point=local(end,[483.,side*195.,0.])
        turn("Bushing",[(10.,-9.),(11.04,-7.8),(11.04,6.),(9.16,7.74),(8.,8.02)],
             metal,axis=side*across,origin=point,count=56)
        turn("Cap",[(6.01,7.66),(6.04,8.32),(5.45,8.86),(3.1,9.28)],
             metal,axis=side*across,origin=point,count=40)
    points=[(35.2+6.78*np.cos(v),6.78*np.sin(v)) for v in np.linspace(0.,2.*pi,28,endpoint=False)]
    turn("Hanging eye",points,metal,axis=up,origin=local(end,[641.2,0.,0.]),hollow=True,count=104)
