"""Hourglass meridian, upper crater, lower heap and discrete falling grains, all in mm."""
import numpy as np
from math import pi
from camera_finish import material
from hide import lattice,cell_edges
from texture_a019_study import RESOLUTION as N
from lune import surface
from saddler import unit
from orbifolia import sweep
from worsted import plain

Z=87.
NECK=1.43
BED=26.
SLOPE=np.tan(np.deg2rad(31.))


def wet():
    h=63.*np.linspace(0.,1.,130)**1.21
    r=NECK+(BED-NECK)*np.sin(h*pi/126.)**1.57
    a=np.linspace(0.,pi/2,36)[1:]
    z=np.r_[h,63.+10.*np.sin(a),73.,73.]
    radius=np.r_[r,BED-10.*(1.-np.cos(a)),8.,.8]
    part=np.c_[radius,z]
    return np.vstack((part[:0:-1]*(1.,-1.),part))


def material_pair(out):
    rng=np.random.default_rng(188)
    channel=np.exp(-(cell_edges(rng)/.17)**2)
    tone=lattice(rng,151)
    quartz=np.maximum(0.,lattice(rng,118)-.89)
    flecks=lattice(rng,382)
    base=np.array((.831,.412,.186),np.float32)*(1.-.219*channel+.133*tone+.054*flecks)[...,None]
    base+=quartz[...,None]*np.array((.141,.246,.184),np.float32)
    h=-.038*channel+.012*flecks+.034*tone
    mat=material(out,"Fired ochre",base,.643+.085*channel-.112*quartz,h,34.)
    tones=[(.66,.16,.053),(.52,.099,.029),(.89,.33,.093),(.74,.412,.198)]
    return mat,[plain("Shard "+str(i),t,.471) for i,t in enumerate(tones)]


def irregular(r,rim,a):
    ridges=.118*np.sin(9.*a+.98*r)+.063*np.sin(21.*a-1.37*r)
    ridges+=.071*np.cos(37.*a+.22*r)+.136*np.sin(4.*a+.13*r)
    return ridges*np.minimum(1.,np.minimum((rim-r)*.33,r*.43))


def loose(rim,sign,depth):
    # Partial exposed stones; no second closed skin over the sand surface.
    rng=np.random.default_rng(361+int(sign))
    occupied=set()
    points=[]
    for _ in range(1550):
        angle=rng.random()*2.*pi
        radius=1.7+(rim-2.08)*rng.random()**.64
        x=radius*np.cos(angle)
        y=radius*np.sin(angle)
        s=int(np.floor(x/.292))
        t=int(np.floor(y/.292))
        if (s,t) in occupied:
            continue
        occupied.update((s+i,t+j) for i in (-1,0,1) for j in (-1,0,1))
        z=Z+sign*(depth+SLOPE*radius)+irregular(radius,rim,angle)
        points.append((x,y,z+.033,rng.uniform(.093,.133)))
    return np.array(points)


def banks(mat,tones):
    path=wet()
    r,z=path.T
    # Trim the inner wet-side contour against two mirrored free surfaces.
    # The toe of each bank stops short of the optical boundary by a grain fraction.
    for sign,depth,name in ((1.,34.,"Crater"),(-1.,38.,"Heap")):
        x=np.maximum(0.,r-.062)
        y=z+.06*np.clip((-z-63.)/9.,0.,1.)
        use=(y>.245 if sign>0 else y<0.)&(y<=sign*(depth+SLOPE*x))
        side=np.c_[x[use],y[use]]
        i=np.where(use)[0][-1]
        d=y-sign*(depth+SLOPE*x)
        rim=x[i]+(x[i+1]-x[i])*d[i]/(d[i]-d[i+1])
        a=np.arange(288)*pi/144.
        rings=[]
        for radius,h in side:
            rings.append(np.c_[radius*np.cos(a),radius*np.sin(a),Z+h+0.*a])
        top=np.linspace(rim,.156,101)
        for radius in top:
            h=sign*(depth+SLOPE*radius)+irregular(radius,rim,a)
            rings.append(np.c_[radius*np.cos(a),radius*np.sin(a),Z+h])
        ob=sweep(name,.001*np.array(rings),mat)
        # Metric top, wrapped side; maintain a seam only at the outer pile ridge.
        mesh=ob.data
        uv=mesh.uv_layers.active.data
        xy=np.empty((len(uv),2),np.float32)
        uv.foreach_get("uv",xy.ravel())
        ids=np.empty(len(xy),np.int32)
        mesh.loops.foreach_get("vertex_index",ids)
        xyz=1000.*np.array([tuple(v.co) for v in mesh.vertices])[ids]
        count=len(side)*4*len(a)
        xy[:count,0]*=5.
        xy[:count,1]=xyz[:count,2]/34.
        xy[count:]=xyz[count:,:2]/34.
        uv.foreach_set("uv",xy.ravel())
        stones(name+" scree",loose(rim,sign,depth),tones)


def shower():
    rng=np.random.default_rng(186)
    # Sample from a narrowing stream. Bounding spheres separate adjacent grains.
    result=[]
    bins={}
    for i in range(13000):
        h=38.17*rng.random()**1.68-.167
        size=rng.uniform(.092,.139)
        a=rng.uniform(0.,2.*pi)
        r=np.sqrt(rng.random())*(.494+.679/(1.+h*.173)+.034*np.sin(4.*h))
        if h>1. and rng.random()<.034:
            r+=rng.random()*.013*h
        x=r*np.cos(a)+.063*np.sin(.26*h)
        y=r*np.sin(a)+.079*np.sin(.45*h)
        key=int(np.floor(h/.28))
        if any((x-a)**2+(y-b)**2+(h-c)**2<(size+d+.001)**2
               for band in (key-1,key,key+1) for a,b,c,d in bins.get(band,())):
            continue
        result.append((x,y,Z-h,size))
        bins.setdefault(key,[]).append((x,y,h,size))
    return np.asarray(result)


def jet(tones):
    stones("Jet",shower(),tones)


def stones(name,grains,tones):
    rng=np.random.default_rng(144)
    phi=(1.+np.sqrt(5.))*.5
    vertices=np.array([(0.,s,t*phi) for s in (-1.,1.) for t in (-1.,1.)])
    shape=unit(np.vstack([np.roll(vertices,k,axis=1) for k in range(3)]))
    import itertools
    faces=[]
    for ids in itertools.combinations(range(12),3):
        tri=shape[list(ids)]
        if (np.linalg.norm(tri-np.roll(tri,1,axis=0),axis=1)<1.1).all():
            faces.append(ids if np.linalg.det(tri)>0 else ids[::-1])
    assert len(faces)==20
    basis=unit(rng.normal(size=(len(grains),3)))
    a=unit(np.cross(basis,rng.normal(size=basis.shape)))
    frame=np.stack((basis,a,np.cross(basis,a)),axis=1)
    crystal=shape[None,:,:]*rng.uniform(.83,1.,size=(len(grains),12,1))
    points=grains[:,None,:3]+(crystal@frame)*grains[:,None,3:]
    q=(np.array(faces)+12*np.arange(len(points))[:,None,None]).reshape(-1,3)
    obj=surface(name,(.001*points).reshape(-1,3).tolist(),q.tolist(),
                np.tile((.5+.45*shape[:,:2])[faces].reshape(-1,2),(len(points),1)),tones[0])
    for mat in tones[1:]:
        obj.data.materials.append(mat)
    ids=rng.choice(len(tones),len(points),p=(.47,.25,.2,.08))
    obj.data.polygons.foreach_set("material_index",ids.repeat(20).astype(np.int32))
    print("CHECK GRAINS",name,len(grains),flush=True)
