"""Linden-I06: quiet ash/warm white mechanical-display desk clock, sampled 60s animation."""
from pathlib import Path
from math import pi,cos,sin
import sys,bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from clock_clip import join_new_file
from linden_dial import faceprint,FIELD_MM,LENGTHS,hands
from oat_flax import blonde_ash
from morrow import turned
from lune import surface
from hide import lattice
from camera_finish import material
from worsted import plain
ASSET='Linden-I06';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
ORIGIN=(0.,0.,.089)
INITIAL=10*3600+8*60+28
FPS=24
def sceneplacement():
    return Matrix.Translation(ORIGIN)@Matrix.Rotation(pi/2,4,'X')
def chart(out):
    p=faceprint();r=np.random.default_rng(410);paper=lattice(r,577);m=lattice(r,31);speck=lattice(r,381)
    c=np.array([.824,.752,.609])*(1.+.031*paper+.024*m)[...,None]
    c=c*(1.-p.ink[...,None])+p.ink[...,None]*np.array([.164,.139,.112])
    return material(out,'Laid eggshell printed dial',c,.73+.048*paper+.025*speck,.004*paper+.001*speck,132.)
def face(name,R,z,mat,body=.58):
    K=240;q=np.arange(K)*2*pi/K;vert=[];faces=[];uv=[]
    for h in (z-body,z):
        vert.extend(np.c_[R*np.cos(q),R*np.sin(q),np.full(K,h)])
    for i in range(K):
        j=(i+1)%K;faces.append([i,j,j+K,i+K])
        uv.extend([(i/K,0),((i+1)/K,0),((i+1)/K,1),(i/K,1)])
    for i in (0,1):
        o=len(vert);vert.append([0.,0.,z if i else z-body]);k=i*K
        for j in range(K):
            h=(j+1)%K;poly=[o,k+j,k+h];poly=poly if i else poly[::-1];faces.append(poly)
            for t in poly:uv.append((.5+vert[t][0]/FIELD_MM,.5+vert[t][1]/FIELD_MM))
    p=np.array(vert)
    ob=surface(name,(p*.001).tolist(),faces,uv,mat)
    for poly in ob.data.polygons:
        if len(poly.vertices)==3:poly.use_smooth=False
    ob.matrix_world=sceneplacement();return ob
def arm(name,depth,mat):
    e=LENGTHS[name]
    if name=='hour':x=[(-1.1,-8.),(1.1,-8.),(2.63,-3.44),(1.8,.0),(1.70,e-5.12),(.412,e-1.3),(0,e),(-.412,e-1.3),(-1.70,e-5.12),(-1.8,0),(-2.63,-3.44)]
    elif name=='minute':x=[(-.87,-10.1),(.87,-10.1),(1.82,-4.18),(1.31,.2),(1.24,e-5.8),(.37,e-1.72),(0,e),(-.37,e-1.72),(-1.24,e-5.8),(-1.31,.2),(-1.82,-4.18)]
    else:x=[(-.36,-14.1),(.36,-14.1),(.52,-2.),(.32,2.31),(.18,e-3.),(.10,e),(-.10,e),(-.18,e-3.),(-.32,2.31),(-.52,-2.)]
    vert=[];faces=[];uv=[];n=len(x)
    for z in [depth-.37,depth+.05]:vert.extend([(*p,z) for p in x])
    faces.extend([list(range(n-1,-1,-1)),list(range(n,2*n))])
    uv.extend([(p[0]/11+.5,p[1]/80+.233) for p in list(reversed(x))+x])
    for j in range(n):
        i=(j+1)%n;faces.append([j,i,n+i,n+j]);uv.extend([(0,0),(1,0),(1,1),(0,1)])
    ob=surface('Independent '+name+' hand',(np.array(vert)*.001).tolist(),faces,uv,mat)
    ob.rotation_mode='QUATERNION';ob.location=ORIGIN;mat0=Matrix.Rotation(pi/2,3,'X');prev=None
    for i in range(61):
        ang=hands(INITIAL+i)[name];q=(mat0@Matrix.Rotation(-ang,3,'Z')).to_quaternion()
        if prev is not None and prev.dot(q)<0:q.negate()
        ob.rotation_quaternion=q;prev=q.copy()
        ob.keyframe_insert('rotation_quaternion',frame=1+i*FPS,group='Clock hands')
    for act in [ob.animation_data.action]:
        for lay in act.layers:
            for strip in lay.strips:
                slot=act.slots[0]
                for curve in strip.channelbag(slot).fcurves:
                    for p in curve.keyframe_points:p.interpolation='LINEAR'
    return ob
def casing(out,wood):
    ann=[(63.5,-23.,0),(66.6,-23.13,0),(69.41,-22.5,0),(72.28,-20.2,0),(73.2,-16.5,0),
        (73.47,-1.4,0),(73.24,1.85,0),(72.1,4.3,0),(70.45,5.46,0),(68.8,5.43,0),(66.8,4.32,0),
        (65.50,2.82,0),(65.1,1.25,0),(63.9,.79,0),(63.1,.25,0),(62.71,-.62,0),(63.14,-1.44,0),
        (63.34,-11.2,0),(63.5,-23.,0)]
    o=turned('Oiled ash turned case',ann,wood);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(o.data);b.free();o.matrix_world=sceneplacement()
    plane=chart(out);face('Eggshell paper dial 60 indexed ticks',63.22,-.76,plane,.65)
    shell=plain('Matte charcoal back instrument plate',(.105,.083,.065),.64);face('Round backing cartridge',63.7,-21.7,shell,1.38)
    brass=plain('Quiet warm gray metallic hands',(.166,.166,.140),.48);brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.76
    reed=plain('Oxide red sweep hand',(.444,.065,.046),.479)
    for name,depth,m in [('hour',.42,brass),('minute',1.24,brass),('second',2.18,reed)]:arm(name,depth,m)
    face('Concentric brass pinion cap',1.95,2.92,brass,.65)
    a=plain('Clear low-reflection glass',(.973,.976,.971),.072);s=a.node_tree.nodes['Principled BSDF'];s.inputs['IOR'].default_value=1.509;s.inputs['Transmission Weight'].default_value=1.
    face('Separate optical cover glass',65.18,4.74,a,1.14)
    foot=plain('Dull cork foot',(.191,.122,.083),.69)
    for sign in [-1,1]:
        ob=turned('Rest foot '+str(sign),[(0,0,0),(14.4,0,0),(15.02,.59,0),(15.09,2.01,0),(14.42,3.7,0),(13.98,4.65,0),(0,4.8,0)],[foot],N=64)
        ob.location=(sign*.044,.012,0.)
        pad=turned('Widened ash side heel '+str(sign),[(0,3.4,1),(15.2,3.4,1),(18.49,4.4,0),(18.71,6.2,0),(17.82,8.57,0),(15.51,17.82,0),(0,28.94,0)],wood,N=82)
        pad.location=(sign*.039,.014,0.)
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local-only assets')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.unit_settings.system='METRIC'
    sc.render.fps=FPS;sc.frame_start=1;sc.frame_end=1+FPS*60
    Wood=blonde_ash(out);casing(out,Wood);sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_animations=True,export_frame_range=True,export_animation_mode='SCENE',export_image_format='AUTO',export_extras=True)
    join_new_file(out/(ASSET+'.glb'))
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
