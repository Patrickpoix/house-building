"""A clipped, anisotropic juice-sac section field. No source photographs and no copied meshes."""
from math import pi
import numpy as np
def clip(poly,n,b):
    if not len(poly):return poly
    d=poly@n-b;inside=d<=1e-8
    if inside.all():return poly
    if not inside.any():return np.empty((0,2))
    out=[]
    for i in range(len(poly)):
        j=(i+1)%len(poly)
        if inside[i]:out.append(poly[i])
        if inside[i]!=inside[j]:out.append(poly[i]+d[i]/(d[i]-d[j])*(poly[j]-poly[i]))
    return np.array(out)
def smooth_poly(p):
    q=np.roll(p,-1,axis=0);return np.stack((p*.84+q*.16,p*.16+q*.84),axis=1).reshape((-1,2))
def signedarea(p):return .5*np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
def polygon_cells(poly,rng,axis):
    # Bring each wedge into a radial/tangential frame. Sites are compressed in the radial
    # distance metric, then the true cut outline is clipped back in world millimetres.
    along=np.array([np.cos(axis),np.sin(axis)]);across=np.array([-along[1],along[0]])
    transform=np.column_stack((along*.57,across));inv=np.linalg.inv(transform);q=poly@transform
    qmin=q.min(0);qmax=q.max(0);h=1.71;dy=1.63;pts=[]
    for row,y in enumerate(np.arange(qmin[1]-2*h,qmax[1]+2*h,dy)):
        for x in np.arange(qmin[0]-2*h,qmax[0]+2*h,h):
            pts.append([x+(row%2)*h*.5+rng.uniform(-.32,.32)*h,y+rng.uniform(-.31,.31)*dy])
    pts=np.array(pts);prefix=rng.uniform(0,2*pi)
    pts[:,1]+=.39*np.sin(pts[:,0]*.39+prefix)+.28*np.sin(pts[:,1]*.46+pts[:,0]*.13)
    cells=[]
    for i,s in enumerate(pts):
        dist=np.sum((pts-s)**2,axis=1);nb=np.argsort(dist)[1:19];cell=q
        for j in nb:
            v=pts[j]-s;cell=clip(cell,v,.5*(pts[j]@pts[j]-s@s))
            if len(cell)<3:break
        if len(cell)<3:continue
        cell=cell@inv
        if signedarea(cell)<0:cell=cell[::-1]
        area=signedarea(cell)
        if area<.26:continue
        # Smoothing the corner, not the whole mesh, leaves sap-filled groups touching
        # visually without doubling an entire contact plane between two transparent shells.
        poly2=smooth_poly(cell);c=poly2.mean(0);shrink=rng.uniform(.984,.997)
        cells.append((c,c+(poly2-c)*shrink,area))
    return cells
def rough_skin(out):
    from hide import lattice
    from camera_finish import material
    rng=np.random.default_rng(166);n=2048;s=(np.arange(n,dtype=np.float32)+.5)/n
    x=s[None,:]*105.;y=s[:,None]*105.;coarse=lattice(rng,13);fine=lattice(rng,615)
    # Tiled jittered gland mouths, varying in size and tone rather than uniform noise.
    N=103;gx=x*N/105;gy=y*N/105;i=np.floor(gx).astype(int);j=np.floor(gy).astype(int)
    ux=gx-i;uy=gy-j;points=rng.uniform(.12,.88,(N,N,2)).astype(np.float32)
    rad=rng.uniform(.12,.31,(N,N)).astype(np.float32);dist=np.full((n,n),12.,np.float32)
    for dj in [-1,0,1]:
        for di in [-1,0,1]:
            ij=points[(j+dj)%N,(i+di)%N];rr=rad[(j+dj)%N,(i+di)%N]
            d=((di+ij[...,0]-ux)**2+(dj+ij[...,1]-uy)**2)/rr**2;dist=np.minimum(dist,d.astype(np.float32))
    pit=np.exp(-1.15*dist);collar=np.exp(-((np.sqrt(dist)-1.24)/.34)**2)
    ochre=np.array([.791,.639,.238],np.float32);lime=np.array([.611,.618,.231],np.float32)
    mix=np.clip(.28+.31*coarse+.1*lattice(rng,47),0.,.83)
    c=(ochre+(lime-ochre)*mix[...,None])*(1.-.09*pit+.028*collar+.021*fine)[...,None]
    return material(out,'Citron yellow flavedo',c,.472+.069*fine-.051*collar,-.078*pit+.016*collar+.0048*fine,105.)
def pith(out):
    from hide import lattice
    from camera_finish import material
    rng=np.random.default_rng(529);foam=lattice(rng,672);coarse=lattice(rng,78)
    holes=np.clip((foam-.53)*1.8,0,1)**1.4;walls=np.maximum(-foam-.42,0)
    c=np.array([.872,.790,.635])*(1.-.16*holes+.031*walls+.045*coarse)[...,None]
    return material(out,'Warm white porous albedo',c,.738+.071*foam,-.076*holes+.014*walls+.008*coarse,89.)

def skin_of_sac(out):
    from hide import lattice
    from lute_wood import strips
    from texture_a019_study import save_image
    n=2048;s=(np.arange(n,dtype=np.float32)+.5)/n;v=s[:,None];u=s[None,:]
    rng=np.random.default_rng(533);b=lattice(rng,43);a=strips(rng,195,570);c=lattice(rng,271)
    fibril=np.sin(2*pi*(97*v+.76*np.sin(8*u)+1.2*b))*.5+.5
    r=np.clip(.265+.055*b+.031*c+.021*fibril,.16,.38)
    h=.0028*a+.00175*fibril+.0034*c;dy,dx=np.gradient(h,81./n)
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return save_image('Glassy pulp surface roughness',r,True,output=out,pack=True),save_image('Glassy pulp film normals',.5+.5*normal,True,output=out,pack=True)

def pigment_field(out):
    from hide import lattice
    from texture_a019_study import save_image
    n=2048;rng=np.random.default_rng(1008);q=((np.arange(n,dtype=np.float32)+.5)/n-.5)*175.
    x=q[None,:];y=q[:,None];r=np.hypot(x,y);a=np.arctan2(y,x)
    cl=.46*lattice(rng,12)+.34*lattice(rng,34)+.20*lattice(rng,122)
    t=np.clip(.46+.54*cl+.105*np.sin(5*a+.044*r)+.084*np.cos(2*a-.074*r)+.09*np.exp(-(r/17.)**2),0,1)
    light=np.array([.886,.345,.243],np.float32);dark=np.array([.502,.091,.089],np.float32)
    c=(dark+(light-dark)*t[...,None])*(1.+.047*lattice(rng,426))[...,None]
    return save_image('Pomelo juice cloud',np.clip(c,0,1),False,output=out,pack=True)
