"""Luma-B11, original Hoya carnosa trained on an ash oval above a cream stoneware pot."""
from pathlib import Path
from math import pi,cos,sin
import sys,bpy,bmesh,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from hoya_shape import leaf,petalmesh,unit
from kestrel import profile
from iron_clay import glaze
from camera_finish import material
from hide import lattice
from ocellus import Batch,sweep
from glove_sewing import bound_loop
from worsted import plain
ASSET='Luma-B11';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def paints(out):
    rng=np.random.default_rng(281);n=2048;t=(np.arange(n,dtype=np.float32)+.5)/n;x=t[None,:];y=t[:,None]
    a=lattice(rng,155);m=lattice(rng,737);b=lattice(rng,39)
    central=np.exp(-((y-.5)/.018)**2);theta=np.abs(y-.5);edge=np.abs(y-.5)*2
    vf=np.maximum(0.,np.cos(2*pi*(7.8*x-4.42*theta+.24*theta*theta+.05*b)))**12*np.clip(.95-edge,0,1)
    speck=np.clip((m-.24)*3,0.,1)*(.74+.19*a)
    ton=(.80+.16*a+.07*b+.04*m+.144*central+.078*vf+.08*speck)
    mats=[]
    for H in [[.089,.235,.071],[.157,.288,.113],[.072,.190,.062]]:
        v=material(out,'Wax leaf lamina '+str(len(mats)),ton[...,None]*np.array(H),.343+.041*m-.034*central,
            .0248*central+.011*vf+.003*m+.006*b,59.)
        v.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.16
        back=material(out,'Lighter leaf reverse '+str(len(mats)),ton[...,None]*np.array(H)*np.array([1.22,1.18,1.16]),.577+.04*m,.052*central+.016*vf+.005*m,59.)
        mats.extend([v,back])
    bloom=plain('Shell-pink wax corolla',(.913,.643,.656),.357);bloom.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.20
    crown=plain('Warm ivory corona',(.949,.793,.628),.292);center=plain('Burgundy inner crown',(.482,.070,.105),.363)
    return mats,[bloom,crown,center]
def hoop(theta):
    t=np.asarray(theta);return np.stack([105.3*np.sin(t),.95*np.sin(3*t+.3),239.+140.3*np.cos(t)],axis=-1)
def vine(t,phase=0.):
    t=np.asarray(t);p=hoop(t);dia=5.82+.63*np.sin(1.9*t+phase)
    n=np.stack([np.sin(t),0.*t,np.cos(t)],axis=-1);v=np.stack([0.*t,np.ones_like(t),0.*t],axis=-1)
    twist=7.13*t+phase;p+=dia[:,None]*(np.cos(twist)[:,None]*n+np.sin(twist)[:,None]*v)
    return p
def blooming(o,n,blooms,stem,rng,side):
    buds=[];N=unit(n);U=unit(np.cross(N,[1.,.05,0.]));V=np.cross(N,U)
    g=Batch();f=Batch()
    rr=[(0.,1),(8.1,5),(16.4,10),(23.2,12)]
    for k,(r,c) in enumerate(rr):
        for j in range(c):
            phi=(j+.41*(k%2))*2*pi/c;d=cos(phi)*U+sin(phi)*V
            dest=o+d*r+N*(31.-.021*r*r);curve=np.linspace(0,1,19);y=unit(.76*N+.47*d);m=unit(np.cross(y,[.86,.16,.27]))
            a=o+(dest+y*.51-o)*curve[:,None]+N*(np.sin(pi*curve)*1.5)[:,None]
            sweep(g,a,np.linspace(.621,.30,len(a)),np.linspace(.56,.24,len(a)),7)
            petalmesh(f,dest,y,m,7.45+rng.uniform(-.44,.39),1.93,5,0)
            petalmesh(f,dest+y*1.27,y,m,3.70+rng.uniform(-.18,.23),2.19,5,1)
            petalmesh(f,dest+y*2.52,y,m,1.72,1.18,5,2)
    g.finish('Flower pedicel fan '+side,[stem]);f.finish('Two-tier wax corolla and corona '+side,blooms)
def substrate(mat,body):
    from mathutils import Vector
    from glove_web import source_bvh
    ref=source_bvh(body)
    rng=np.random.default_rng(2017);kind=[mat,plain('Fine tan bark inclusions',(.212,.109,.049),.83),plain('Light pumice specks',(.354,.296,.220),.83)]
    b=Batch()
    from ocellus import sweep
    for j in range(490):
        t=rng.uniform(0,2*pi);r=62.*rng.random()**.5;x,y=r*cos(t),r*sin(t)
        hit=ref.ray_cast(Vector((x*.001,y*.001,.090)),Vector((0.,0.,-1.)),.031)[0]
        if hit is None:raise ValueError('bark axis outside substrate')
        z=1000.*hit.z-.12
        a=rng.uniform(0,2*pi);le=rng.uniform(1.35,6.48)*(1.0 if j%5 else .66);w=rng.uniform(.44,1.38)
        p=np.array([x,y,z]);dir=np.array([cos(a),sin(a),rng.uniform(-.116,.116)])
        sz=np.linspace(-.5,.5,5);rr=w*np.array([.37,.94,1.,.80,.29]);previous=len(b.mi)
        sweep(b,p+sz[:,None]*dir*le,rr,rr*.63,6);chosen=2 if j%21==3 else (1 if j%5==3 else 0)
        b.mi[previous:]=[chosen]*(len(b.mi)-previous)
    b.finish('Bark flecks actually embedded in soil',kind)
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('save large parts locally')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    m,blooms=paints(out);cream=glaze(out,'cream')
    P=[(0,1.8,1),(44,1.7,1),(48.1,1.72,1),(54.0,.6,1),(60.2,.8,1),(61.9,3.38,1),(65.9,8.31,1),(68.4,13.7,0),
        (70.5,24.7,0),(71.4,41.1,0),(72.3,67.0,0),(74.0,84.4,0),(73.6,89.,0),(72.1,90.12,0),
        (69.2,90.1,0),(67.4,87.4,0),(66.,70.2,0),(65.3,40.3,0),(62.6,18.5,0),(57.4,12.4,0),(39.6,10.7,0),(0.,10.24,0)]
    profile('Ivory ceramic growing pot',P,cream)
    rng2=np.random.default_rng(760);a=lattice(rng2,23);b=lattice(rng2,209);c=lattice(rng2,682)
    v=np.array([.079,.044,.024]);soilclr=(1+.29*a+.21*b+.15*c)[...,None]*v
    mix=material(out,'Matte soil and bark fines',soilclr,.817+.071*b-.024*c,.087*b+.049*c+.038*a,132.)
    loam=profile('Loam and bark bed',[(0.,61.8,0),(59.9,61.8,0),(66.01,64.9,0),(65.60,72.1,0),(59.4,72.5,0),(39.2,73.3,0),(0.,73.03,0)],[mix,mix]);
    for vertex in loam.data.vertices:
        x,y,z=np.array(vertex.co)*1000.
        if z>71.95:
            w=np.clip((z-71.95)/.39,0,1);r=(x*x+y*y)**.5
            f=.35*sin(.13*x+.09*y)+.29*cos(.23*x-.11*y)+.19*sin(.34*x+.63*y)+.14*cos(.85*x+.53*y)
            if r<67.:vertex.co.z+=.001*f*w
    loam.data.update();substrate(mix,loam)
    wooden=plain('Warm smoke-tinted ash training bow',(.369,.253,.137),.54)
    q=np.linspace(-2.48,2.48,350);frame=hoop(q)
    def run(a,b,c,d):
        t=np.linspace(0,1,37)[:,None];v=1.-t
        return v**3*a+3*v*v*t*b+3*v*t*t*c+t**3*d
    left=run(np.array([-49.1,.8,64.8]),np.array([-49.15,.8,86.2]),frame[0]+[8.,0,-15.],frame[0]);right=run(frame[-1],frame[-1]+[-8.,0,-15.],np.array([49.9,1.1,86.6]),np.array([49.2,1.2,64.8]));frame=np.vstack([left[:-1],frame,right[1:]])
    g=Batch();sweep(g,frame,np.full(len(frame),4.37),np.full(len(frame),4.16),13);g.finish('Upright ash training bow',[wooden])
    bth=plain('Living pale green vine',(.147,.221,.070),.52);leafs=Batch();stems=Batch();rng=np.random.default_rng(941)
    for i,phase in enumerate([0.46,3.66]):
        a=np.linspace(-2.36,2.35,290);a=a if not i else a[::-1];x=vine(a,phase);sgn=-1 if not i else 1
        path=np.vstack([run(np.array([sgn*45.4,-3.7+i*9.2,64.1]),np.array([sgn*46.8,-3.7+i*9.2,92.]),
                              x[0]+[-sgn*10.7,0.,-21.9],x[0])[:-1],x])
        sweep(stems,path,np.linspace(2.28,1.32,len(path)),np.linspace(2.15,1.18,len(path)),12)
        for j,t in enumerate(np.linspace(-1.98,2.09,13)+rng.uniform(-.053,.074,13)):
            p=vine(np.array([t]),phase)[0];p1=vine(np.array([t-.004,t+.004]),phase);td=unit(p1[1]-p1[0]);k=np.array([cos(1.4*t+.83*i),sin(1.4*t+.83*i),.22])
            U=unit(k-k.dot(td)*td)
            for side in [-1,1]:
                z=unit(U*side+td*.24+np.array([0.,0.,.22]))
                avoid=i==1 and ((j==3 and side<0) or (j in [9,10] and side>0))
                if avoid:z=unit(z*.655+np.cross(td,z)*(.701 if j!=10 else -.701)+td*.18)
                if i==1 and j==3 and side<0:z=unit(np.array([-.09,-1.,.20])+td*.15)
                L=rng.uniform(30.,61.)*(.81+.19*sin((t+2.)*.75));W=L*rng.uniform(.37,.53)
                if avoid:L*=.91;W*=.91
                if i==1 and j==3 and side<0:L*=.84;W*=.88
                lead=p+z*rng.uniform(5.9,7.9)
                sweep(stems,np.linspace(p,lead+z*.6,13),np.linspace(.89,.62,13),np.linspace(.81,.52,13),7)
                leaf(leafs,lead,z,np.cross([.13,.01,1.],z),L,W,rng.uniform(1.7,3.9),int(rng.integers(0,3))*2)
    stems.finish('Stem system and opposite petioles',[bth]);leafs.finish('Rigid fleshy paired leaves',m)
    for kk,(t,sig,ph) in enumerate([(1.03,-1,3.66),(-.77,1,.46)]):
        p=vine(np.array([t]),ph)[0];ped=p+[17.*sig,-34.,-12.];so=Batch();sweep(so,np.linspace(p,ped,26),np.linspace(.98,.81,26),np.linspace(.96,.78,26),7);so.finish('Persistent flower spur '+str(kk+1),[bth])
        blooming(ped,[.17*sig,-.887,-.35],blooms,bth,rng,str(kk+1))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
