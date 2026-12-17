"""Original cherry desktop tambour letter case with a horizontally retracting linen-backed door."""
from pathlib import Path
from math import pi,cos,sin,atan2
import sys,bpy,numpy as np
from mathutils import Matrix,Vector
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from tambour_track import L,C,R,ARC,STRAIGHT,COUNT,PITCH,START,track,envelope,shell,path_poly,timber,linen,endgrain
from lune import surface
from meridian import turn,metal
from worsted import plain
from tambour_rig import rig
ASSET='Rivo-M04';ROOT=PROJECT/'assets'/'Studio'/ASSET;HOME=61.;MAX=178.;ROUTE=2*STRAIGHT+ARC
def edge(o,width):
    bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('Eased arris','BEVEL')
    mod.width=width*.001;mod.segments=3;mod.limit_method='ANGLE';mod.angle_limit=.34
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return o
def cutface(ob,mat,axis,side=None):
    ob.data.materials.append(mat);me=ob.data;uv=me.uv_layers.active.data
    for f in me.polygons:
        comp=f.normal[axis]
        if abs(comp)<.985 or (side is not None and comp*side<.985):continue
        f.material_index=len(me.materials)-1
        for j in f.loop_indices:
            point=me.vertices[me.loops[j].vertex_index].co
            uv[j].uv=((point[1-axis]/.105)+.45,point.z/.105+.12)
    return ob
def rect(x0,x1,y0,y1):return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def slat(i,wood):
    # broad face has a subdued crown, reverse flat where the textile meets the wood.
    w=3.45
    poly=[(-w+.26,1.13),(-w,1.),(-w,-1.43),(-w+.16,-1.87),(-w+.48,-2.05),
          (-1.32,-2.16),(0,-2.17),(1.32,-2.16),(w-.48,-2.05),(w-.16,-1.87),(w,-1.43),(w,1.),(w-.26,1.13)]
    o=shell('Reed %02d'%i,poly,6.13,95.87,wood)
    me=o.data;coords=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',coords.ravel())
    vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get("vertex_index",vi)
    q=coords[vi];off=(.183*i)%1;base=np.empty((len(vi),2),np.float32);me.uv_layers.active.data.foreach_get('uv',base.ravel())
    uv=np.c_[q[:,2]/.172+off*.64,base[:,0]*281/128+off]
    for face in me.polygons[:2]:
        ids=list(face.loop_indices);uv[ids]=q[ids,:2]/.071+off
    me.uv_layers.active.data.foreach_set('uv',uv.astype(np.float32).ravel())
    edge(o,.07)
    return o
def rigid(s):
    p,t,n=track(s)
    return Matrix(((t[0],-n[0],0,p[0]*.001),(t[1],-n[1],0,p[1]*.001),(0,0,1,0),(0,0,0,1)))
def backing(shift,mat):
    a=START+shift;ss=np.linspace(a,a+COUNT*PITCH-.58,COUNT*7+1);v=[];faces=[];uv=[]
    for s in ss:
        p,t,n=track(s)
        for inset,z in [(1.09,10.61),(1.58,10.61),(1.58,91.39),(1.09,91.39)]:
            xy=p-n*inset;v.append([xy[0]*.001,xy[1]*.001,z*.001])
    def add(f):
        faces.append(f);uv.extend([((ss[j//4]-a)/107,v[j][2]/.088) for j in f])
    for i in range(len(ss)-1):
        for k in range(4):
            j=(k+1)%4;add([4*i+k,4*i+j,4*(i+1)+j,4*(i+1)+k])
    add([3,2,1,0]);add([len(v)-4+k for k in range(4)])
    return surface('Linen sail',v,faces,uv,mat)
def fitting(brass):
    # centres in local slat coordinates. Cap profile aligns with the outward (-y) normal.
    return turn('Turned brass finger pull',[(1.74,0.),(1.90,.14),(1.86,.49),(1.47,1.02),(1.47,2.76),
         (2.38,3.13),(2.97,3.53),(3.05,4.31),(2.82,4.72),(2.50,4.87),(.20,4.91)],
         brass,origin=(0,-2.10,52.),axis=(0,-1,0),count=76)
def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local only")
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    wood=timber(out);cross=endgrain(out);textile=linen(out);ink=plain('Blackened fruitwood',(.031,.030,.023),.376);brass=metal('Spun ochre brass',(.53,.326,.109),.272)
    for name,z0,z1,rad in [('Lower slab',0,5.6,61.75),('Crown slab',96.4,102.,61.75)]:
        edge(cutface(shell(name,envelope(rad,L-9.),z0,z1,wood),cross,0,-1),.70)
    for name,z0,z1 in [('Lower',5.6,9.8),('Upper',92.2,96.4)]:
        edge(shell(name+' groove island',envelope(R-2.53,L-.72),z0,z1,wood),.18)
        edge(shell(name+' outer guide',path_poly(-1.1,ROUTE+.7,2.81,7.83),z0,z1,wood),.14)
    edge(shell('Shutter return outer cheek',path_poly(STRAIGHT+3.,ROUTE+1.,3.56,7.31),9.79,92.21,wood),.30)
    edge(shell('Return interior lining',path_poly(STRAIGHT+6.5,ROUTE+.2,-6.27,-3.21),9.79,92.21,ink),.26)
    edge(cutface(shell('Left jamb',rect(L-7.,L-.97,-53.84,54.67),5.58,96.42,wood),cross,1),.42)
    edge(shell('Card shelf',rect(L-1.06,7.,-41.,45.52),47.48,51.10,wood),.45)
    edge(shell('Card partition',rect(7.,10.4,-43.4,46.2),9.79,92.21,wood),.45)
    for x0,x1,y0,y1 in [(13.1,77.,-38.4,40.3),(L+.8,4.8,-38.6,40.6)]:
        edge(shell('Fitted teal lining',rect(x0,x1,y0,y1),9.81,10.55,textile),.16)
    # The independent reeds run in real upper and lower channels.
    for i in range(COUNT):
        ob=slat(i,wood);ob.matrix_world=rigid(START+HOME+(i+.5)*PITCH)
    knob=fitting(brass);bpy.context.view_layer.update();knob.matrix_world=rigid(START+HOME+.5*PITCH)@knob.matrix_world
    backing(HOME,textile);bpy.context.view_layer.update()
    # Exporter cannot provide Mikk tangents for n-gons, including flat wood end-grain.
    # Triangulate n-gons in the source (not during glTF export) so the native and
    # interchanged material both use the same tangent-space basis.
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH':continue
        bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('Tangent-ready caps','TRIANGULATE')
        mod.min_vertices=5;mod.ngon_method='BEAUTY';bpy.ops.object.modifier_apply(modifier=mod.name)
    rig(bpy.context.scene,HOME,rigid)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_tangents=True,export_skins=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
