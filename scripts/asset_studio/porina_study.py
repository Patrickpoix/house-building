"""Check real aperture silhouettes, straw wall thickness, stalk joins and each seta on both deliverables."""
from pathlib import Path
import sys,json
from math import pi,cos,sin
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from lookdev import load,studio,orient,audit,seamless_backdrop
from porina import ASSET,ROOT,HEADS,frame,mount,fork_base

def tree(ob):
    me=ob.data
    xyz=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get("co",xyz.ravel())
    m=np.asarray(ob.matrix_world);pos=xyz@m[:3,:3].T+m[:3,3]
    return BVHTree.FromPolygons(pos.tolist(),[tuple(p.vertices) for p in me.polygons])

def hair_links(ob,host,bvh):
    me=ob.data;parent=list(range(len(me.vertices)))
    def root(i):
        while i!=parent[i]:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for edge in me.edges:
        a,b=edge.vertices
        parent[root(a)]=root(b)
    ids={root(i) for i in range(len(parent))}
    crosses=bvh[ob.name].overlap(bvh[host.name])
    contact={root(me.polygons[i].vertices[0]) for i,_ in crosses}
    return len(ids),len(contact)

def inspect(out,scene,mode):
    rows=audit(scene,mode);dg=bpy.context.evaluated_depsgraph_get()
    solids={o.name:o for o in scene.objects if o.type=="MESH"}
    bvh={k:tree(o) for k,o in solids.items()}
    findings={}
    for j,(name,p,ax,H,R,lanes,rot) in enumerate(HEADS):
        body=name+" / pierced capsule";lid=name+" / stigma disc";stalk=name+" / peduncle";seta=name+" / setae"
        assert bvh[body].overlap(bvh[lid]),"detached stigma disc"
        assert bvh[stalk].overlap(bvh[body]),"detached fruit"
        n,contact=hair_links(solids[seta],solids[stalk],bvh)
        if contact!=n:raise ValueError(("disconnected hairs",name,n,contact))
        angles=rot+(np.arange(lanes)+.5)*2*pi/lanes
        pose=frame(ax)
        def ray(a,rel,do_scene=True):
            q=np.array([cos(a),sin(a),0.]);v=q@np.stack(pose)
            q0=np.array([.31*rel**2,-.15*rel**2,H*rel])
            center=Vector(mount(p,ax,q0));radius=R*.001*1.55;origin=center+Vector(v)*radius
            if do_scene:
                return scene.ray_cast(dg,origin,-Vector(v),distance=radius)[0]
            a1=bvh[body].ray_cast(origin,-Vector(v),radius)
            a2=bvh[body].ray_cast(center,Vector(v),radius)
            if a1[0] is None or a2[0] is None:raise ValueError("missing shell")
            return 1000.*(a1[0]-a2[0]).length
        aperture=[];width=[];wall=[]
        for angle in angles:
            assert not ray(angle,.864),"sealed pore"
            assert ray(angle-pi/lanes,.864),"lost dividing wall"
            assert ray(angle,.794) and ray(angle,.925),"lost pore rim"
            zm=np.linspace(.786,.94,87)
            free=np.array([not ray(angle,float(z)) for z in zm])
            aperture.append(float(free.sum()*(zm[1]-zm[0])*H))
            az=np.linspace(-pi/lanes,pi/lanes,65)
            clear=np.array([not ray(angle+delta,.864) for delta in az])
            width.append(float(clear.sum()*(az[1]-az[0])*.90*R))
            wall.append(float(ray(angle-.6*pi/lanes,.68,False)))
        findings[name]={"open":len(aperture),"height_mm":aperture,"arc_width_mm":width,
                        "sidewall_mm":wall,"attached_setae":contact}
    assert bvh["Crown / peduncle"].overlap(bvh["Satellite / peduncle"]),"fork gap"
    base=fork_base();start=Vector(base)*.001
    axis=Vector(np.array([-8.,3.,85.])-base).normalized()
    sprig=solids["Satellite / peduncle"]
    rim=[sprig.matrix_world@vv.co for vv in sprig.data.vertices]
    cap=[v for v in rim if abs((v-start).dot(axis))<.000014 and (v-start).length<.00085]
    if len(cap)<30:raise ValueError("failed to identify real lower cut face")
    distances=[]
    for pt in cap:
        nearest,normal,_,d=bvh["Crown / peduncle"].find_nearest(pt)
        if (pt-nearest).dot(normal)>=0:raise ValueError("exposed lateral stem cut")
        distances.append(float(d*1000))
    stats=dict(meshes=len(rows),heads=findings,branch_cap_points=len(cap),
               min_branch_burial_mm=min(distances))
    print("BURIED-CAP",mode,len(cap),min(distances),flush=True)
    target=out/f"apertures-{mode}.json"
    with target.open("x") as f:json.dump(stats,f,indent=2)
    for k,x in findings.items():
        print("APERTURES",mode,k,x["open"],np.round([min(x["height_mm"]),max(x["height_mm"]),
              min(x["arc_width_mm"]),max(x["arc_width_mm"]),min(x["sidewall_mm"]),max(x["sidewall_mm"])],4),
              x["attached_setae"],flush=True)

def main(tag,mode,view,w="1088",spp="42"):
    out=ROOT/tag;scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=="audit":return inspect(out,scene,mode)
    camera=studio(scene);cove=seamless_backdrop()
    pos,aim,lens={
      "spray":((.057,-.38,.159),(-.002,0.,.090),59),
      "crown":((.036,-.057,.195),(.015,0.,.172),79),
      "disc":((.024,-.027,.216),(.016,.001,.177),98),
      "port":((.018,-.034,.178),(.016,-.004,.176),79),
      "small":((-.075,-.041,.153),(-.030,.009,.131),80),
      "fork":((-.025,-.075,.090),(-.003,.001,.063),97),
      "hairs":((.029,-.039,.151),(.011,.003,.150),100),
      "rear":((-.077,.37,.167),(-.003,.002,.090),57),
    }[view]
    from math import atan2
    cove.rotation_euler.z=atan2(aim[1]-pos[1],aim[0]-pos[0])
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4
    scene.cycles.samples=int(spp)
    camera.location=pos;camera.data.lens=lens;orient(camera,aim);camera.data.clip_start=.001
    if view in ('spray','rear'):
        camera.data.type='ORTHO';camera.data.ortho_scale=.271
    dst=out/f"{mode}-{view}-{w}.png"
    if dst.exists():raise FileExistsError(dst)
    scene.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
