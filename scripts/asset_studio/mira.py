"""Mira C05: a warm ceramic chamberstick and a single recently snuffed taper."""
from pathlib import Path
from math import pi
import sys,numpy as np,bpy
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from mira_form import ASSET,FOOT_LAST,clay_rings,ear_rings,wax_rings,wick_paths
from camera_finish import material
from hide import lattice
from lute_wood import strips
from lune import surface
from orbifolia import sweep
from worsted import plain

ROOT=Path.cwd()/'assets'/'Studio'/ASSET

def finish(out):
    rng=np.random.default_rng(32068)
    u=lattice(rng,39);f=lattice(rng,443);dust=lattice(rng,702)
    drift=strips(rng,120,251);long=strips(rng,341,77)
    freckles=np.maximum((dust-1.61)*.64,0.)
    color=np.array((.790,.675,.443))*(1.+(.055*u+.022*drift-.060*freckles+.010*f)[...,None])
    glaze=material(out,'Soft custard glaze',color,.365+.024*u+.024*f+.019*freckles,
       .0062*u+.00373*drift+.0014*f-.0019*freckles,163.)
    sh=glaze.node_tree.nodes['Principled BSDF'];sh.inputs['Coat Weight'].default_value=.113
    sh.inputs['Coat Roughness'].default_value=.34
    clay=material(out,'Uncoated speckled clay bearing foot',
       np.array((.630,.483,.322))*(1.+(.068*u+.029*f-.118*freckles)[...,None]),
       .708+.044*u+.035*f,.0231*u+.0087*drift+.0030*dust-.0039*freckles,119.)
    crystals=np.maximum((.68*long+.36*f-.42),0.)
    wax=material(out,'Cool plain warm-ivory wax, solid surface',
       np.array((.877,.806,.659))*(1.+(.043*u+.020*long+.016*crystals)[...,None]),
       .323+.021*u+.035*crystals,
       .0072*u+.0022*long+.0011*f+.0023*crystals,41.)
    sh=wax.node_tree.nodes['Principled BSDF']
    sh.inputs['Transmission Weight'].default_value=.081
    sh.inputs['IOR'].default_value=1.424
    fabric=material(out,'Undyed wick yarn',np.array((.642,.533,.383))*(1.+(.081*long+.042*f)[...,None]),
       .712+.063*f,.003*long+.0021*f,7.)
    char=plain('Extinguished char at cotton tips',(.048,.035,.025),.76)
    return glaze,clay,wax,fabric,char

def ring_uv(ob,r,extent,planar_end=False):
    mesh=ob.data;uv=mesh.uv_layers.active.data
    P=np.asarray([tuple(v.co) for v in mesh.vertices],dtype=np.float32)*1000.
    ids=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',ids)
    raw=np.empty((len(mesh.loops),2),np.float32);uv.foreach_get('uv',raw.ravel())
    avg_radius=np.linalg.norm(r[:,:,:2]-r[:,:,:2].mean(axis=1)[:,None,:],axis=2).mean(axis=1)
    arc=np.r_[0.,np.linalg.norm(np.diff(r,axis=0),axis=2).mean(axis=1).cumsum()]
    S=np.vstack((np.c_[avg_radius,arc],np.array([[0.,0.],[0.,arc[-1]]])))
    ring=np.where(ids<len(r)*r.shape[1],ids//r.shape[1],len(r)+ids%(len(r)*r.shape[1]))
    raw[:,0]*=.82;raw[:,1]=S[ring,1]/extent
    if planar_end:
        raw[np.abs(P[ids,2]-P[:,2].max())<3.1]=(.5+P[ids,:2]/extent)[np.abs(P[ids,2]-P[:,2].max())<3.1]
    uv.foreach_set('uv',raw.ravel())
    return ob

def thumb_ear(m):
    R=ear_rings()
    nl,ns=R.shape[:2];faces=[];uv=[]
    s=np.r_[0.,np.linalg.norm(np.diff(np.concatenate((R,R[:1]),axis=0),axis=0),axis=2).mean(axis=1).cumsum()]
    for i in range(nl):
        n=(i+1)%nl
        for j in range(ns):
            k=(j+1)%ns
            faces.append((i*ns+j,i*ns+k,n*ns+k,n*ns+j))
            uv.extend(((j/ns,s[i]/97.),((j+1)/ns,s[i]/97.),((j+1)/ns,s[i+1]/97.),(j/ns,s[i+1]/97.)))
    return surface('Glazed ear with an actual open thumb loop',(R.reshape(-1,3)*.001).tolist(),faces,uv,m)

def cotton(m,char):
    for i,P in enumerate(wick_paths()):
        along=np.gradient(P,axis=0)
        along/=np.linalg.norm(along,axis=1)[:,None]
        a=np.cross(along,[0.,1.,0.]);a/=np.linalg.norm(a,axis=1)[:,None]
        b=np.cross(along,a)
        q=np.arange(12)*2*pi/12.
        z=(P[:,2]-P[0,2])/(P[-1,2]-P[0,2])
        r=.154+.010*np.sin(5*pi*z+i)-.041*z
        R=P[:,None,:]+r[:,None,None]*(a[:,None,:]*np.cos(q)[None,:,None]+b[:,None,:]*np.sin(q)[None,:,None])
        w=sweep('Snuffed braided cotton wick strand %d'%i,R*.001,m)
        ring_uv(w,R,7.0)
        w.data.materials.append(char)
        for f in w.data.polygons:
            if all(w.data.vertices[j].co.z>.15477 for j in f.vertices):
                f.material_index=1

def build(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):
        raise ValueError('version')
    ROOT.mkdir(parents=True,exist_ok=True)
    lock=ROOT/'.gitignore'
    if not lock.exists():
        lock.write_text('*\n',encoding='ascii')
    if lock.read_text().strip()!='*':
        raise ValueError('local only')
    out=ROOT/tag
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    m,clay,wax,fabric,char=finish(out)
    C,L=clay_rings()
    o=sweep('Continuous thrown chamberstick, cavity and drip dish',C*.001,m)
    ring_uv(o,C,163.0)
    o.data.materials.append(clay)
    K=C.shape[1]
    ids=np.zeros(len(o.data.polygons),dtype=np.int32)
    ids[:(len(C)-1)*K]=np.repeat(L[1:]<=FOOT_LAST,K)
    ids[-2*K:-K]=1
    o.data.polygons.foreach_set('material_index',ids)
    thumb_ear(m)
    W=wax_rings()
    o=sweep('Cold ivory wax taper with real concave snuffed top',W*.001,wax)
    ring_uv(o,W,41.,True)
    cotton(fabric,char)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')

if __name__=='__main__':
    build(sys.argv[sys.argv.index('--')+1])
