"""Verify the actual bores, leaf seats and solid pleats, then render front and reverse studies."""
import sys,json
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from math import pi,sin,cos,atan2
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from lookdev import load,audit,studio,orient,seamless_backdrop
from aurelia import ASSET,ROOT,Z,COUNT,THETA,angle

def geometry(ob):
    me=ob.data;c=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get("co",c.ravel())
    m=np.asarray(ob.matrix_world);return c@m[:3,:3].T+m[:3,3]
def bvh(ob):
    return BVHTree.FromPolygons(geometry(ob).tolist(),[tuple(p.vertices) for p in ob.data.polygons])
def names(i):return ("Guard " if i in (0,COUNT-1) else "Slip ")+f"{i+1:02d}"
def audit_fan(scene,mode):
    if mode=='blend':return audit(scene,mode)
    # glTF may split normals as well as UVs on parts of a single stick. Inspect coincidence on an
    # unsaved BMesh only. Keep every delivered vertex unchanged for independent ray checks.
    import bmesh
    rows=[];rawsum=0
    for ob in scene.objects:
        if ob.type!='MESH':continue
        bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges);rawsum+=raw
        if raw:bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
        remaining=sum(not e.is_manifold for e in bm.edges)
        if remaining or any(f.calc_area()<1e-13 for f in bm.faces) or bm.calc_volume(signed=True)<=0. or not ob.data.uv_layers:
            raise ValueError(('invalid embedded mesh',ob.name,raw,remaining))
        rows.append((ob.name,raw,remaining));bm.free()
    print('GLB continuity 1 nm',len(rows),rawsum,flush=True);return rows

def test(out,scene,mode):
    rows=audit_fan(scene,mode);trees={ob.name:bvh(ob) for ob in scene.objects if ob.type=="MESH"};problems=[]
    slips=[trees[names(i)] for i in range(COUNT)];pivot=trees["Single pivot"];paper=trees["Continuous printed paper leaf"]
    gaps=[];hub_clear=[]
    for i,b in enumerate(slips):
        for j in range(i):
            if b.overlap(slips[j]):problems.append(f"crossed bamboo sticks: {j+1}/{i+1}")
        z=Z[i]*.001
        for a in np.arange(48)*2*pi/48.:
            d=Vector([cos(a),sin(a),0]);o=Vector([0.,0.,z]);a0=b.ray_cast(o,d,.01)[0];a1=pivot.ray_cast(o,d,.003)[0]
            if a0 is None or a1 is None:raise ValueError(("lost pivot/bore",i))
            hub_clear.append((a0-a1).dot(d)*1000.)
        for r in np.linspace(87.,194.5,24):
            t=THETA[i];xx,yy=.001*r*np.array([sin(t),cos(t)])
            if i in (0,COUNT-1):
                # Test 0.25 mm inside an edge guard, not on an indeterminate boundary ray.
                shift=.00025 if i==0 else -.00025;xx+=shift*cos(t);yy-=shift*sin(t)
            a0=b.ray_cast(Vector((xx,yy,.055)),Vector((0.,0.,-1.)),.07)[0]
            a1=paper.ray_cast(Vector((xx,yy,-.015)),Vector((0.,0.,1.)),.07)[0]
            if a0 is None or a1 is None:raise ValueError(("missing paper seat",i,r))
            gaps.append(1000*(a1.z-a0.z))
    if min(hub_clear)<.035 or max(hub_clear)>.11:problems.append("pivot clearance")
    if min(gaps)<-.14 or max(gaps)>.035:problems.append("gap at paper seats")
    crests=[];gauge=[]
    def sight(s,r,d=-1.):
        a=angle(np.clip(s,.004,COUNT-1-.004));xx,yy=r*.001*np.array([sin(a),cos(a)])
        hit=paper.ray_cast(Vector((xx,yy,.05 if d<0 else -.01)),Vector((0.,0.,d)),.09)[0]
        if hit is None:raise ValueError(("missing fold",s,r))
        return 1000.*hit.z
    for i in range(COUNT-1):
        z0,z1,z2=[sight(i+t,151.) for t in [0.,.5,1.]]
        crests.append(z1-(z0+z2)*.5)
        for s in [.2,.5,.8]:gauge.append(sight(i+s,151.)-sight(i+s,151.,1.))
    if min(crests)<2.7:problems.append("collapsed pleat")
    if min(gauge)<.12 or max(gauge)>.23:problems.append("lost paper thickness")
    stats=dict(meshes=len(rows),bores=len(hub_clear),radial_clearance_mm=[min(hub_clear),max(hub_clear)],
               seat_samples=len(gaps),under_leaf_gap_mm=[min(gaps),max(gaps)],crest_heights_mm=[min(crests),max(crests)],
               vertical_paper_gauge_mm=[min(gauge),max(gauge)],stick_collisions=problems)
    print("FAN-FIT",mode,json.dumps(stats),flush=True)
    with (out/("fit-"+mode+".json")).open("x") as f:json.dump(stats,f,indent=2)
    if problems:raise ValueError("; ".join(problems))
def main(tag,mode,view,w="960",spp="40"):
    out=ROOT/tag;scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=="audit":return test(out,scene,mode)
    obs=[o for o in scene.objects if o.type=="MESH"]
    if view in ("reverse","glue"):
        m=Matrix.Rotation(pi,4,"Y")
        for ob in obs:ob.matrix_world=m@ob.matrix_world
    # Seat the display pose on its lowest actual points. Capture poses are never saved to the asset.
    lean=Matrix.Rotation(-.048 if view not in ("reverse","glue") else .020,4,"X")
    for ob in obs:ob.matrix_world=lean@ob.matrix_world
    bpy.context.view_layer.update()
    lo=min(float(geometry(ob)[:,2].min()) for ob in obs)
    for ob in obs:ob.matrix_world=Matrix.Translation((0.,0.,-lo+.000004))@ob.matrix_world
    bpy.context.view_layer.update();cam=studio(scene);cove=seamless_backdrop()
    pos,aim,scale={
      "fan":((-.115,-.391,.524),(.0,.086,.008),.426),
      "face":((0.,.077,.60),(.0,.079,.003),.431),
      "reverse":((-.085,-.331,.450),(.0,.086,.008),.422),
      "hinge":((-.032,-.073,.104),(0.,.012,.007),.060),
      "paper":((-.063,.095,.167),(-.045,.142,.013),.090),
      "fold":((.107,.300,.079),(.058,.161,.014),.100),
      "guard":((.185,.020,.062),(.144,.054,.012),.078),
      "glue":((-.092,.066,.107),(-.061,.123,.008),.082),
    }[view]
    cove.rotation_euler.z=atan2(aim[1]-pos[1],aim[0]-pos[0])
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.data.clip_start=.001
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4;scene.cycles.samples=int(spp)
    dst=out/f"{mode}-{view}-{w}.png"
    if dst.exists():raise FileExistsError(dst)
    scene.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
