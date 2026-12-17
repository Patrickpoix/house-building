"""Physical shell, opening and optical studio checks for the actual Oriel deliverables."""
from pathlib import Path
import json,sys,struct
import numpy as np,bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from lookdev import load,studio,orient
from oriel import ASSET,ROOT,NAME,A
from worsted import plain

def robust_mesh(ob):
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    before=sum(not e.is_manifold for e in b.edges)
    if before:bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
    return b,before

def axial(tree,offset):
    return tree.ray_cast(Vector((offset[0],offset[1],.188)),Vector((0,0,-1)))[0]

def wall_pair(tree,height,q):
    u=Vector((np.cos(q),np.sin(q),0));p=Vector((.00067,-.00083,height))
    x=tree.ray_cast(p,u,.097)
    if x[0] is None:raise ValueError('inside side missing')
    y=tree.ray_cast(x[0]+.000001*u,u,.035)
    if y[0] is None:raise ValueError('outside side missing')
    # Inner and outer normals on the lower and upper wall must oppose the
    # same ray on the first hit and follow it on the second hit.
    if x[1].dot(u)>=-.16 or y[1].dot(u)<=.16:raise ValueError(('normal sequence',height,q,x[1].dot(u),y[1].dot(u)))
    return (y[0]-x[0]).length*1000.

def audit(sc,out,fmt):
    ob=sc.objects[NAME];b,before=robust_mesh(ob)
    m=dict(raw_open=before,physical_open=sum(not e.is_manifold for e in b.edges),
        tiny_faces=sum(f.calc_area()<1e-13 for f in b.faces),volume_ml=b.calc_volume(signed=True)*1e6)
    xyz=np.asarray([tuple(v.co) for v in b.verts]);m['bbox_mm']=(1000.*np.array([xyz.min(0),xyz.max(0)])).tolist()
    tree=BVHTree.FromBMesh(b)
    offsets=[(x,y) for x in np.arange(-28,29,4)*.001 for y in np.arange(-28,29,4)*.001 if x*x+y*y<=.028**2]
    floor=[axial(tree,o) for o in offsets]
    thickness=[wall_pair(tree,z,a) for z in (.019,.036,.053,.072,.088,.104,.116,.126,.135,.140) for a in A[::5]]
    if None in floor:raise ValueError('axial floor ray missed')
    arr=[1000.*f.z for f in floor]
    m.update(axial_bore_rays=len(arr),floor_mm=[min(arr),max(arr)],radial_wall_samples=len(thickness),
       wall_mm=np.percentile(thickness,[0,5,50,95,100]).tolist(),support_points=int((abs(xyz[:,2])<1.e-8).sum()))
    if m['physical_open'] or m['tiny_faces'] or m['volume_ml']<=0 or max(arr)>9.0 or min(thickness)<2.4 or not m['support_points']:
        raise ValueError(m)
    if fmt=='glb':
        with (out/(ASSET+'.glb')).open('rb') as f:
            h=f.read(20);doc=json.loads(f.read(struct.unpack('<I',h[12:16])[0]))
        ex=doc['materials'][0]['extensions'];m['volume_extensions']=ex
        assert {'KHR_materials_transmission','KHR_materials_ior','KHR_materials_volume'}<=ex.keys()
    print('ORIEL QA',fmt,m,flush=True);(out/('oriel-fit-'+fmt+'.json')).write_text(json.dumps(m,indent=2))
    b.free()

def grid():
    cream=plain('Matte warm neutral optical test bright',(.721,.691,.628),.91)
    ink=plain('Matte warm neutral optical test dark',(.048,.064,.094),.91)
    verts=[];faces=[]
    for j in range(70):
        x=-.245+j*.007
        o=len(verts);verts.extend([(x,.28,.003),(x+.007,.28,.003),(x+.007,.28,.238),(x,.28,.238)])
        faces.append((o,o+1,o+2,o+3))
    m=bpy.data.meshes.new('Temporary optical grid');m.from_pydata(verts,[],faces);m.materials.append(cream);m.materials.append(ink)
    for f in m.polygons:f.material_index=f.index%2
    ob=bpy.data.objects.new('Temporary stripe board only for testing',m);bpy.context.scene.collection.objects.link(ob)

def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(sc,out,mode)
    c=studio(sc);P,T,S={'body':((.238,-.362,.242),(0,0,.0775),.244),
        'rim':((.125,-.174,.256),(.004,-.008,.144),.126),
        'foot':((.159,-.229,.071),(.005,-.017,.019),.106),
        'grid':((0,-.464,.099),(0,0,.088),.208),
        'bare':((0,-.464,.099),(0,0,.088),.208),
        'above':((.081,-.112,.456),(0.,0.,.09),.196)}[view]
    if view in ('grid','bare'):grid()
    if view=='bare':sc.objects[NAME].hide_render=True
    c.location=P;orient(c,T);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.cycles.max_bounces=18;sc.cycles.transmission_bounces=14;sc.cycles.transparent_max_bounces=12
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dest=out/f'{mode}-{view}-{w}.png'
    if dest.exists():raise FileExistsError(dest)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
