"""Rolled leather, staggered deep buttons and hand-laid diagonal pleats."""
from math import pi
import numpy as np
from hide import cell_edges,lattice
from meridian import turn
from saddler import unit
from fabric_cut import unroll
from camera_finish import material
from lune import surface

STEP=117.
ROW=109.
WIDTH,DEPTH=618.,392.
TILE=96.


def aniline(out):
    rng=np.random.default_rng(2740)
    crease=np.exp(-(cell_edges(rng)/.111)**1.44)
    curl=lattice(rng,264)
    tint=lattice(rng,8)
    dye=lattice(rng,31)
    pore=np.clip(.844*(lattice(rng,742)-.887),0.,1.)
    h=.013*curl-.039*crease+.018*dye-.021*pore
    tone=1.+.045*tint+.031*dye+.027*curl-.142*crease-.061*pore
    color=np.array([.383,.157,.113],dtype=np.float32)*tone[...,None]
    r=.449+.039*curl+.013*tint+.071*crease+.033*pore
    return material(out,"Cordovan",color,r,h,TILE)


def span(x,y):
    # The four short return folds around every button approach the long
    # pleats tangentially and fade before meeting the next button.
    u=x/STEP
    v=y/ROW
    a=u+.5*v+.5
    b=u-.5*v+.5
    j=np.round(a)
    k=np.round(b)
    da=a-j
    db=b-k
    dx=(da+db)*STEP*.5
    dy=(da-db)*ROW
    d=np.hypot(dx,dy)
    centre=np.exp(-(d/23.)**1.75)
    rows=np.sin(np.clip(1.75-np.abs(v),0.,1.)*pi/2.)**2
    side=np.clip(2.75-np.abs(u),0.,1.)
    reach=1.-np.minimum(1.,(np.maximum(np.abs(v)-1.,0.)/.74)**2)
    reach*=1.-np.minimum(1.,(np.maximum(np.abs(u)-2.,0.)/.57)**2)
    # The clipped outer diamonds run into a slight gather at the skirt.
    bu=np.abs(np.sin(pi*a))
    bv=np.abs(np.sin(pi*b))
    puffs=13.4*(bu*bv+.002)**.445
    fold=np.zeros_like(puffs)
    for p,q,sign in ((da,b,1.),(db,a,-1.)):
        line=51.*p+sign*.69*np.sin(q*pi*2.)+.94*np.sin(.021*x+.053*y+sign)*np.sin(pi*q)**2
        lip=np.exp(-((line-sign*2.51)/1.74)**2)
        pull=np.exp(-(line/1.52)**2)
        arc=1.52*np.exp(-((np.abs(line)-5.8)/2.66)**2)
        fold+=2.83*lip-4.7*pull+arc*centre
    bias=np.arctan2(dy,dx)
    gather=np.cos(8.*bias+.43*np.sin(2.*bias)+.061*d)
    gather*=np.exp(-((d-13.)/10.45)**2)*1.72
    # The return is held flat beneath the button shank.
    clamp=np.clip((d-1.7)/7.9,0.,1.)
    clamp=clamp*clamp*(3.-2.*clamp)
    pad=496.+reach*((puffs+fold+gather)*clamp-19.*centre)
    pad+=13.*(1.-reach)*rows*side-8.2*(1.-rows*side)
    # A covered button seats inside a shallow socket. Let the skin rise at
    # the rim, but not so high that individual gathers cut across its crown.
    wall=483.2+1.64*np.maximum(0.,d-8.4)**1.32
    return np.minimum(pad,wall)-.56*np.log1p(np.exp(-np.abs(pad-wall)/.56))


def rounded(x,y,w,d,r):
    a=np.maximum(0.,np.abs(x)-w/2.+r)
    b=np.maximum(0.,np.abs(y)-d/2.+r)
    return (x-np.sign(x)*a*(1.-np.sqrt(1.-.5*(b/r)**2)),
            y-np.sign(y)*b*(1.-np.sqrt(1.-.5*(a/r)**2)))


def cushion(mat):
    m,n=359,601
    w,d=WIDTH-44.,DEPTH-44.
    x,y=np.meshgrid(np.linspace(-w/2.,w/2.,n),np.linspace(-d/2.,d/2.,m))
    a,b=rounded(x,y,w,d,18.)
    z=span(a,b)
    panel=np.stack((a,b,z),axis=-1)
    flat=unroll(panel,np.stack((x,y),axis=-1),steps=7)
    ids=np.arange(m*n).reshape(m,n)
    rim=np.r_[ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]]
    edge=panel.reshape(-1,3)[rim]
    tangent=unit(np.roll(edge[:,:2],-1,axis=0)-np.roll(edge[:,:2],1,axis=0))
    out=tangent[:,::-1]*np.array([1.,-1.])
    rows=[edge]
    for theta in np.linspace(.067,.5*pi,24):
        xy=edge[:,:2]+out*22.*np.sin(theta)
        height=edge[:,2]-22.*(1.-np.cos(theta))
        rows.append(np.column_stack((xy,height)))
    for q in np.linspace(.104,1.,13):
        xy=edge[:,:2]+out*(22.+1.36*np.sin(q*pi))
        height=(1.-q)*(edge[:,2]-22.)+q*448.
        rows.append(np.column_stack((xy,height)))
    for theta in np.linspace(.069,pi/2.,14):
        xy=edge[:,:2]+out*(11.7+10.3*np.cos(theta))
        rows.append(np.column_stack((xy,np.full(len(xy),448.-10.3*np.sin(theta)))))
    band=np.array(rows)
    verts=np.vstack((panel.reshape(-1,3),band[1:].reshape(-1,3),[0.,0.,437.7]))
    middle=len(verts)-1
    sides=np.vstack((rim,np.arange(n*m,middle).reshape(-1,len(rim))))
    # Cut the return at a rear corner, with its grain set by the mean arc.
    closed=np.hstack((sides,sides[:,:1]))
    length=np.linalg.norm(np.diff(verts[closed],axis=1),axis=-1).mean(axis=0)
    s=np.r_[0.,np.cumsum(length)]
    fall=np.vstack((np.zeros(len(rim)),np.cumsum(np.linalg.norm(np.diff(band,axis=0),axis=2),axis=0)))
    st=np.stack(np.broadcast_arrays(s[None,:],-np.column_stack((fall,fall[:,0]))),axis=-1)

    def patch(grid,uv,flip=False):
        def tiles(data):
            return np.stack((data[:-1,:-1],data[:-1,1:],data[1:,1:],data[1:,:-1]),axis=2)
        faces=tiles(grid).reshape(-1,4)
        chart=tiles(uv).reshape(-1,4,2)
        if flip:
            faces,chart=faces[:,::-1],chart[:,::-1]
        return faces.tolist(),chart.reshape(-1,2)
    top,uv=patch(ids,flat)
    wrap,texture=patch(closed,st,True)
    cap=np.column_stack((sides[-1],np.full(len(rim),middle),np.roll(sides[-1],-1)))
    bottom=verts[cap,:2].reshape(-1,2)
    chart=np.vstack((uv,texture,bottom))/TILE
    surface("Tucked leather",(.001*verts).tolist(),top+wrap+cap.tolist(),chart,mat)
    path=band[37].copy()
    path[:,:2]+=1.27*out
    welt(path,out,mat)
    # Set the button edge by its local annular compression, not a common plane.
    for j,y in enumerate((-ROW,0.,ROW)):
        for i,x in enumerate(np.arange(-2.+.5*(j%2),2.1)*STEP):
            angle=np.arange(96)*pi/48.
            level=float(np.median(span(x+8.6*np.cos(angle),y+8.6*np.sin(angle))))
            profile=[(2.21,-16.),(2.27,-3.2),(6.62,-2.66),(8.64,-1.42),
                     (9.21,-.36),(9.18,.51),(8.77,1.59),(7.58,2.62),
                     (5.29,3.59),(3.17,4.07),(.74,4.31)]
            button=turn("Covered %d.%d"%(j,i),profile,mat,origin=(x,y,level+1.94),count=84)
            button_cover(button,profile,i,j)


def button_cover(obj,profile,i,j):
    # Unwrap the turned cap in meridian distance. A direct XY projection
    # collapses the grain on the steep lower lip and even turns back on itself.
    radii=np.asarray(profile)[::-1,0]
    steps=np.linalg.norm(np.diff(profile,axis=0),axis=1)[::-1]
    arc=np.r_[radii[0],radii[0]+np.cumsum(steps)]
    # Share the unavoidable curvature compression with the hoop direction.
    dist=arc**.77*radii**.23
    dist[-2:]=arc[-2:]
    mesh=obj.data
    count=(len(mesh.vertices)-2)//len(profile)
    theta=2.*pi*np.arange(count)/count
    circle=np.column_stack((np.cos(theta),np.sin(theta)))
    chart=(dist[::-1,None,None]*circle[None,:,:]).reshape(-1,2)
    chart=np.vstack((chart,[[0.,0.],[0.,0.]]))
    ids=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",ids)
    xy=np.array([.38+.193*i,.37+.261*j])+chart[ids]/TILE
    mesh.uv_layers.active.data.foreach_set("uv",xy.ravel().astype(np.float32))


def welt(path,out,mat):
    n=18
    a=np.arange(n)[None,:]*2.*pi/n
    distance=np.linalg.norm(np.diff(np.vstack((path,path[0])),axis=0),axis=1)
    u=np.r_[0.,np.cumsum(distance)]
    cross=np.stack(np.broadcast_arrays(np.cos(a)*out[:,0:1],np.cos(a)*out[:,1:2],np.sin(a)),axis=-1)
    rings=path[:,None,:]+2.19*cross
    i=np.arange(n*len(path)).reshape(len(path),n)
    j=np.roll(i,-1,axis=0)
    faces=np.stack((i,j,np.roll(j,-1,axis=1),np.roll(i,-1,axis=1)),axis=-1)
    uv=np.stack(np.meshgrid(np.linspace(0.,4.38*pi,n+1),u),axis=-1)
    coords=np.stack((uv[:-1,:-1],uv[1:,:-1],uv[1:,1:],uv[:-1,1:]),axis=2)
    surface("Lower welt",(.001*rings).reshape(-1,3).tolist(),faces.reshape(-1,4).tolist(),
            coords.reshape(-1,2)/TILE,mat)
