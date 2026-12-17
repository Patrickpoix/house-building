"""Independent real-mesh checks and Cycles macro views for the Calamus pen."""
from pathlib import Path
import sys,json
from math import sin,cos,pi,atan2
import numpy as np,bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from calamus import ASSET,ROOT,Z,NIB,VENT,VR,CAP_X,CAP_Y,MOUTH,PITCH,TL,top_z
from lookdev import load,studio,orient,seamless_backdrop,audit

def pos(ob):
    m=np.asarray(ob.matrix_world);me=ob.data;v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get("co",v.ravel())
    return v@m[:3,:3].T+m[:3,3]
def tree(ob,offset=None):
    v=pos(ob)
    if offset is not None:v=v+offset
    return BVHTree.FromPolygons(v.tolist(),[tuple(p.vertices) for p in ob.data.polygons])
def down(t,x,y):
    h=t.ray_cast(Vector(((NIB+x)*.001,y*.001,(Z+8.)*.001)),Vector((0,0,-1)),.02)
    return h[0]
def mm(x):return Vector(np.asarray(x)*.001)
def inspect(out,scene,mode):
    rows=audit(scene,mode);obs={o.name:o for o in scene.objects if o.type=="MESH"};b={k:tree(o) for k,o in obs.items()}
    nib=b["Chased nib / cut keyhole and slit"];feed=b["Ebonite feed / fins and ink groove"]
    def halfwidth(x):
        lo=0.;hi=1.
        if down(nib,x,0.) is not None:raise ValueError(("closed nib",x))
        if down(nib,x,hi) is None:hi=.20
        if down(nib,x,hi) is None:raise ValueError(("lost shoulder",x))
        for _ in range(18):
            m=(lo+hi)/2.;hit=down(nib,x,m)
            if hit is None:lo=m
            else:hi=m
        return (lo+hi)*.5
    vent=2*halfwidth(VENT);slit=[2*halfwidth(x) for x in np.linspace(VENT+VR+.14,26.07,23)]
    if not(1.14<vent<1.23 and .055<min(slit)<max(slit)<.119):raise ValueError(("bad opening",vent,slit))
    if down(nib,VENT-VR-.14,0.) is None or down(feed,VENT,0.) is None:raise ValueError("vent does not face the feed")
    head=b["Nib tip / right"];tail=b["Nib tip / left"]
    assert not head.overlap(tail) and nib.overlap(head) and nib.overlap(tail),"tip join"
    gap=min(tail.find_nearest(Vector(v))[3]*1000 for v in pos(obs["Nib tip / right"]))
    # Root inside ring: a real cross section, not a solid cap covering the nib.
    front=b["Section / sculpted grip"];cut=[]
    X=114.48
    for a in np.arange(48)*2*pi/48.:
        direction=Vector((0.,cos(a),sin(a)))
        o=mm([X,0.,Z]);ht=front.ray_cast(o,direction,.014)[0]
        if ht is not None:cut.append((ht-o).length*1000)
    front_gaps=[]
    for a in np.arange(180)*pi/90.:
        di=Vector((0.,cos(a),sin(a)));o=mm([X,0.,Z]);inn=front.ray_cast(o,di,.012)[0]
        for solid in [nib,feed]:
            surf=solid.ray_cast(o+di*.009,-di,.009)[0]
            if surf is not None and inn is not None:front_gaps.append((inn-surf).dot(di)*1000)
    if min(front_gaps)<.045:raise ValueError(("grip lip clips nib",min(front_gaps)))
    clip=b["Cap / bowed spring clip"];capbody=b["Cap / hollow barrel"]
    if not clip.overlap(b["Cap / crown collar"]):raise ValueError("clip not anchored")
    def clip_gap(x):
        o=mm([CAP_X+x,CAP_Y,Z]);di=Vector((0.,0.,1.));cp=clip.ray_cast(o,di,.013)[0]
        crown=capbody.ray_cast(o+di*.015,-di,.012)[0]
        if cp is None or crown is None:raise ValueError("clip not found")
        return (cp.z-crown.z)*1000.
    toe=[clip_gap(x) for x in np.linspace(7.35,10.,31)]
    mid=[clip_gap(x) for x in np.linspace(16.,41.,35)]
    if min(toe)<-.09 or min(toe)>.12 or min(mid)<.2:raise ValueError(("clip free space",min(toe),min(mid)))
    fluid=b["Reservoir / free ink surface"]
    liquid=[fluid.ray_cast(mm([85.,y,Z+6.]),Vector((0.,0.,-1)),.012)[0].z*1000-Z for y in [0.,1.5,-1.5,3.,-3.]]
    if not all(.5<h<1.0 for h in liquid):raise ValueError("flat fill not visible")
    mr=b["Section / male thread"];fr=b["Cap / female thread"]
    checks=[]
    for rot in np.linspace(0.,4.5*pi,13):
        shift=PITCH*rot/(2*pi)
        for x in np.linspace(.27+shift,TL-.24,13):
            for a in np.arange(24)*pi/12.:
                d=Vector((0.,cos(a),sin(a)));c=mm([MOUTH+x,0.,Z])
                p=mr.ray_cast(c+d*.008,-d,.005)[0]
                dl=Vector((0.,cos(a-rot),sin(a-rot)));cl=mm([CAP_X+x-shift,CAP_Y,Z])
                f=fr.ray_cast(cl,dl,.008)[0]
                if p is None or f is None:raise ValueError("missing physical thread")
                checks.append(1000*((f-cl).dot(dl)-(p-c).dot(d)))
    if min(checks)<.040:raise ValueError(("thread interference",min(checks)))
    # Translate the existing cap into its closed pose, without substituting envelopes for geometry.
    delta=np.array([MOUTH-CAP_X,-CAP_Y,0.])*.001
    caps={k:tree(o,delta) for k,o in obs.items() if k.startswith("Cap /")}
    collisions=[]
    for k,cap in caps.items():
        for other,otherb in b.items():
            if not other.startswith("Cap /") and cap.overlap(otherb):collisions.append((k,other))
    tip_v=np.vstack([pos(obs["Nib tip / left"]),pos(obs["Nib tip / right"])])
    best=tip_v[tip_v[:,0].argmax()];clear=[]
    for k,t in caps.items():
        p=t.ray_cast(Vector(best),Vector((1,0,0)),.03)[0]
        if p is not None:clear.append((p.x-best[0])*1000.)
    if not clear or min(clear)<1.:raise ValueError(("cap crown",clear))
    groove=[]
    for x in np.linspace(3.,13.8,1201):
        h=feed.ray_cast(mm([NIB+x,0.,Z-6.]),Vector((0,0,1)),.01)[0]
        if h is None:raise ValueError("missing lower collector")
        groove.append(h.z*1000)
    a=np.array(groove);peaks=np.flatnonzero((a[1:-1]>a[:-2])&(a[1:-1]>a[2:]))+1
    if len(peaks)<11:raise ValueError(("collector profiles",len(peaks)))
    stats=dict(meshes=len(rows),vent_width_mm=vent,slit_probes=len(slit),slit_mm=[min(slit),max(slit)],
            tipping_gap_mm=gap,front_lip_radial_clear_mm=min(front_gaps),clip_toe_gap_mm=min(toe),clip_mid_gap_mm=[min(mid),max(mid)],ink_surface_mm=liquid,front_bore_mm=[min(cut),max(cut)],engagement_samples=len(checks),
            thread_gap_mm=[min(checks),max(checks)],cap_tip_axial_gap_mm=float(min(clear)),
            collector_troughs=len(peaks),cap_crossings=collisions)
    print("INK-FIT",mode,json.dumps(stats),flush=True)
    with (out/("fit-"+mode+".json")).open("x") as fp:json.dump(stats,fp,indent=2)
    if collisions:raise ValueError(("closed cap intersects pen",collisions))
def main(tag,mode,view,w="960",spp="38"):
    out=ROOT/tag;scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=="audit":return inspect(out,scene,mode)
    obs=[o for o in scene.objects if o.type=="MESH"]
    if view=="closed":
        for o in obs:
            if o.name.startswith("Cap /"):o.matrix_world=Matrix.Translation(((MOUTH-CAP_X)*.001,-CAP_Y*.001,0.))@o.matrix_world
    if view=="feed":
        for o in obs:
            if not o.name.startswith("Cap /"):
                o.matrix_world=Matrix.Translation((0.,0.,Z*.001))@Matrix.Rotation(pi,4,"X")@Matrix.Translation((0.,0.,-Z*.001))@o.matrix_world
    bpy.context.view_layer.update()
    cam=studio(scene);c=seamless_backdrop()
    pos0,aim,sc={
      "pair":((.036,-.131,.242),(.073,.011,.008),.159),"closed":((.033,-.193,.180),(.073,.001,.009),.165),
      "nib":((.157,-.032,.083),(.128,0.,.010),.032),"vent":((.137,-.009,.081),(.126,0.,.011),.0115),
      "clip":((.083,.045,.103),(.072,.022,.015),.063),"feed":((.137,-.032,.115),(.124,.000,.009),.029),
      "window":((.102,-.040,.071),(.086,0.,.008),.030),"mouth":((.012,.008,.033),(.043,.023,.009),.027),
      "threads":((.114,-.046,.058),(.093,0.,.008),.021),
      "window-side":((.0858,-.102,.0086),(.0858,0.,.0085),.026),
    }[view];c.rotation_euler.z=atan2(aim[1]-pos0[1],aim[0]-pos0[0])
    cam.location=pos0;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=sc;cam.data.clip_start=.0008
    if view=="window-side":
        # Transmitted-light inspection: remove the separate cap from the sightline,
        # not the ink, reservoir or shell. This fixture is not saved or exported.
        for o in obs:
            if o.name.startswith("Cap /"):o.hide_render=True
        for ob in scene.objects:
            if ob.type=="LIGHT":ob.data.energy*=.66
        bpy.ops.mesh.primitive_plane_add(size=1.,location=(.086,.027,Z*.001))
        light=bpy.context.object;light.rotation_euler.x=pi/2;light.scale=(.075,.075,1.)
        light.visible_camera=False;light.visible_glossy=False
        mat=bpy.data.materials.new("Temporary transmitted light");mat.use_nodes=True
        em=mat.node_tree.nodes.new("ShaderNodeEmission");em.inputs["Strength"].default_value=2.4
        mat.node_tree.links.new(em.outputs[0],mat.node_tree.nodes["Material Output"].inputs["Surface"]);light.data.materials.append(mat)
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4;scene.cycles.samples=int(spp)
    dst=out/f"{mode}-{view}-{w}.png"
    if dst.exists():raise FileExistsError(dst)
    scene.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
