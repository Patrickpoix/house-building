"""Vela T07, warm flax ticking lumbar cushion with welt and a recessed closed zip."""
from pathlib import Path
from math import pi
import sys, numpy as np,bpy
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from orbifolia import sweep
from saddler import arc,unit,edging
from lune import surface
from camera_finish import material
from hide import lattice
from worsted import plain
from ocellus import Batch
from texture_a019_study import RESOLUTION

ASSET='Vela-T07';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
TILE=128.
A0=3.985;A1=5.455
SKIN_NAMES=('Striped sewn upper cover','Striped sewn lower cover')

def smooth(x):
    x=np.clip(x,0.,1.);return x*x*(3.-2.*x)

def zip_span(a):
    a=a%(2*pi)
    return smooth((a-A0+.065)/.099)*smooth((A1+.065-a)/.099)

def outline(a):
    ca,sa=np.cos(a),np.sin(a)
    n=(abs(ca)**3.05+abs(sa)**3.05)**(-1/3.05)
    x=259.5*ca*n*(1.-.015*np.cos(2*a+.55))+.93*np.cos(3*a+.64)
    y=154.0*sa*n*(1.+.021*np.sin(2*a-.27))+.90*np.sin(3*a+.76)
    z=45.0+2.42*np.sin(2*a+.28)+1.52*np.sin(3*a-.52)+.83*np.sin(5*a+.75)
    return np.stack((x,y,z),axis=-1)

def outward(a):
    d=outline(a+.0004)-outline(a-.0004)
    return unit(np.stack((d[...,1],-d[...,0],0.*d[...,2]),axis=-1))

def panel(t,a,top,lining=False):
    t,a=np.broadcast_arrays(np.asarray(t),np.asarray(a));q=outline(a);m=zip_span(a)
    side=1. if top else -1.
    center=np.array((-7.5,3.9));xy=q[...,:2]*t[...,None]+center*(1.-t[...,None])**2
    f=np.maximum(1.-t**(3.57 if top else 2.73),0.)**.67
    h=(65.5 if top else 42.0)+(5.1 if top else 2.9)*np.cos(a+(.48 if top else -.93))*t+1.2*np.sin(3*a+.64)*t*t
    w1=np.sin(18*a+4*t+1.30*np.sin(5*a+.42))+ .38*np.sin(34*a-7.9*t-.92)
    w2=np.sin(33*a+8.32*t+1.6*np.cos(3*a-.1))
    ripple=(1.68*w1+.84*w2)*np.exp(-((t-.911)/.080)**2)*np.minimum((1.-t)*22,1.)*(.47+.53*np.sin(2*a+.25)**2)
    z=45.+(q[...,2]-45.)*t*t+side*(.28+.82*m+f*h+ripple)
    if not top:
        # Subtle settled underside rather than a sphere balancing on one point.
        z=1.2+np.maximum(z-1.2,0.)*(1.-.82*np.exp(-(t/.39)**4))
    if lining:
        xy-=.14*outward(a)[...,:2]*t[...,None]**3
        z-=side*.80
    return np.concatenate((xy,z[...,None]),axis=-1)

def linen(out):
    n=RESOLUTION;g=(np.arange(n,dtype=np.float32)+.5)/n;u=g[None,:];v=g[:,None]
    rng=np.random.default_rng(2138)
    normal=lattice(rng,571);fiber=lattice(rng,149);fiber2=lattice(rng,241);slub=lattice(rng,51)
    a=168*u+.083*np.sin(2*pi*v)+.065*slub;b=178*v+.071*np.cos(2*pi*u)+.056*fiber
    pa=np.mod(a,1.)-.5;pb=np.mod(b,1.)-.5
    wa=np.exp(-(pa/.36)**4);wb=np.exp(-(pb/.35)**4)
    h=.5+.5*np.cos(pi*(np.floor(a)+np.floor(b)))
    warp=wa*(.045+.058*h);weft=wb*(.045+.054*(1.-h))
    grain=np.maximum(warp,weft)+.0048*fiber+.0021*normal
    face=1.+.096*(warp+weft-.115)+.032*slub+.026*fiber+.018*fiber2+.014*normal-.158*(1.-(wa*.71+wb*.45).clip(0,1))
    # Three warm-brown warp groups with a cream pinline, deliberately not a printed stripe.
    middle=np.exp(-((u-.237)/.0184)**6);side=np.exp(-((u-.204)/.0057)**6)+np.exp(-((u-.271)/.0057)**6)
    brace=np.minimum(middle+side,.97)*(.79+.20*(warp>weft))
    cloth=np.array((.796,.696,.554),dtype=np.float32)
    stripe=np.array((.490,.327,.243),dtype=np.float32)
    col=face[...,None]*(cloth+brace[...,None]*(stripe-cloth))
    fabric=material(out,'Vela dyed warp oat flax ticking',col,.732+.031*slub+.032*fiber-.043*brace,grain,TILE)
    seam_col=face[...,None]*np.array((.715,.604,.461),dtype=np.float32)
    seam=material(out,'Vela neutral bias welt and zip tape',seam_col,.746+.028*slub+.042*fiber,grain,TILE)
    return fabric,seam

def cover(top,m):
    a=np.broadcast_to(np.arange(480)[None,:]*2*pi/480,(101,480))
    t=np.broadcast_to((1.-(1.-np.linspace(.009,1,101))**1.86)[:,None],a.shape)
    skin=panel(t,a,top);inner=panel(t,a,top,True)
    split=(inner,skin[::-1]) if top else (skin,inner[::-1])
    o=sweep(SKIN_NAMES[0 if top else 1],np.concatenate(split,axis=0)*.001,m)
    # Use actual radial cloth arc length to retain yarn scale near the
    # cusped boxing edge, keeping the upper/lower fabric stripes in register.
    S=np.vstack((np.zeros((1,a.shape[1])),np.linalg.norm(np.diff(skin,axis=0),axis=2).cumsum(axis=0)))
    h=(S/S[-1])[...,None]
    xy=skin[0:1,:,:2]*(1.-h)+skin[-1:,:,:2]*h
    v=np.concatenate((xy,xy[::-1]),axis=0)
    v=v.reshape(-1,2);v=np.vstack((v,xy[0].mean(axis=0),xy[0].mean(axis=0)))
    ix=np.empty(len(o.data.loops),np.int32);o.data.loops.foreach_get('vertex_index',ix)
    uv=v[ix]/TILE+np.array((.738,.27))
    o.data.uv_layers.active.data.foreach_set('uv',uv.ravel().astype(np.float32))
    return o

def welded_edge(m):
    q=np.linspace(A1,A0+2*pi,789)
    n=outward(q);p=outline(q)+.35*n
    d=arc(p);r=1.31+.71*smooth(np.minimum(d,d[-1]-d)/8.0)
    welt=edging('Bias-cut welt around uninterrupted seams',p,n,r[:,None,None],m,16)
    # Use real welt arc length and circumference instead of arbitrary UV rows.
    N=16
    loops=welt.data.uv_layers.active.data
    uv=np.empty((len(loops),2),np.float32);loops.foreach_get('uv',uv.ravel())
    along=arc(p);face=uv[:(len(p)-1)*N*4].reshape(-1,N,4,2)
    face[...,1]=np.stack((along[:-1],along[:-1],along[1:],along[1:]),axis=1)[:,None,:]/TILE
    face[...,0]*=2*pi*2.02/TILE
    loops.foreach_set('uv',uv.ravel())

def zipper(m):
    a=np.linspace(A0-.09,A1+.09,330);base=outline(a);n=outward(a)
    strip=base-3.02*n;normal=np.array((0,0,1.))
    dark=plain('Recessed warm-grey nylon closure',(0.243,.174,.123),.67)
    bronze=plain('Satin antique bronze slider',(.438,.291,.169),.33)
    bronze.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.78
    for sign in (-1,1):
        z=base+.14*n;z[:,2]+=sign*1.38
        edging('Folded seam lip '+str(sign),z,n,.86,m,14)
        # A real narrow flat tape has depth and bolts under its own seam,
        # rather than a dark decal or disconnected teeth.
        R=np.linspace(0,2*pi,20,endpoint=False)
        points=strip.copy();points[:,2]+=sign*1.30
        rings=points[:,None,:]+.84*np.cos(R)[None,:,None]*n[:,None,:]+1.49*np.sin(R)[None,:,None]*normal
        sweep('Recessed woven tape '+str(sign),rings[:,::-1,:]*.001,m)
        # Separate internal sewn flange meets the fabric's true inner skin.
        # Limit the endpoint to the fabric thickness, not to the exterior.
        sew_t=1.-4.01/np.einsum('ij,ij->i',base,n)
        landing=panel(sew_t,a,sign>0,True);landing[:,2]+=sign*.31
        middle=.5*(landing+points);long=.5*(landing-points)
        T=unit(np.gradient(middle,axis=0));short=.137*unit(np.cross(T,long))
        bridge=middle[:,None,:]+long[:,None,:]*np.cos(R)[None,:,None]+short[:,None,:]*np.sin(R)[None,:,None]
        sweep('Inner sewn zipper flange '+str(sign),bridge*.001,m)
    d=arc(base);full=d[-1]
    def point(r):
        return np.stack([np.interp(r,d,base[:,i]) for i in range(3)],axis=-1)
    s=np.arange(8.,full-9.,2.62);q=np.linspace(0,1,13)
    out=Batch();K=8
    for sign in (-1,1):
        for value in s+(1.31 if sign>0 else 0.):
            rr=value+1.0*q
            p=point(rr);ang=np.interp(rr,d,a);norm=outward(ang)
            p-=(2.30+.16*np.sin(pi*q))[:,None]*norm
            p[:,2]+=sign*(1.41-1.61*np.sin(pi*q)**5.25)
            t=unit(np.gradient(p,axis=0));aa=unit(np.cross(norm,t));bb=np.cross(t,aa)
            phi=np.arange(K)*2*pi/K;pts=(p[:,None,:]+.295*(aa[:,None,:]*np.cos(phi)[None,:,None]+bb[:,None,:]*np.sin(phi)[None,:,None])).reshape(-1,3)
            f=[[j*K+k,j*K+(k+1)%K,(j+1)*K+(k+1)%K,(j+1)*K+k] for j in range(len(q)-1) for k in range(K)]
            f.extend([list(range(K-1,-1,-1)),list(range(len(pts)-K,len(pts)))])
            uv=[(i%K/K,i//K/(len(q)-1)) for face in f for i in face]
            out.record(pts,f,[0]*len(f),uv)
    out.finish('Interleaving recessed zipper nylon coils',[dark])
    # Slider and original open-eye flat pull, each physically connected around hinge.
    ctr=point(full-14.4);ang=float(np.interp(full-14.4,d,a));N=outward(ang);t=np.array((-N[1],N[0],0.))
    loc=ctr-.16*N
    x=np.linspace(-4.3,4.3,25);u=np.arange(18)*2*pi/18
    widths=.89+1.85*(1.-(x/4.4)**2)**.64
    route=loc+x[:,None]*t
    loops=route[:,None,:]+widths[:,None,None]*(np.cos(u)[None,:,None]*N+.50*np.sin(u)[None,:,None]*normal)
    sweep('Closed-fitted satin bronze slider',loops[:,::-1,:]*.001,bronze)
    q=np.arange(120)*2*pi/120;C=loc+5.8*N+.28*normal
    path=C+2.4*np.cos(q)[:,None]*t+5.6*np.sin(q)[:,None]*N+.93*np.sin(q)[:,None]*normal
    path=np.r_[path,path[:1]]
    # Closed toroidal eye with continuous rings. No coincident cap pair.
    v=unit(np.roll(path[:-1],-1,axis=0)-np.roll(path[:-1],1,axis=0));a0=unit(np.cross(v,normal));a1=np.cross(v,a0)
    k=14;f=np.arange(k)*2*pi/k
    ring=path[:-1,None,:]+.71*np.cos(f)[None,:,None]*a0[:,None,:]+.48*np.sin(f)[None,:,None]*a1[:,None,:]
    Q=len(ring);F=[];UV=[]
    for i in range(Q):
        for j in range(k):
            h=(j+1)%k;o=(i+1)%Q
            F.append((i*k+j,i*k+h,o*k+h,o*k+j))
            UV.extend(((i/Q,j/k),(i/Q,(j+1)/k),((i+1)/Q,(j+1)/k),((i+1)/Q,j/k)))
    surface('Open eye bronze pull',(.001*ring.reshape(-1,3)).tolist(),F,UV,bronze)
    print('ZIP coils',2*len(s),flush=True)

def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);marker=ROOT/'.gitignore'
    if not marker.exists():marker.write_text('*\n',encoding='ascii')
    if marker.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    fabric,seam=linen(out);cover(True,fabric);cover(False,fabric);welded_edge(seam);zipper(seam)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
