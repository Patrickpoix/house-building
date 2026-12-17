"""Reopen both deliverables; compare thickness sampled on geometry with an actual backlit image."""
from pathlib import Path
import sys,json
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from lookdev import load,studio,orient,audit,seamless_backdrop
from vesper import ROOT,ASSET,BOTTOM,crest,depth
from estuary_relief import level

def waxpanel(out,scene,camera,mode,view,width,spp,patches):
    board=scene.objects["Moon and estuary relief"]
    exposure=scene.view_settings
    width=int(width);height=width*3//4
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.cycles.samples=int(spp);scene.cycles.adaptive_threshold=.012
    scene.cycles.max_bounces=8;scene.cycles.transmission_bounces=6
    path=out/f"{mode}-{view}-{width}.png"
    if path.exists(): raise FileExistsError(path)
    # Light plane is an external test illuminant, never exported with the screen.
    # Make it invisible only to primary and glossy rays, not light transmitted through porcelain.
    lamp=None
    if view in ("transmitted","flat-control","moon","reeds","hero-lit"):
        for light in (o for o in scene.objects if o.type=="LIGHT"):light.data.energy*=.16
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
        bpy.ops.mesh.primitive_plane_add(size=1.,location=(0.,.024,.09))
        lamp=bpy.context.object;lamp.rotation_euler.x=np.pi/2.;lamp.scale=(.31,.31,1.)
        lamp.visible_camera=False;lamp.visible_glossy=False
        mat=bpy.data.materials.new("Temporary diffuse window");mat.use_nodes=True
        nd=mat.node_tree.nodes.new("ShaderNodeEmission");nd.inputs["Color"].default_value=(1.,.925,.82,1.)
        nd.inputs["Strength"].default_value=3.65
        mat.node_tree.links.new(nd.outputs[0],mat.node_tree.nodes["Material Output"].inputs["Surface"])
        lamp.data.materials.append(mat)
    if view=="flat-control":
        # Flatten the relief only in this unsaved renderer, keeping the material and rear plane.
        xyz=np.empty((len(board.data.vertices),3),np.float32)
        board.data.vertices.foreach_get("co",xyz.ravel())
        if not np.allclose(board.matrix_world,np.eye(4),atol=1e-6):
            # GLB import may preserve an axis conversion on its object.
            m=np.asarray(board.matrix_world);world=xyz@m[:3,:3].T+m[:3,3]
            front=world[:,1]<-.0001;world[front,1]=-.00145
            xyz=(world-m[:3,3])@np.linalg.inv(m[:3,:3]).T
        else:xyz[xyz[:,1]<-.0001,1]=-.00145
        board.data.vertices.foreach_set("co",xyz.astype(np.float32).ravel());board.data.update()
    if view in ("transmitted","flat-control","reflected"):
        camera.location=(0.,-.35,.080);orient(camera,(0.,0.,.080))
        camera.data.type="ORTHO";camera.data.ortho_scale=.226
    else:
        pos,look,lens={
            "hero":((.162,-.348,.149),(.0,0.,.079),61),
            "hero-lit":((-.119,-.405,.141),(.0,0.,.079),60),
            "reverse":((-.152,.38,.151),(.0,0.,.079),65),
            "moon":((-.028,-.110,.134),(-.022,0.,.117),94),
            "reeds":((-.06,-.106,.068),(-.048,0.,.055),94),
            "joinery":((.074,-.116,.084),(.043,-.002,.022),91),
            "rim":((.092,-.092,.160),(.048,0.,.144),99),
        }[view]
        camera.location=pos;camera.data.lens=lens;orient(camera,look)
    bpy.context.view_layer.update()
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    if view not in ("transmitted","flat-control","reflected"):return
    # Read the saved PNG (same display transform), same central pixel boxes in all arms.
    im=bpy.data.images.load(str(path),check_existing=False)
    ar=np.empty((height,width,4),np.float32);im.pixels.foreach_get(ar.ravel())
    rows=[]
    for x,z,t in patches:
        nd=world_to_camera_view(scene,camera,Vector((x*.001,-t*.001,(z+BOTTOM)*.001)))
        px,py=int(nd.x*width),int(nd.y*height)
        rgb=ar[py-1:py+2,px-1:px+2,:3].mean(axis=(0,1))
        rows.append((x,z,t,float(np.dot(rgb,[.2126,.7152,.0722]))))
    q=np.asarray(rows)
    corr=np.corrcoef(q[:,2],q[:,3])[0,1]
    print("THICKNESS-LIGHT",mode,view,len(rows),round(corr,4),flush=True)
    jsonpath=out/f"{mode}-{view}-{width}-luminance.json"
    with jsonpath.open("x") as fp:json.dump({"sample_xy_mm_thickness_mm_linearY":rows,"pearson":corr},fp)

def rim_uv(board):
    mesh=board.data
    xyz=np.empty((len(mesh.vertices),3),np.float32);mesh.vertices.foreach_get("co",xyz.ravel())
    m=np.asarray(board.matrix_world);y=(xyz@m[:3,:3].T+m[:3,3])[:,1]
    vids=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get("vertex_index",vids)
    uv=np.empty((len(mesh.loops),2),np.float32);mesh.uv_layers.active.data.foreach_get("uv",uv.ravel())
    mesh.calc_loop_triangles();tris=np.empty((len(mesh.loop_triangles),3),np.int32)
    mesh.loop_triangles.foreach_get("loops",tris.ravel())
    sy=y[vids[tris]]
    edge=uv[tris[(sy.max(axis=1)>-.00001)&(sy.min(axis=1)<-.0004)]]
    p=edge[:,1]-edge[:,0];q=edge[:,2]-edge[:,0]
    ae=np.abs(p[:,0]*q[:,1]-p[:,1]*q[:,0])
    return len(ae),int(np.count_nonzero(ae<1e-12)),float(ae.min())

def main(tag,mode,view,w="960",spp="28"):
    out=ROOT/tag;scene=load(out,ASSET,mode)
    if view in ("audit","uv-audit"):
        metrics=rim_uv(scene.objects["Moon and estuary relief"])
        print("UV-RIM",mode,*metrics,flush=True)
        if view=="uv-audit":return
        if metrics[1] or metrics[0]<1000:raise ValueError("rim tangents undefined")
        rows=audit(scene,mode)
        with (out/f"audit-{mode}.json").open("x") as fp:json.dump(rows,fp)
        return
    board=scene.objects["Moon and estuary relief"];bpy.context.view_layer.update()
    inv=board.matrix_world.inverted()
    samples=[]
    for x in np.arange(-54.,55.,4.6):
        for z in np.arange(12.5,126.,4.2):
            if z>crest(x)-6.:continue
            # Ignore edges of steep pictorial transitions for the photometric control.
            slopes=[abs(float(depth(x+dx,z+dz)-depth(x,z))) for dx,dz in [(1.,0.),(-1.,0.),(0.,1.),(0.,-1.)]]
            if max(slopes)>.09:continue
            a=Vector((x*.001,-.02,(BOTTOM+z)*.001))
            b=Vector((x*.001,.02,(BOTTOM+z)*.001))
            af,p1,_,_=board.ray_cast(inv@a,inv.to_3x3()@Vector((0,1,0)))
            bf,p2,_,_=board.ray_cast(inv@b,inv.to_3x3()@Vector((0,-1,0)))
            if not(af and bf):raise ValueError("missing face")
            t=1000*((board.matrix_world@p2).y-(board.matrix_world@p1).y)
            samples.append([float(x),float(z),float(t)])
    assert len(samples)>370
    err=max(abs(t-depth(x,z)) for x,z,t in samples)
    print("GEOMETRY",mode,len(samples),min(r[2] for r in samples),max(r[2] for r in samples),err,flush=True)
    if err>.04:raise ValueError("thickness not preserved")
    camera=studio(scene)
    cove=seamless_backdrop()
    if view=="reverse":cove.rotation_euler.z=np.pi
    waxpanel(out,scene,camera,mode,view,w,spp,samples)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
