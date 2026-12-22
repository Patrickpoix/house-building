"""Fallow M05 original hand mill: oiled ash, warm metal, open hopper and a real drawer."""
from pathlib import Path
from math import pi
import sys, numpy as np,bpy
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from camera_finish import material
from hide import lattice
from lute_wood import strips
from lune import surface
from orbifolia import sweep
from tarn import rail
from worsted import plain
from oat_flax import blonde_ash

ASSET='Fallow-M05';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
N=320;A=np.arange(N)*2*pi/N

def rest(x,y,z,r,power=4.1,C=(0,0)):
    X=np.cos(A);Y=np.sin(A);j=(abs(X)**power+abs(Y)**power)**(-1./power)
    d=(1.-r)+r*j
    return np.c_[x*X*d+C[0],y*Y*d+C[1],np.full(N,z)]

def circle(r,z,C=(0,0),shift=0.):
    return np.c_[r*np.cos(A+shift)+C[0],r*np.sin(A+shift)+C[1],np.full(N,z)]

def tube(label,rings,mat):
    """One solid shell with a genuinely open passage; close around the path, not the bore."""
    K=len(rings[0]);M=len(rings);F=[];uv=[]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.concatenate((rings,rings[:1]),axis=0),axis=0),axis=2).mean(1))]
    for i in range(M):
        q=(i+1)%M
        for j in range(K):
            h=(j+1)%K
            F.append((i*K+j,i*K+h,q*K+h,q*K+j))
            uv.extend(((j/K,arc[i]/51.),((j+1)/K,arc[i]/51.),((j+1)/K,arc[i+1]/51.),(j/K,arc[i+1]/51.)))
    return surface(label,(.001*np.asarray(rings).reshape(-1,3)).tolist(),F,uv,mat)

def block(name,L,C,bevel,mat,grain):
    bpy.ops.mesh.primitive_cube_add(size=1,location=np.asarray(C)*.001);o=bpy.context.object;o.name=name
    o.dimensions=np.asarray(L)*.001;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    b=o.modifiers.new('Rounded solid edges','BEVEL');b.width=bevel*.001;b.segments=5
    bpy.ops.object.modifier_apply(modifier=b.name);o.data.materials.append(mat)
    layer=o.data.uv_layers.active;xyz=np.asarray([tuple(v.co) for v in o.data.vertices])*1000.
    for f in o.data.polygons:
        g=int(np.argmax(abs(np.array(tuple(f.normal)))))
        axes=[k for k in range(3) if k!=g]
        # Keep the long axis of the board in the long grain direction where possible.
        grain_axis=grain if grain in axes else axes[-1];cross=next(k for k in axes if k!=grain_axis)
        for i in f.loop_indices:
            x=xyz[o.data.loops[i].vertex_index]
            layer.data[i].uv=(.508+x[cross]/106.,.407+x[grain_axis]/106.)
    return o

def brass(out):
    rng=np.random.default_rng(6470)
    a=lattice(rng,45);n=lattice(rng,358);f=strips(rng,210,489)
    v=np.arange(a.shape[0],dtype=np.float32)[:,None]/a.shape[0]
    draw=np.sin(2*pi*(211*v+.18*n))
    tone=1.+.052*a+.031*f+.021*n+.012*draw
    m=material(out,'Quiet satin brown bronze',tone[...,None]*np.array((.617,.466,.263)),
               .325+.044*a+.043*f+.010*draw,.009*a+.0022*draw+.0026*n,93.)
    m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.90
    return m

def body(wood,black):
    for side,pos in (('left',-48.2),('right',48.2)):
        block('Oiled ash case '+side,(13.,103.,109.),(pos,0.,60.),2.95,wood,2)
        x=np.sign(pos)*(40.16)
        block('Internal drawer runner '+side,(4.38,81.,2.32),(x,-1.5,13.60),.44,wood,1)
    block('Closed case back',(85.,10.6,109.),(0.,46.4,60.),1.62,wood,2)
    block('Front wall above the open drawer',(86.,11.,65.8),(0.,-46.3,82.90),1.66,wood,0)
    block('Solid foot plinth',(115.2,108.0,12.6),(0.,0.,7.35),4.28,wood,1)
    for x in (-43,43):
        for y in (-41,41):block('Cork base inset',(12.4,10.1,1.55),(x,y,.81),.55,black,0)
    profile=[(55.2,51.8,111.5,.88),(56.9,53.5,112.2,.90),(57.2,53.8,114.0,.91),
      (57.2,53.8,122.6,.91),(55.92,52.51,124.40,.93),(54.05,50.88,124.57,.93)]
    r=[rest(x,y,z,a) for x,y,z,a in profile]
    r.extend(circle(r,z) for r,z in ((19.00,124.57),(17.80,123.47),(17.72,113.13),(18.54,111.51)))
    top=tube('Hopper deck with true bore',np.asarray(r),wood)
    me=top.data;xyz=np.asarray([tuple(v.co) for v in me.vertices])*1000.
    J=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',J)
    me.uv_layers.active.data.foreach_set('uv',(.5+xyz[J,:2]/106.).ravel().astype(np.float32))

def box_and_pull(wood,metal):
    # The drawer has a real bottom, four rounded walls and open top. The Fascia
    # passes through the mouth with real side and upper running clearances.
    C=(0,-11.65);p=[
      (4.,4.,15.34,.92),(29.74,27.19,15.33,.92),(36.25,34.58,15.36,.94),
      (37.74,36.64,15.70,.96),(38.18,36.94,16.64,.97),(38.20,36.94,43.19,.97),
      (37.91,36.69,44.10,.97),(36.44,35.22,44.69,.97),(35.20,34.20,44.65,.97),
      (34.70,33.64,43.98,.97),(34.30,33.49,23.20,.97),(32.08,31.24,21.49,.96),
      (28.60,27.50,21.38,.94),(4.,4.,21.35,.92)]
    # A rounded rectangle is cut as a normal plane outline, not an ellipse.
    def drawer_line(x,y,z,r):return rest(x,y,z,r,8.5,C)
    d=sweep('Drawer solid open cavity',np.array([drawer_line(*q) for q in p])*.001,wood)
    mesh=d.data;pos=np.asarray([tuple(v.co) for v in mesh.vertices])*1000.
    for face in mesh.polygons:
        g=int(np.argmax(np.abs(np.array(tuple(face.normal)))))
        axes=[k for k in range(3) if k!=g]
        for j in face.loop_indices:
            P=pos[mesh.loops[j].vertex_index]
            mesh.uv_layers.active.data[j].uv=(.47+P[axes[0]]/106.,.41+P[axes[1]]/106.)
    f=block('Drawer solid shaped front plate',(80.4,8.20,34.2),(0.,-48.85,32.55),2.86,wood,0)
    a=np.linspace(-.5*pi,.5*pi,97)
    q=np.c_[20.2*np.sin(a),-51.81-10.31*np.cos(a)**1.16,32.55-1.55*np.cos(a)]
    h=rail('Drawer curved cast bronze pull',q,np.full(len(q),2.82),np.full(len(q),1.95),metal,[0,0,1])
    for ob in (d,f,h):ob['drawer_group']=True

def hopper(m,stator,rotor):
    shell=[(19.1,121.),(19.8,124.6),(23.79,126.2),(27.58,131.10),(32.32,137.47),
      (38.44,144.50),(45.60,151.92),(50.37,158.48),(51.70,161.67),(51.72,163.20),
      (51.51,164.42),(50.91,165.23),(49.96,165.65),(48.92,165.41),(48.32,164.69),
      (47.89,163.18),(46.92,159.91),(42.56,154.13),(36.22,147.23),(29.25,139.72),
      (23.18,132.79),(19.11,127.56),(18.15,124.23),(18.05,121.03)]
    tube('Turned warm brass open hopper',np.array([circle(r,z) for r,z in shell]),m)
    fixed=[]
    for radius,z,relief in [(20.25,116.17,0.),(20.90,117.44,0.),(20.86,126.7,0.),(20.30,129.30,0.),
      (19.66,130.61,0.),(18.95,130.71,0.),(18.11,129.49,.17),(17.82,123.57,.26),(17.59,119.68,.26),
      (17.58,117.17,.15),(18.11,116.22,0.)]:
        R=radius-relief*np.maximum(0,np.cos(18*A+.131*z))**2.0
        fixed.append(circle(R,z))
    tube('Fixed outer conical burr with true outlet',np.array(fixed),stator)
    moving=[]
    for z in np.r_[114.12,114.43,114.95,np.linspace(115.36,138.4,49),139.4,141.3,143.75]:
        f=np.clip((z-115.4)/24.0,0,1)
        r=5.16+9.92*(1.-f)**.79
        lo=np.clip((z-115.13)/2.03,0,1);hi=np.clip((122.20-z)/4.56,0,1)
        engage=lo*lo*(3.-2.*lo)*hi*hi*(3.-2.*hi)
        r=(1.-engage)*r+16.02*engage
        if z<115.36:r-=max(0,115.36-z)*1.8
        size=(.82+.36*f)*np.maximum(0,np.cos(9*A-.089*z))**3.4
        if z<115.35 or z>139.4:size*=.12
        moving.append(circle(r+size,z))
    rotor_ob=sweep('Spiral ceramic inner burr',np.asarray(moving)*.001,rotor)
    rotor_ob['crank_group']=True

def crank(m,wood):
    axis=[(3.36,116.07),(3.47,117.22),(3.49,159.91),(4.78,163.7),(5.64,166.37),
      (5.64,175.12),(5.80,176.11),(7.14,176.58),(7.20,179.0),(6.87,180.),(3.24,180.11)]
    o=sweep('Central spindle and cap',np.array([circle(r,z) for r,z in axis])*.001,m);o['crank_group']=True
    t=np.linspace(0,1,116)
    p=np.c_[82.*t,9.46*np.sin(pi*t)**1.17+1.5*t,174.91+8.22*t+3.1*np.sin(pi*t)]
    a=rail('Soft S-curved brushed bronze crank',p,3.60-1.85*np.sin(pi*t)**.79,6.69-2.67*np.sin(pi*t)**.75,m,[0,0,1])
    a['crank_group']=True
    path=[(2.6,180.82),(3.9,181.02),(4.24,183.1),(4.55,187.2),(5.53,202.),(5.67,206.2),
       (5.40,206.7),(4.1,207.02)]
    s=sweep('Crank handgrip spindle',np.array([circle(r,z,(82.,1.5)) for r,z in path])*.001,m);s['crank_group']=True
    path=[(3.3,186.87),(6.28,187.76),(8.32,190.27),(9.9,193.34),(10.68,197.21),(10.12,201.98),(8.79,205.04),
        (6.79,207.39),(4.58,208.11),(3.5,208.18)]
    s=sweep('Turned oiled ash hand knob',np.array([circle(r,z,(82.,1.5)) for r,z in path])*.001,wood);s['crank_group']=True
    mesh=s.data;loops=mesh.uv_layers.active.data
    pos=np.asarray([tuple(v.co) for v in mesh.vertices])*1000.
    for k,j in enumerate(loops):
        v=pos[mesh.loops[k].vertex_index]
        j.uv=(j.uv[0]*.52+.29,.39+(v[2]-186.)/106.)

def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);marker=ROOT/'.gitignore'
    if not marker.exists():marker.write_text('*\n',encoding='ascii')
    if marker.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    wood,_=blonde_ash(out);metal=brass(out)
    mat=plain('Ochre biscuit ceramic burr',(.592,.529,.451),.55)
    dark=plain('Graphite grey fixed separator',(.381,.352,.313),.54)
    cork=plain('Warm felt foot pad',(.184,.136,.085),.72)
    body(wood,cork);box_and_pull(wood,metal);hopper(metal,dark,mat);crank(metal,wood)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
