"""Kestrel C03: a new side-handled stoneware tea pot, not a museum-copy pattern."""
from pathlib import Path
from math import pi,cos,sin
import sys,bpy,bmesh,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from iron_clay import glaze,profile
from lune import surface
ASSET='Kestrel-C03';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
# Hermetic shell: outer foot to distinctive raised mouth, then turn back on the real interior.
POT=[(0,1.8,1),(13,1.8,1),(25.8,1.8,1),(28.8,1.5,1),(29.65,.42,1),(30.35,.16,1),
  (32.36,.16,1),(33.25,.65,1),(33.70,2.52,1),(35.41,4.22,1),(38.,5.93,1),
  (43.38,8.35,0),(48.85,12.18,0),(53.14,16.3,0),(55.45,20.88,0),(56.38,25.28,0),
  (56.14,29.20,0),(54.61,33.17,0),(51.87,38.20,0),(47.93,42.62,0),(43.65,46.25,0),(39.68,48.28,0),
  (37.79,49.30,0),(37.4,50.50,0),(37.57,53.46,0),(37.0,54.45,0),(36.08,54.85,0),
  (34.75,54.85,0),(34.56,53.65,0),(34.56,51.95,0),(33.92,51.72,0),(32.62,51.72,1),
  (31.89,51.26,1),(31.63,50.51,1),(32.00,49.12,0),(34.49,47.13,0),(39.82,44.20,0),
  (45.02,40.33,0),(48.64,36.18,0),(51.11,31.43,0),(52.22,28.36,0),(52.54,24.98,0),
  (51.61,21.08,0),(49.71,17.82,0),(46.19,14.64,0),(42.26,12.60,0),(37.68,10.78,0),(30.91,8.49,0),
  (20.20,7.82,0),(9.20,7.53,0),(0,7.48,0)]
LID=[(0,54.04,0),(5,54.04,0),(16.40,53.79,0),(25.11,53.16,0),(29.33,52.55,1),(33.30,52.55,1),
 (33.96,53.22,1),(33.98,54.50,1),(33.35,54.80,1),(34.52,54.87,1),(35.90,54.87,0),(36.33,55.30,0),(36.61,55.83,0),
 (35.66,56.94,0),(32.88,58.06,0),(28.92,59.12,0),(24.42,60.02,0),(18.74,60.73,0),(13.56,61.26,0),
 (8.43,62.18,0),(6.27,63.38,0),(5.40,64.78,0),(5.95,65.34,0),(7.62,66.5,0),(8.85,68.17,0),
 (8.62,69.57,0),(7.5,70.38,0),(5.05,70.71,0),(0,70.78,0)]
def boolean(dst,src,op,name):
    mod=dst.modifiers.new(name,'BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=src
    bpy.context.view_layer.objects.active=dst;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(src,do_unlink=True)
def tube(name,p,rr,material):
    p=np.asarray(p);rr=np.asarray(rr);n=56;V=[];F=[];UV=[];prev=np.array([0.,1.,0.]) if 'handle' not in name.lower() else np.array([1.,0.,0.])
    ss=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    for i,center in enumerate(p):
        t=p[min(i+1,len(p)-1)]-p[max(0,i-1)];t/=np.linalg.norm(t)
        q=prev-np.dot(prev,t)*t;q/=np.linalg.norm(q);prev=q;c=np.cross(q,t)
        theta=2*pi*np.arange(n)/n
        var=1.+.008*np.sin(theta*3+.014*i)+.004*np.sin(5*theta-.043*i)
        V.extend(center+var[:,None]*rr[i]*(np.cos(theta)[:,None]*c+np.sin(theta)[:,None]*q))
    for i in range(len(p)-1):
        for j in range(n):
            jj=(j+1)%n;F.append([i*n+j,i*n+jj,(i+1)*n+jj,(i+1)*n+j])
            UV.extend([(j/n,ss[i]/75),((j+1)/n,ss[i]/75),((j+1)/n,ss[i+1]/75),(j/n,ss[i+1]/75)])
    for i,rev in [(0,True),(len(p)-1,False)]:
        ix=len(V);V.append(p[i])
        for j in range(n):
            f=[ix,i*n+j,i*n+(j+1)%n];F.append(f[::-1] if rev else f)
            for k in F[-1]:UV.append((.5,.5) if k==ix else (.5+.49*cos(2*pi*(k%n)/n),.5+.49*sin(2*pi*(k%n)/n)))
    return surface(name,(np.asarray(V)*.001).tolist(),F,UV,material)
def curve(coords,t):
    a=np.array(coords);s=1.-t
    return s**3*a[0]+3*s*s*t*a[1]+3*s*t*t*a[2]+t**3*a[3]
def spout():
    cz=[(47.3,0.,24.4),(63.,0.,26.7),(79.3,0.,41.01),(86.4,0.,63.0)]
    s=np.linspace(0,1,95);out=np.array([curve(cz,t) for t in s]);ro=11.7*(1-s)**1.4+5.08*s+2.3*s*(1.-s)+.62
    dr=out[-1]-out[-2];dr/=np.linalg.norm(dr);early=out[0]-out[1];early/=np.linalg.norm(early);inr=ro-(2.25+.72*(1-s))
    return out,ro,np.vstack([out[0]+early*6,out,out[-1]+dr*3]),np.r_[inr[0],inr,inr[-1]]
def knob_spout(obj,stone):
    out,ro,inside,inr=spout();p=tube('Spout throw',out,ro,stone[0])
    boolean(obj,p,'UNION','Score and slip splice');b=tube('Negative airway',inside,inr,stone[0]);boolean(obj,b,'DIFFERENCE','Open actual spout airway')
def handle(obj,mats):
    a=np.array([curve([(0,-45.6,31.),(-.75,-63.,25.),(-1.29,-91.,28.8),(-.96,-117.,36.2)],t) for t in np.linspace(0,1,89)])
    rr=np.interp(np.linspace(0,1,89),[0,.12,.26,.56,.85,.95,1],[11.6,10.3,8.50,7.4,7.57,7.74,6.0])
    tubeobj=tube('Rolled throwing handle',a,rr,mats[0]);boolean(obj,tubeobj,'UNION','Spliced side handle')
def repairs(obj):
    b=bmesh.new();b.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(obj.data);b.free()
FILTER_RAD=12.85;FILTER_HOLE=.967;VENT=(18.8,-7.3)
def coordinates(radii=((0.,1),(3.55,6),(7.03,12))):
    for r,count in radii:
        for k in range(count):
            phi=2*pi*(k+.12*(count==12))/count
            yield (r*cos(phi),24.7+r*sin(phi))
def cylinder_ends(ctr,depth,radius,material):
    p=np.asarray(ctr);v=np.asarray(depth);direction=v/np.linalg.norm(v)
    side=np.cross(direction,[0.,0.,1.])
    if np.linalg.norm(side)<.01:side=np.array([1.,0.,0.])
    side/=np.linalg.norm(side);up=np.cross(direction,side);rr=[]
    N=36;obs=[]
    for end in [p,p+v]:
        rr.extend((end+radius*(cos(a)*side+sin(a)*up))*.001 for a in np.arange(N)*2*pi/N)
    f=[[i,(i+1)%N,N+(i+1)%N,N+i] for i in range(N)]+[list(range(N-1,-1,-1)),list(range(N,2*N))]
    mesh=bpy.data.meshes.new('Rotated geometric passage');mesh.from_pydata(rr,[],f);mesh.update()
    obj=bpy.data.objects.new('Temporary mill',mesh);bpy.context.scene.collection.objects.link(obj)
    if material:mesh.materials.append(material)
    return obj
def perforation(pot, lid, mats):
    # A molded disk plugs the spout bell but not the teapot. Its broad outside edge
    # overlaps the clay wall and all designed exits pass through a real mill bore.
    disk=profile('Curved integral tea strainer',
        [(0.,-.95,0),(3.82,-.96,0),(7.62,-.54,0),(9.93,.39,0),(11.87,1.22,0),(FILTER_RAD,2.07,0),
         (FILTER_RAD,5.27,0),(11.65,5.18,0),(8.95,3.94,0),(6.15,3.48,0),(0.,2.44,0)],mats,'filter',92)
    from mathutils import Matrix
    disk.matrix_world=Matrix.Translation((.0468,0,.0247))@Matrix.Rotation(pi/2,4,'Y');repairs(disk)
    boolean(pot,disk,'UNION','Fuse perforated ceramic web onto body')
    arr=[]
    for y,z in coordinates():
        arr.append(cylinder_ends((40.5,y,z),(13.,0,0),FILTER_HOLE,mats[0]))
    bpy.ops.object.select_all(action='DESELECT')
    for o in arr:o.select_set(True)
    bpy.context.view_layer.objects.active=arr[-1];bpy.ops.object.join()
    boolean(pot,arr[-1],'DIFFERENCE','Nineteen pierced strainer bores')
    vent=cylinder_ends((VENT[0],VENT[1],50.1),(0,0,14.),.67,mats[0]);boolean(lid,vent,'DIFFERENCE','Open one lid vent')
def stabilize(obj):
    # Explicit triangulation of Boolean junctions so portable and native files use
    # the same narrow-fan triangulation instead of the exporter's separate tessellation.
    b=bmesh.new();b.from_mesh(obj.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.5e-8)
    bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4],quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.dissolve_degenerate(b,edges=list(b.edges),dist=3.5e-8)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
    if any(not e.is_manifold for e in b.edges):raise ValueError((obj.name,'native not watertight'))
    b.to_mesh(obj.data);b.free()
def main(tag,finish="iron"):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('keep all renders local')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    m=glaze(out,finish);pot=profile('Thrown body and continuous spout',POT,m);repairs(pot);knob_spout(pot,m);handle(pot,m);repairs(pot)
    lid=profile('Turned lid with seating lip',LID,m,'lid');repairs(lid);perforation(pot,lid,m);stabilize(pot);stabilize(lid)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
