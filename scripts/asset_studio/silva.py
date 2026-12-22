"""Silva B12: a dried Lunaria truss with actual partitions, rims and a few retained valves."""
from pathlib import Path
from math import pi
import sys,numpy as np,bpy
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from camera_finish import material
from hide import lattice
from lute_wood import strips
from lune import surface
from orbifolia import sweep
from saddler import unit,edging
from worsted import plain
from texture_a019_study import RESOLUTION

ASSET='Silva-B12';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
Q=120;A=np.arange(Q)*2*pi/Q

def finishes(out):
    rng=np.random.default_rng(2765);n=RESOLUTION
    p=(np.arange(n,dtype=np.float32)+.5)/n;x=2*p[None,:]-1.;y=2*p[:,None]-1.
    fine=lattice(rng,492);wide=lattice(rng,30);coarse=lattice(rng,83)
    silk=strips(rng,430,100);trends=strips(rng,123,39)
    ripple=np.cos(2*pi*(146*x+4.8*y+.71*trends+.095*coarse))
    sheen=.61*trends+.20*wide+.20*coarse
    warm=np.array((.870,.837,.747));cool=np.array((.629,.678,.673))
    dye=warm+np.clip(.13+.12*sheen,0,.6)[...,None]*(cool-warm)
    pigment=dye*(1.+(.042*wide+.054*silk+.032*ripple+.019*fine)[...,None])
    w=material(out,'Silver cellulose domain paper',pigment,.40+.034*wide+.068*silk+.023*trends,
       .0070*trends+.0042*wide+.0019*ripple+.0024*silk+.00075*fine,48.)
    P=w.node_tree.nodes['Principled BSDF'];P.inputs['Transmission Weight'].default_value=.27
    P.inputs['IOR'].default_value=1.458;P.inputs['Coat Weight'].default_value=.17;P.inputs['Coat Roughness'].default_value=.325
    P.inputs['Anisotropic'].default_value=.30
    vexp=np.exp(-((np.sin(2*pi*(18*x+1.2*y+.29*wide)))/.258)**2)
    body=(1.+.14*trends-.086*vexp+.026*fine)[...,None]*np.array((.551,.408,.252))
    v=material(out,'Tawny matte fruit valve',body,.681+.059*sheen+.022*vexp,
       .0073*trends-.0043*vexp+.0015*fine,48.)
    v.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.073
    b=np.array((.449,.313,.175))*(1.+.087*wide+.052*silk-.161*np.maximum(0,-fine-.42))[...,None]
    b=material(out,'Dry brown ridged stems',b,.629+.044*sheen+.036*fine,.029*silk+.0102*wide+.0025*fine,31.)
    edge=plain('Dry copper brown replum',(.331,.228,.124),.61)
    seed=plain('Dark flat Lunaria seed',(.223,.126,.072),.596)
    return w,v,b,edge,seed

def curve(p,q,h,k=60):
    t=np.linspace(0.,1.,k)
    return ((1.-t)[:,None]*p+t[:,None]*q+np.sin(pi*t)[:,None]*np.asarray(h))

def strand(name,path,m,r0,r1,n=12):
    # Each taper owns closed geometry; the starting joint falls inside its parent.
    t=unit(np.gradient(path,axis=0));x=unit(np.cross(t,[0,1,0]));y=np.cross(t,x)
    q=np.arange(n)*2*pi/n;v=np.linspace(0,1,len(path))
    r=np.asarray(r0+(r1-r0)*v**.87)
    grain=1.+.089*np.cos(5*q+.61*v[:,None])+.031*np.cos(11*q+.62*v[:,None])
    profile=path[:,None,:]+(r[:,None]*grain)[:,:,None]*(x[:,None,:]*np.cos(q)[None,:,None]+y[:,None,:]*np.sin(q)[None,:,None])
    o=sweep(name,.001*profile,m)
    uv=np.empty((len(o.data.loops),2),np.float32);o.data.uv_layers.active.data.foreach_get('uv',uv.ravel())
    d=np.r_[0.,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
    quads=uv[:(len(path)-1)*n*4].reshape(-1,n,4,2)
    quads[...,1]=np.stack((d[:-1],d[:-1],d[1:],d[1:]),axis=1)[:,None,:]/31.
    quads[...,0]*=2*pi*(r0+r1)*.5/31.
    o.data.uv_layers.active.data.foreach_set('uv',uv.ravel())
    return o

def outline(w,h,q=A):
    shape=1.+.036*np.cos(3*q+.91)+.021*np.sin(5*q-.64)
    return np.c_[.5*w*np.cos(q)*shape,.5*h*np.sin(q)*shape]

def relief(r,q,key):
    return (.59*r*r*np.sin(2*q+.32*key)+.63*r**3*np.cos(3*q-.27*key)+
         .23*r**4*np.sin(8*q+.28*key)+.070*r*np.sin(9*r+.57*key)*np.sin(4*q-.83*r))

def pod_map(C,D,X,N,w,h,r,z,key,valve=0):
    p=outline(w,h)*r
    bow=relief(r,A,key)
    if valve:
        # Valve is thicker where it encloses seeds and meets the native rim
        # at the edge. It is not a colored overlay on the partition.
        bulge=(.34+1.21*max(0,1.-r*r)**1.20)
        bump=.13*np.cos(4*A+.8*key)*max(0,1.-r*r)
        bow=bow+valve*(bulge+bump)
    return C+p[:,0,None]*X+p[:,1,None]*D+(z+bow)[:,None]*N

def lamina(label,C,D,X,N,w,h,key,m,valve=0):
    T=.073 if valve==0 else .106
    radii=np.r_[np.linspace(.026,.92,38),.956,.985,1.]
    v0=[pod_map(C,D,X,N,w,h,r,-T,key,valve) for r in radii]
    v1=[pod_map(C,D,X,N,w,h,r,T,key,valve) for r in radii[::-1]]
    o=sweep(label,np.array(v0+v1)*.001,m)
    U=np.concatenate([outline(w,h)*r for r in np.r_[radii,radii[::-1]]],axis=0)
    U=np.vstack((U,[[0,0],[0,0]]))
    k=np.empty(len(o.data.loops),np.int32);o.data.loops.foreach_get('vertex_index',k)
    o.data.uv_layers.active.data.foreach_set('uv',(.5+U[k]/np.array((w*1.025,h*1.025))).ravel().astype(np.float32))
    return o

def rim(label,p,N,m,rad=.355):
    F=[];uv=[];K=12
    t=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
    X=unit(np.cross(N,t));Y=np.cross(t,X)
    ang=np.arange(K)*2*pi/K
    # Nonidentical slender attached outlines; these are actual fibres, not opacity decals.
    rr=rad*(.65+.35*np.cos(A+.77)**2)
    v=(p[:,None,:]+rr[:,None,None]*(X[:,None,:]*np.cos(ang)[None,:,None]+Y[:,None,:]*np.sin(ang)[None,:,None])).reshape(-1,3)
    for i in range(len(p)):
        j=(i+1)%len(p)
        for a in range(K):
            b=(a+1)%K;F.append((i*K+a,i*K+b,j*K+b,j*K+a))
            uv.extend(((i/Q,a/K),(i/Q,(a+1)/K),((i+1)/Q,(a+1)/K),((i+1)/Q,a/K)))
    return surface(label,(v*.001).tolist(),F,uv,m)

def seed(label,P,D,X,N,wh,m):
    a=np.linspace(.018,pi-.018,29);q=np.arange(32)*2*pi/32
    r=(np.cos(q)[:,None]*D+np.sin(q)[:,None]*X*.79)*wh
    rings=P+np.cos(a)[:,None,None]*N[None,None,:]*.66+np.sin(a)[:,None,None]*r[None,:,:]
    return sweep(label,rings*.001,m)

def truss(mats):
    silk,valve,bark,edge,sm=mats
    rng=np.random.default_rng(558)
    t=np.linspace(0,1,185);z=370.*t
    S=np.c_[-11.*np.sin(pi*t)+35.*t*t,7.*np.sin(1.46*pi*t)-11*t,z]
    strand('Main dried cut raceme',S,bark,2.53,1.02)
    stems=[(.36,(-57,-8,192)),(.473,(74,9,229)),(.562,(-49,15,261)),(.649,(83,-6,293)),(.727,(-43,-14,324)),(.812,(59,-2,343)),(.875,(-15,-6,369))]
    count=0
    for i,(z0,B) in enumerate(stems):
        j=int((len(S)-1)*z0);D=np.array(B,dtype=float);h=np.array([(-1 if D[0]<0 else 1)*4.,1.8*np.sin(i),-5.6])
        paths=curve(S[j],D,h,82);strand('Secondary dried raceme %02d'%i,paths,bark,1.47 if i<3 else 1.23,.63)
        for k in range(3):
            u=int((len(paths)-1)*(.58+.187*k));P=paths[u]
            mx=(-1 if D[0]<0 else 1)
            step=np.array((mx*(14.8+16.2*k)+1.3*np.sin(i),-10.2+10.3*k+4.2*np.sin(i+2*k),7.5+4*k-7*np.cos(i*.65)))
            if count==2:step+=np.array((-17.5,-8.1,-13.6))
            if count==20:step+=np.array((-19.5,7.0,10.0))
            end=P+step;T=curve(P,end,np.array([mx*1.72,1.8*np.sin(k),3.3]),65)
            U=unit(T[-1]-T[-3]+np.array([0.,0.,1.36]))
            N=unit(np.cross(U, np.cross(np.array([rng.uniform(-.49,.53),-1.,rng.uniform(-.22,.55)]),U)))
            X=unit(np.cross(U,N))
            w,h=rng.uniform(27.7,36.1),rng.uniform(39.6,49.4)
            shape=outline(w,h);base=3*Q//4
            C=T[-1]-(shape[base,1]+.46)*U-shape[base,0]*X-relief(1.,A,count)[base]*N
            # The pedicel continues just into the replum; the distal point remains dry.
            strand('Pedicel %02d'%count,T,bark,.77,.38)
            lamina('Persistent silver septum %02d'%count,C,U,X,N,w,h,count,silk)
            p=pod_map(C,U,X,N,w,h,1.,0.,count)
            rim('Closed papery replum %02d'%count,p,N,edge)
            if count in (2,9,14,19):
                for side in ((-1,1) if count in (2,14) else (1,)):
                    ob=lamina('Retained dull valve %02d %s'%(count,side),C,U,X,N,w*.999,h*.999,count,valve,side)
                if count in (9,19):
                    # The seed remains on the inner valve surface, never scattered
                    # on the exposed reflective central partition.
                    for n in range(2):
                        X0=(-1 if n==0 else 1)*w*.18;Y0=h*(-.10+.16*n)
                        p=C+X0*X+Y0*U+1.32*N
                        seed('Flat seed retained by valve %02d %d'%(count,n),p,U,X,N,2.35+(.18*n),sm)
            count+=1
    print('SILVA POD COUNT',count,flush=True)

def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);marker=ROOT/'.gitignore'
    if not marker.exists():marker.write_text('*\n',encoding='ascii')
    if marker.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC';truss(finishes(out))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
