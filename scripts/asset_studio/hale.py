"""Hale-W05 low maple tray, actual wrapped lap and planar inset floor; original modern piece."""
from pathlib import Path
from math import pi,sin,cos
import sys,bpy,bmesh,numpy as np
from mathutils import Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from hale_bent import frame,A,B,L,bend_wall,sugar_maple,floor_maple
from lune import surface
from worsted import plain
ASSET='Hale-W05';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def oval_disc(name,contour,mat):
    n=252;pts=[];rows=[];f=[];uv=[]
    t=np.arange(n)*2*pi/n
    for ax,by,z in contour:
        i=len(pts)
        if not ax:pts.append([0,0,z]);rows.append([i]);continue
        pts.extend(np.c_[ax*np.cos(t),by*np.sin(t),np.full(n,z)])
        rows.append(list(range(i,i+n)))
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        for k in range(n):
            h=(k+1)%n
            if len(a)==1:line=[a[0],b[h],b[k]]
            elif len(b)==1:line=[a[k],a[h],b[0]]
            else:line=[a[k],a[h],b[h],b[k]]
            f.append(line);uv.extend([(pts[j][0]/368+.5,pts[j][1]/222+.5) for j in line])
    return surface(name,(np.array(pts)*.001).tolist(),f,uv,mat)
def tacks(copper,shell):
    from glove_web import source_bvh
    rail=source_bvh(shell)
    for j,(s,z) in enumerate([(12,9.6),(22,15.0),(36,13.5),(12,26.5),(27,31.0),(40,32.5)]):
        P,n=frame(s);a=np.r_[n,0.];D=Vector(a);face=rail.ray_cast(Vector(np.r_[P+n*4.2,z]*.001),-D,.009)[0]
        if face is None:raise ValueError('Floating tack')
        loc=face+D*.00018;rad=.00125 if j not in (2,5) else .00109
        bpy.ops.mesh.primitive_uv_sphere_add(segments=22,ring_count=12,location=loc)
        c=bpy.context.object;c.name='Hammered copper tack head %02d'%(j+1);c.scale=(rad,rad,.00053);c.rotation_euler=Vector(a).to_track_quat('Z','Y').to_euler()
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);c.data.materials.append(copper)
        for f in c.data.polygons:f.use_smooth=True
def fixNormals(o):
    b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(o.data);b.free()
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local-only folder')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    m=sugar_maple(out);shell=bend_wall(m);fixNormals(shell)
    st=floor_maple(out);floor=oval_disc('Fitted maple bottom',[(0,0,3.),(A-9,B-9,3.),(A-4.09,B-4.06,3.40),(A-2.43,B-2.42,5.01),
          (A-1.9,B-1.82,6.11),(A-2.31,B-2.21,8.51),(A-3.12,B-3.14,9.44),(A-9.,B-9.,9.63),(0,0,9.64)],st);fixNormals(floor)
    c=plain('Soft aged copper tack',(.434,.206,.111),.49);c.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.62;tacks(c,shell)
    felt=plain('Coffee cork footing',(.176,.102,.060),.77)
    for j,(x,y) in enumerate([(-103,-58),(103,-58),(-103,58),(103,58)]):
        f=oval_disc('Thin cork foot '+str(j+1),[(0,0,.0),(9.0,9.0,.0),(10.1,10.1,.21),(10.3,10.3,2.61),(9.82,9.82,3.15),(0,0,3.15)],felt)
        f.location.x=x*.001;f.location.y=y*.001;fixNormals(f)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
