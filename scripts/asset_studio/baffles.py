"""Baffled shell on an open circular loom, with two through armholes."""
from math import pi
import numpy as np
from camera_finish import material
from hide import lattice
from saddler import unit,edging
from last import shell,ease
from lune import surface
from texture_a019_study import RESOLUTION as N

HIGH=702.
PITCH=70.2
START=8.3


def arms(u,h):
    dx=(np.abs(u-pi)-pi/2)/.835
    dz=(h-484.)/105.
    return (dx+.083*dz)**2+dz**2-1.


def net():
    u,h=np.meshgrid(np.linspace(0.,2.*pi,385),np.linspace(0.,HIGH,391))
    mask=arms(u[:-1,:-1]+pi/384.,h[:-1,:-1]+.9)>0.
    idx=np.arange(u.size).reshape(u.shape)
    q=np.stack((idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]),axis=-1)
    keep,cells=np.unique(q[mask],return_inverse=True)
    cells=cells.reshape(-1,4)
    grid=np.c_[u.ravel()[keep],h.ravel()[keep]]
    pairs=np.stack((cells,np.roll(cells,-1,axis=1)),axis=2).reshape(-1,2)
    _,i,count=np.unique(np.sort(pairs,axis=1),axis=0,return_index=True,return_counts=True)
    rim=pairs[i[count==1]]
    outer=(grid[rim[:,0],0]==0.)|(grid[rim[:,0],0]==2.*pi)
    outer|=(grid[rim[:,0],1]==0.)|(grid[rim[:,0],1]==HIGH)
    boundary=rim[outer,0]
    after=dict(rim[~outer])
    loops=[]
    while after:
        start=next(iter(after))
        row=[start]
        while True:
            nxt=after.pop(row[-1])
            if nxt==start:
                break
            row.append(nxt)
        loops.append(np.array(row))
    assert len(loops)==2
    a,b=pairs.T
    degree=np.bincount(a)
    for k in range(41):
        pos=np.column_stack([np.bincount(a,weights=t[b])/degree for t in grid.T])
        pos[boundary]=grid[boundary]
        for loop in loops:
            q=grid[loop]
            pos[loop]=.5*(np.roll(q,-1,axis=0)+np.roll(q,1,axis=0)) if k<16 else q
        grid=.5*(grid+pos)
    return grid,cells,loops


def depth(h):
    return 110.+12.*ease(h,215.,448.)-42.*ease(h,518.,635.)+4.*ease(h,652.,696.)


def form(u,h):
    radius=201.-17.*np.sin(pi*h/470.)**2+10.*ease(h,271.,450.)-111.*ease(h,560.,641.)
    cut=np.arcsin(START/radius)
    a=u+cut*(1.-u/pi)
    lateral=np.sin(a)
    t=np.sin(.5*u)
    x=radius*lateral
    y=-depth(h)*np.cos(a)
    z=h+3.1
    # Slight droop at the back, with small asymmetries in the side line.
    x+=t*(4.3*np.sin(.018*h)+1.6*np.sin(.049*h+3.*u))
    y+=t*(3.6*np.cos(.029*h+u)+2.1*np.sin(5.*u+.066*h))
    z+=t*(6.7+2.6*np.cos(4.*u+h*.012)+2.*np.sin(u*11.+h*.019))
    return np.stack((x,y,z),axis=-1)


def layers(u,h):
    skin=form(u,h)
    ds=form(u+.0001,h)-form(u-.0001,h)
    dt=form(u,h+.01)-form(u,h-.01)
    normal=unit(np.cross(ds,dt))
    a=np.minimum(u,2.*pi-u)
    port=ease(arms(u,h),.046,.64)
    front=ease(a,.01,.21)
    side=np.exp(-(np.cos(u)/.095)**2)
    seam=h/PITCH+.038*np.sin(5.*u+.018*h)*front+.061*np.sin(3.*u)
    fold=np.abs(np.sin(pi*seam))
    # Let the padded channels lose fill at the front placket and cut edges.
    taper=1.-.74*ease(h,524.,586.)*ease(h,669.,613.)
    free=port*front*ease(h,0.,21.)*ease(h,HIGH,HIGH-21.)
    loft=free*(1.-.86*side)*taper*(19.6+2.9*np.sin(6.*u+.04*h))*fold**.649
    panel=ease(a,.03,.127)*ease(a,1.12,.96)*ease(h,26.,43.)*ease(h,289.,268.)
    loft=loft*(1.-.965*panel)+panel*5.9
    diagonal=63.*u+.39*np.sin(13.*u-.041*h)+.056*h
    pucker=(.44*np.sin(diagonal)+.36*np.sin(1.61*diagonal+.016*h))
    pucker*=free*(.16+.84*np.exp(-(fold/.51)**2))
    drift=free*(1.48*np.sin(17.*u+.058*h)+.81*np.cos(11.*u-.073*h)+1.09*np.sin(5.*u+.019*h))
    top=skin+normal*(1.64+.64*loft+pucker+drift)[:,None]
    bottom=skin-normal*(1.64+.36*loft-.61*pucker-drift)[:,None]
    return top,bottom,skin,normal


def cord(name,points,normal,mat,radius=2.43):
    # One continuous tape tube instead of paired strips meeting at the top.
    tangent=unit(np.roll(points,-1,axis=0)-np.roll(points,1,axis=0))
    a=unit(np.cross(tangent,normal))
    b=np.cross(tangent,a)
    t=np.arange(16)*pi/8
    ring=points[:,None,:]+radius*(a[:,None,:]*np.cos(t)[None,:,None]
                                      +b[:,None,:]*np.sin(t)[None,:,None])
    i=np.arange(len(points)*len(t)).reshape(len(points),len(t))
    j=np.roll(i,-1,axis=1)
    faces=np.stack((i,j,np.roll(j,-1,axis=0),np.roll(i,-1,axis=0)),axis=-1).reshape(-1,4)
    return surface(name,(.001*ring.reshape(-1,3)).tolist(),faces.tolist(),
                   np.tile([(0.,0.),(1.,0.),(1.,1.),(0.,1.)],(len(faces),1)),mat)


def quilt(outer,cells,thread):
    from mathutils.bvhtree import BVHTree
    from saddler import arc
    tree=BVHTree.FromPolygons(outer.tolist(),cells.tolist())
    rows=[]
    for level in range(1,10):
        u=np.linspace(.063,2.*pi-.063,1701)
        a=np.minimum(u,2.*pi-u)
        front=ease(a,.01,.21)
        h=np.full_like(u,level*PITCH)
        for _ in range(7):
            h=PITCH*(level-.038*np.sin(5.*u+.018*h)*front-.061*np.sin(3.*u))
        p=form(u,h)
        valid=(arms(u,h)>.143)&((h>286.)|(a>1.136))
        indices=np.where(valid)[0]
        for i in np.split(indices,1+np.where(np.diff(indices)!=1)[0]):
            if len(i)<15:
                continue
            length=arc(p[i])
            cycles=int(length[-1]/3.62)
            if cycles<2:
                continue
            s=(np.arange(cycles)[:,None]+np.linspace(.069,.931,7))*length[-1]/cycles
            x=np.interp(s.ravel(),length,u[i])
            z=np.interp(s.ravel(),length,h[i])
            _,_,q,n=layers(x,z)
            hit=[tree.ray_cast(pt+25.*normal,-normal,45.)[0] for pt,normal in zip(q,n)]
            assert all(v is not None for v in hit)
            pos=np.asarray(hit).reshape(-1,7,3)
            off=np.array((-.24,.036,.07,.08,.07,.036,-.24))
            pos+=off[None,:,None]*n.reshape(-1,7,3)
            tangent=unit(pos[:,-1]-pos[:,0])
            y=unit(np.cross(n.reshape(-1,7,3)[:,3],tangent))
            z=np.cross(tangent,y)
            t=np.arange(6)*pi/3.
            circle=y[:,None,:]*np.cos(t)[None,:,None]+z[:,None,:]*np.sin(t)[None,:,None]
            rows.append(pos[:,:,None,:]+.137*circle[:,None,:,:])
    points=np.concatenate(rows)
    idx=np.arange(points.size//3).reshape(points.shape[:-1])
    other=np.roll(idx,-1,axis=2)
    q=np.stack((idx[:,:-1],other[:,:-1],other[:,1:],idx[:,1:]),axis=-1).reshape(-1,4)
    cap=np.vstack((idx[:,0,::-1],idx[:,-1]))
    corners=np.c_[np.cos(t),np.sin(t)]
    uv=np.vstack((np.tile([(0,0),(1,0),(1,1),(0,1)],(len(q),1)),np.tile(corners,(len(cap),1))))
    surface("Quilting",(.001*points.reshape(-1,3)).tolist(),q.tolist()+cap.tolist(),uv,thread)
    print("CHECK CHANNEL",len(points),flush=True)


def garment(main,lining,piping):
    coords,cells,loops=net()
    u,h=coords.T
    outer,inner,p,n=layers(u,h)
    # Use the median arc distance around the loom to avoid slanting the warp.
    index=np.linspace(0.,2.*pi,385)
    row=np.linspace(0.,HIGH,391)
    loom=form(*np.meshgrid(index,row))
    pitch=np.linalg.norm(np.diff(loom,axis=1),axis=2)
    length=np.c_[np.zeros(len(row)),np.cumsum(pitch,axis=1)]
    widths=np.median(length,axis=0)
    uv=np.c_[np.interp(u,index,widths),h]/122.
    shell("Baffles",outer,inner,uv,cells,main,lining)
    from worsted import plain
    quilt(outer,cells,plain("Lockstitch",(.032,.091,.101),.591))
    for loop in loops:
        cord("Armscye",p[loop],n[loop],piping)
    for level in (0.,HIGH):
        q,_,center,normal=layers(index,0.*index+level)
        edging("Bound edge",center,normal,2.23,piping,16)


def pocket(sign,mat,lining,thread):
    s,t=np.meshgrid(np.linspace(0.,1.,95),np.linspace(0.,1.,151))
    theta=.13+(.854-.361*ease(t,.178,.958))*s
    u=theta if sign>0 else 2.*pi-theta
    h=42.+220.*t+5.*(1.-s)*t+3.*np.sin(pi*s)
    front,_,_,normal=layers(u.ravel(),h.ravel())
    outer=front.reshape(s.shape+(3,))
    n=normal.reshape(outer.shape)
    # A real opening: the outer edge stands away from the body between the anchors.
    mouth=np.sin(pi*ease(t,.161,.961))**.82
    puff=9.72*np.sin(pi*s)*np.sin(pi*t)
    pinch=.53*np.sin(51.*s+11.*t)+.27*np.sin(13.*s-28.*t)
    lift=.76+puff+20.7*mouth*s**3+pinch*np.sin(pi*t)*np.sin(pi*s)
    face=outer+lift[:,:,None]*n
    back=face-1.57*n
    uv=np.stack((theta*175.,h),axis=-1)/122.
    i=np.arange(s.size).reshape(s.shape)
    q=np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),axis=-1).reshape(-1,4)
    shell("Pocket",face.reshape(-1,3),back.reshape(-1,3),uv.reshape(-1,2),q[:,::sign],mat,lining)
    lip=face[:,-1]-.76*n[:,-1]
    edging("Lip",lip,n[:,-1],2.18,thread,16)
    from saddler import saddle
    paths=[]
    for row in ((3,slice(4,-5)),(-4,slice(4,-5)),(slice(6,-6),3)):
        paths.append((face[row],n[row]))
    saddle(paths,thread,pitch=3.73)


def ripstop(out):
    rng=np.random.default_rng(804)
    q=(np.arange(N,dtype=np.float32)+.5)/N
    u,v=np.meshgrid(q,q)
    # Fine basket weave with a stronger double yarn every 4.88 mm.
    weave=np.sin(2.*pi*475.*u)*np.cos(2.*pi*475.*v)
    warp=np.exp(-((np.sin(25.*pi*u))/.121)**2)
    weft=np.exp(-((np.sin(25.*pi*v))/.121)**2)
    grid=warp+weft
    slub=.41*lattice(rng,30)+.27*lattice(rng,105)+.41*lattice(rng,562)
    tone=1.+.038*slub+.051*weave+.084*grid
    base=tone[...,None]*np.array((.11,.253,.289),np.float32)
    return material(out,"Petrol",base,.537+.044*slub+.047*grid,
                    .008*weave+.014*grid+.005*slub,122.)
