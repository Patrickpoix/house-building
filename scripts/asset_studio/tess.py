"""Tess C04: original fog-sage glazed stoneware catchall with a trimmed foot."""
from pathlib import Path
from math import pi
import sys,bpy,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from orbifolia import sweep
from camera_finish import material
from hide import lattice,cell_edges
from texture_a019_study import RESOLUTION

ASSET='Tess-C04';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
NAME='Tess continuous trimmed stoneware and glaze'
Q=444
A=np.arange(Q)*2*pi/Q

# Cross-section begins at the foot's recessed underside centre and ends at
# the glazed bowl centre. Preserve the planar bearing ring and softened lip.
OUT=np.array([
 (3.0,6.12),(15.,6.04),(32.,5.87),(38.5,5.70),(42.0,5.08),(44.1,4.47),(44.40,3.50),
 (44.47,1.16),(44.77,.38),(45.39,.06),(46.62,0.),(48.65,0.),(49.49,.09),(50.32,.45),
 (50.83,1.11),(51.35,3.80),(52.28,5.73),(55.33,6.47),(58.47,6.87),
 (67.81,8.94),(78.09,11.54),(88.17,15.70),(98.64,20.99),
 (108.37,27.95),(116.78,35.39),(123.58,43.80),(128.40,52.27),
 (131.01,59.98),(131.69,65.02),(131.28,68.43),(130.30,69.73),
 (129.31,70.33),(128.25,70.57),(127.20,70.50),(126.18,70.05),(125.45,69.34)])
INSIDE=np.array([(124.89,68.32),(124.71,65.27),(124.31,61.01),(122.77,54.63),
 (119.52,47.66),(114.63,40.76),(108.41,34.66),(100.18,28.33),
 (91.15,23.44),(82.12,19.84),(73.65,17.63),(64.39,15.60),(54.67,14.35),
 (44.28,13.18),(32.09,12.70),(22.,12.46),(11.,12.25),(3.0,12.27)])

def ease(x):
    x=np.clip(x,0,1);return x*x*(3.-2.*x)

def interpolate(path):
    d=np.r_[0.,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
    tangent=np.gradient(path,d,axis=0,edge_order=2);tangent[abs(path[:,1])<.10,1]=0.
    sample=[];segment=[]
    for k,(p,q) in enumerate(zip(path,path[1:])):
        L=d[k+1]-d[k];u=np.linspace(0,1,max(3,int(np.ceil(L/.90)+1)))[:-1,None]
        v=1.-u
        a=(1.+2*u)*v*v*p+u*v*v*L*tangent[k]+u*u*(3.-2*u)*q-u*u*v*L*tangent[k+1]
        a[:,1]=np.maximum(a[:,1],0.)
        sample.extend(a);segment.extend([k]*len(a))
    return np.r_[sample,path[-1:]],np.r_[segment,len(path)-2]

def turns(R,Z):
    # The shallow turned spiral is an actual carve. Fine crazing is only in
    # the glaze maps, never modelled as a through-crack or a broken vessel.
    s=R-.55*A/(2*pi)-.31*np.sin(A+.77)
    return .26*np.exp(-((s-45.6)/1.34)**2)+.315*np.exp(-((s-68.5)/1.44)**2)+.212*np.exp(-((s-101.8)/1.35)**2)

def form():
    sample,seg=interpolate(np.vstack((OUT,INSIDE)))
    R,Z=sample.T;R=R[:,None];Z=Z[:,None]
    wall=seg[:,None]>=len(OUT)-1
    gain=ease((Z-5.)/47.)
    rim=(.78*np.sin(3*A+.75)+.50*np.sin(2*A+.40)+.31*np.sin(5*A-1.)) * ease((Z-37.)/27.)
    regularity=1.+gain*(.017*np.cos(2*A-.73)+.014*np.sin(3*A+.63)+.0037*np.cos(6*A-.6))
    tool=(.25*np.sin(.47*Z+.73*A)+.14*np.sin(1.08*Z-.21*A)) * ease((Z-12.)/17.) * ease((67.-Z)/14.)
    fine=(.16*np.sin(R*1.21+.33*np.cos(A))+.088*np.sin(R*2.31+.26*np.sin(2*A)))*ease(R/18.)*ease((126.-R)/18.)
    radius=R*regularity+np.where(wall,0.,tool)
    z=Z+rim+np.where(wall,fine-turns(R,Z),0.)
    P=np.stack(np.broadcast_arrays(radius*np.cos(A)+.81*gain,radius*np.sin(A)-1.22*gain,z),axis=-1)
    return P,seg

def finish(out):
    n=RESOLUTION;g=(np.arange(n,dtype=np.float32)+.5)/n;x=g[None,:]-.5;y=g[:,None]-.5
    rnd=np.random.default_rng(3857)
    b=lattice(rnd,27);m=lattice(rnd,90);f=lattice(rnd,420);speck=lattice(rnd,733)
    grain=np.maximum((speck-1.42)*.8,0.)
    crazing=cell_edges(rnd)
    thin=np.exp(-(crazing/.064)**1.42)*np.clip(.68+.22*b+.23*m,.07,.98)
    T=np.hypot(x+.018,y-.032);P=np.exp(-(T/.257)**2.06)
    R=np.hypot(x,y)*292.0
    mix=(.19+.68*P+.07*b).clip(0,.95)
    rim=ease((R-118.)/18.) * (.39+.12*b)
    pale=np.array((.739,.781,.661));lake=np.array((.446,.588,.485));oat=np.array((.776,.649,.49))
    rgb=(pale+mix[...,None]*(lake-pale))+rim[...,None]*(oat-pale)
    rgb*=1.+(.030*m+.013*f-.108*thin-.018*grain)[...,None]
    relief=.0051*b+.0022*m+.00067*f-.0048*thin+.0011*grain
    inside=material(out,'Fog sage interior with darker glaze pooling',rgb,
        .327-.073*P+.059*thin+.014*m+.018*grain,relief,292.)
    shallow=(.43+.12*b+.08*m).clip(0,.84)
    exterior=pale+(shallow[...,None]*(lake-pale))+rim[...,None]*(oat-pale)
    exterior*=1.+(.031*m+.013*f-.093*thin-.019*grain)[...,None]
    outside=material(out,'Pale sage exterior transparent glaze effect',exterior,
        .349+.054*thin+.013*m+.017*grain,relief,292.)
    Biscuit=np.array((.624,.489,.364))*(1.+.072*b+.027*m-.11*grain+.023*f)[...,None]
    clay=material(out,'Fired bare oat stoneware foot',Biscuit,
        .724+.061*m+.039*grain,.019*m+.006*f-.010*grain,292.)
    for mat in (inside,outside):
        p=mat.node_tree.nodes['Principled BSDF']
        p.inputs['Coat Weight'].default_value=.12;p.inputs['Coat Roughness'].default_value=.24
    return outside,inside,clay

def make(out):
    outside,inside,clay=finish(out)
    rings,seg=form();o=sweep(NAME,rings*.001,outside);o.data.materials.append(inside);o.data.materials.append(clay)
    materials=np.zeros(len(o.data.polygons),np.int32)
    labels=np.where(seg[1:]>=len(OUT)-1,1,0)
    # Trimmed foot has no glaze, including the recessed underside and ring.
    labels=np.where(seg[1:]<18,2,labels)
    materials[:len(labels)*Q]=np.repeat(labels,Q);materials[-2*Q:-Q]=2;materials[-Q:]=1
    o.data.polygons.foreach_set('material_index',materials)
    # Unroll the glaze by actual meridian length, not the vertical section's
    # foreshortened plan view. Keep repeat-free connected UVs across the lip.
    lengths=np.r_[0.,np.linalg.norm(np.diff(rings,axis=0),axis=2).mean(axis=1).cumsum()]
    center=rings[:,:,:2].mean(1)
    span=rings[:,:,:2]-center[:,None,:]
    radius=np.linalg.norm(span,axis=2).mean(1)
    seam=int(np.argmax(rings[:,:,2].mean(1)));start=int(np.where(seg>=18)[0][0])
    formal=radius.copy()
    for a,b in ((start,seam),(seam,len(rings)-1)):
        formal[a:b+1]=radius[a]+(radius[b]-radius[a])*(lengths[a:b+1]-lengths[a])/(lengths[b]-lengths[a])
    ratio=.14+.86*formal/radius
    uv=(center[:,None,:]+ratio[:,None,None]*span).reshape(-1,2)
    uv=np.vstack((uv,center[:1],center[-1:]))
    J=np.empty(len(o.data.loops),np.int32);o.data.loops.foreach_get('vertex_index',J)
    o.data.uv_layers.active.data.foreach_set('uv',(.5+uv[J]/292.).ravel().astype(np.float32))
    return o

def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);marker=ROOT/'.gitignore'
    if not marker.exists():marker.write_text('*\n',encoding='ascii')
    if marker.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC';make(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
