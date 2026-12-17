"""Audit the saved hollow knit and render its silhouettes, crossings, interior and edgings."""
import sys,json
from pathlib import Path
from math import pi,atan2
import numpy as np,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from bressay import ASSET,ROOT
from yarn_course import W,COURSES,shade,basis,strand
from lookdev import load,studio,orient,seamless_backdrop,audit

def coords(o):
    m=np.asarray(o.matrix_world);c=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get("co",c.ravel())
    return c@m[:3,:3].T+m[:3,3]
def tree(o):
    c=coords(o)
    return BVHTree.FromPolygons(c.tolist(),[tuple(f.vertices) for f in o.data.polygons])
def inspect(out,scene,mode):
    rows=audit(scene,mode);dg=bpy.context.evaluated_depsgraph_get();obs={o.name:o for o in scene.objects if o.type=='MESH'}
    body=obs["Continuous 36 turn yarn"];bound=tree(body);coverage={};distance={}
    c=json.loads((out/'construction.json').read_text());offset=float(c["floor_shift_mm"])
    endpts=(np.asarray(c["tuck_endpoints_mm"])+[0,0,offset])*.001
    bx=coords(body);res=[float((np.linalg.norm(bx-p,axis=1).min())*1000) for p in endpts]
    # End vertices are independently identified by world position on each actual deliverable.
    if max(res)>.08:raise ValueError(("lost yarn ends",res))
    for edge,j in [('Hem',0),('Neck',1)]:
        seen=set();strands=[];edist=[]
        for k in range(1,4):
            ob=obs[edge+" binding "+str(k)];b=tree(ob);cross=b.overlap(bound);strands.append(len(cross))
            edist.append(float(b.find_nearest(Vector(endpts[j]))[3]*1000))
            ids=list({h for h,_ in cross})
            me=ob.data;world=np.asarray(ob.matrix_world)
            v=np.asarray([tuple(me.polygons[i].center) for i in ids])@world[:3,:3].T+world[:3,3] if ids else []
            if len(v):seen.update((np.floor((np.arctan2(v[:,1],v[:,0])%(2*pi))*36/(2*pi))).astype(int).tolist())
        coverage[edge]=[len(seen),strands]
        target=tree(obs[edge+" binding 1"]);near,normal,_,d=target.find_nearest(Vector(endpts[j]))
        if (Vector(endpts[j])-near).dot(normal)>=0 or d*1000<.37:raise ValueError(("cut yarn end not buried",edge,d*1000))
        distance[edge]=d*1000
    fuzz=obs["Sparse fibre halo"];fm=fuzz.data;ft=tree(fuzz);over=ft.overlap(bound)
    e=np.empty((len(fm.edges),2),np.int32);fm.edges.foreach_get('vertices',e.ravel());lab=np.arange(len(fm.vertices),dtype=np.int32)
    for _ in range(20):
        prev=lab.copy();np.minimum.at(lab,e[:,0],prev[e[:,1]]);np.minimum.at(lab,e[:,1],prev[e[:,0]])
        lab=lab[lab]
        if np.array_equal(lab,prev):break
    first=np.empty(len(fm.polygons),np.int32);fm.polygons.foreach_get('loop_start',first)
    vertex=np.empty(len(fm.loops),np.int32);fm.loops.foreach_get('vertex_index',vertex)
    hit=np.array([a for a,_ in over],np.int32)
    links=int(len(np.unique(lab[vertex[first[hit]]])));fibres=len(np.unique(lab))
    if fibres!=c['flyaways'] or links!=fibres:raise ValueError(("uncaught flyaways",links,fibres))
    # Through the entire neck ellipse, no visual backing mesh is allowed.
    clear=0;asked=0
    for x in np.linspace(-49.,49.,17):
        for y in np.linspace(-35.,35.,13):
            if (x/50.)**2+(y/36.)**2>1.:continue
            asked+=1;hit=scene.ray_cast(dg,Vector((x*.001,y*.001,.218)),Vector((0,0,-1)),distance=.25)[0]
            clear+=int(not hit)
    if clear!=asked:raise ValueError(("closed neck opening",clear,asked))
    hits=0;count=0
    for j,z in enumerate(np.linspace(.044,.103,61)):
        for a in (np.arange(89)+.31+j*.151)*2*pi/89.:
            hits+=int(scene.ray_cast(dg,Vector((0.,0.,z)),Vector((np.cos(a),np.sin(a),0.)),distance=.198)[0]);count+=1
    stats=dict(meshes=len(rows),body_vertices=len(body.data.vertices),visible_neck_rays=[clear,asked],
        side_rays=count,hit_yarn=hits,side_pore_fraction=(count-hits)/count,binding_36_sectors=coverage,
        buried_cut_centres_mm=distance,end_vertex_error_mm=res,attached_flyaway_solids=[links,fibres])
    print("RIB-FIT",mode,json.dumps(stats),flush=True)
    with (out/("knit-fit-"+mode+".json")).open("x") as f:json.dump(stats,f,indent=2)
    if any(coverage[k][0]<34 or min(coverage[k][1])==0 for k in coverage):raise ValueError("loose trim sector")
    if not .03<stats['side_pore_fraction']<.82:raise ValueError("not an open knit")
def main(tag,mode,view,w="960",spp="36"):
    out=ROOT/tag;scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=="audit":return inspect(out,scene,mode)
    label=view
    if view.endswith('-bare'):
        scene.objects['Sparse fibre halo'].hide_render=True;view=view[:-5]
    cam=studio(scene);cove=seamless_backdrop()
    if view in ('cowl','nape','opening'):
        pos,aim,scale={
           'cowl':((.194,-.458,.277),(.0,.0,.071),.310),
           'nape':((-.211,.459,.246),(.0,.0,.071),.313),
           'opening':((.016,-.028,.526),(.0,.0,.086),.278)
        }[view]
    else:
        a,v,du,dv,height,scale={
          'rib':(-1.05,.47,.015,.082,.021,.048),
          'reverse':(1.38,.69,.012,-.091,.034,.057),
          'edge':(-.98,.977,.012,.081,.051,.063),
          'cast':(-2.16,.038,-.014,.121,.035,.070),
          'pores':(-1.55,.52,-.008,.072,.009,.026),
          'turn':(-.23,.88,.045,.08,.074,.052),
        }[view]
        a=np.asarray(a);v=np.asarray(v);tan,up,n=basis(a,v)
        aim=shade(a,v)*.001+np.array([0.,0.,.0013]);pos=aim+du*tan+dv*n+height*up
    cove.rotation_euler.z=atan2(aim[1]-pos[1],aim[0]-pos[0]);cam.location=pos;orient(cam,aim)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.data.clip_start=.001
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4;scene.cycles.samples=int(spp)
    dst=out/f"{mode}-{label}-{w}.png"
    if dst.exists():raise FileExistsError(dst)
    scene.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
