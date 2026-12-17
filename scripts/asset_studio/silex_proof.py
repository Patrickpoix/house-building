"""Independent, non-saving checks of the swivel and a scale target in both deliverables."""
from pathlib import Path
import sys
from math import pi,cos,sin
import numpy as np
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import load,studio,orient
from silex import ASSET,ROOT,Z,X,T,RI,R


def mesh_data(ob):
    points=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
    ob.data.vertices.foreach_get("co",points)
    indices=np.empty(len(ob.data.loop_triangles)*3,dtype=np.int32)
    assert indices.size
    ob.data.loop_triangles.foreach_get("vertices",indices)
    world=np.array(ob.matrix_world)
    return 1000*(points.reshape(-1,3)@world[:3,:3].T+world[:3,3]),indices.reshape(-1,3)


def parts(group):
    v,f=[],[]
    count=0
    for ob in group:
        p,q=mesh_data(ob)
        v.append(p)
        f.append(count+q)
        count+=len(p)
    return np.vstack(v),np.vstack(f).tolist()


def check(static,movers):
    points,faces=parts(static)
    fixed=BVHTree.FromPolygons(points.tolist(),faces,all_triangles=True)
    vertices,tri=parts(movers)
    for deg in range(0,181,15):
        a=deg*pi/180
        xyz=vertices@np.array(((cos(a),sin(a),0),(-sin(a),cos(a),0),(0,0,1)))
        moving=BVHTree.FromPolygons(xyz.tolist(),tri,all_triangles=True)
        if fixed.overlap(moving):
            raise ValueError(f"Swivel collision at {deg} degrees")
    # Continuous bound, including angles between samples. All fixed parts in the
    # axial slab of the moving set must be contained in the pivot hole.
    def cloud(name):
        return mesh_data(bpy.data.objects[name])[0]
    lowest,highest=min(vertices[:,2]),max(vertices[:,2])
    axial=min(lowest-max(cloud("Back washer")[:,2]),min(cloud("Front washer")[:,2])-highest)
    shell=min(lowest-max(cloud("Lower plate")[:,2]),min(cloud("Upper plate")[:,2])-highest)
    glass=cloud("Crown glass")
    glass_gap=min(glass[:,2].min()-cloud("Lower plate")[:,2].max(),
                  cloud("Upper plate")[:,2].min()-glass[:,2].max())
    pin=cloud("Pivot pin")
    radial=np.linalg.norm(pin[(pin[:,2]>.60)&(pin[:,2]<11.77),:2],axis=1).max()
    hub=cloud("Swivel journal")
    apothem=np.linalg.norm(hub[:,:2],axis=1).min()*cos(pi/128)
    assert axial>.049 and shell>.45 and glass_gap>1.66 and apothem-radial>.05
    assert len(movers)==9
    print("CHECK",len(movers),"13 poses","axial/plate/glass/bore mm",
          np.round((axial,shell,glass_gap,apothem-radial),5),flush=True)


def target(scene):
    # 2 mm graduations. Uniform self-lit card prevents object shadows from shifting
    # measured line centroids. The rig is temporary and is not exported.
    def ink(name,value):
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        s=mat.node_tree.nodes["Principled BSDF"].inputs
        s["Base Color"].default_value=(value,value,value,1)
        s["Emission Color"].default_value=(value,value,value,1)
        s["Emission Strength"].default_value=.82
        return mat
    white=ink("Temporary paper",.83)
    black=ink("Temporary ink",.003)
    verts,faces=[],[]
    def rectangle(x,y,w,h,z):
        m=len(verts)
        verts.extend([(.001*(X+x+i*w),.001*(y+j*h),z) for i,j in ((0,0),(1,0),(1,1),(0,1))])
        faces.append((m,m+1,m+2,m+3))
    rectangle(-31,-23,62,46,.00010)
    for i in range(-15,16):
        rectangle(i*2-.091,-12,.182,24,.00011)
        rectangle(i*2-.15,12.75,.30,1.7 if i%5==0 else .88,.00011)
    for i in (-1,1):
        rectangle(-30,i*12.38-.08,60,.16,.00011)
    me=bpy.data.meshes.new("2 mm target")
    me.from_pydata(verts,[],faces)
    me.update()
    ob=bpy.data.objects.new(me.name,me)
    scene.collection.objects.link(ob)
    me.materials.append(white)
    me.materials.append(black)
    for p in list(me.polygons)[1:]:
        p.material_index=1


def proof(version,mode):
    folder=ROOT/version
    scene=load(folder,ASSET,mode)
    bpy.context.view_layer.update()
    pivot=bpy.data.objects["Swivel / open 0 closed 180"]
    moving=list(pivot.children)
    fixed=[o for o in scene.objects if o.type=="MESH" and o not in moving]
    check(fixed,moving)
    nodes=bpy.data.objects["Crown glass"].data.materials[0].node_tree.nodes
    shader=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    print("CHECK IOR",shader.inputs["IOR"].default_value,
          shader.inputs["Transmission Weight"].default_value,flush=True)
    camera=studio(scene)
    scene.render.resolution_x=1200
    scene.render.resolution_y=900
    scene.cycles.samples=32
    def frame(view):
        p=folder/f"{mode}-{view}-1200.png"
        if p.exists():
            raise FileExistsError(p)
        scene.render.filepath=str(p)
        bpy.ops.render.render(write_still=True)
        print("SAVED",p.name,flush=True)
    initial=pivot.matrix_world.copy()
    pivot.matrix_world=Matrix.Rotation(pi,4,"Z")@initial
    camera.location=(.014,-.069,.089)
    camera.data.lens=55
    orient(camera,(-.019,0,.005))
    frame("closed")
    pivot.matrix_world=initial
    offset=Matrix.Translation((0,0,.03211-Z*.001))
    for piece in fixed+[pivot]:
        piece.matrix_world=offset@piece.matrix_world
    for ob in scene.objects:
        if ob.type=="LIGHT":
            ob.data.energy*=.09
    target(scene)
    scene.cycles.use_denoising=False
    camera.location=(X*.001,0,.14)
    camera.rotation_euler=(0,0,0)
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.054
    frame("chart")
    if mode=="blend":
        for ob in fixed+moving:
            ob.hide_render=True
        frame("reference")


def measure(version):
    """Compare measured pixel pitch to the paraxial limit, not a loupe rating."""
    folder=ROOT/version
    q=(RI-1)*T/(RI*R)
    power=(RI-1)*(2-q)/R
    print("CHECK paraxial EFL mm",round(1/power,4),
          "chart limit",round(1/(1-q-(32-T*.5)*power),4))
    for view in ("blend-reference","blend-chart","glb-chart"):
        image=bpy.data.images.load(str(folder/(view+"-1200.png")),check_existing=False)
        image.colorspace_settings.name="Non-Color"
        rgba=np.empty(4*1200*900,np.float32)
        image.pixels.foreach_get(rgba)
        rgb=rgba.reshape(900,1200,4)[423:477,:,:3].mean(axis=0)
        gray=(rgb@np.array([.299,.587,.114]))*255
        dark=np.where(gray<120)[0]
        groups=np.split(dark,np.where(np.diff(dark)>1)[0]+1)
        centers=np.array([np.average(g,weights=200-gray[g]) for g in groups if 3<=len(g)<=19])
        central=np.sort(centers[np.argsort(abs(centers-599.5))[:5]])
        if len(central)!=5 or abs(central[2]-599.5)>1:
            raise ValueError("Could not isolate target")
        pitch=(central[3]-central[1])/2
        if view=="blend-reference":
            baseline=pitch
        print("CHECK",view,"pitch px",round(pitch,3),"ratio",round(pitch/baseline,4))


if __name__=="__main__":
    version,mode=sys.argv[sys.argv.index("--")+1:]
    if not version.startswith("r") or not version[1:].isdigit():
        raise ValueError("Expected revision number")
    if mode=="measure":
        measure(version)
    elif mode in ("blend","glb"):
        proof(version,mode)
    else:
        raise ValueError("Expected blend, glb or measure")
