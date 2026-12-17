"""Delivery checks for Iride: enclosure, cane separation and real-mesh refraction/optical control."""
from pathlib import Path
import json,sys,math
import numpy as np,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from iride import ROOT,ASSET,BED,CASE
from lookdev import load,studio,orient,audit,seamless_backdrop
def geom(o):
    v=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get("co",v.ravel())
    m=np.asarray(o.matrix_world);v=v@m[:3,:3].T+m[:3,3]
    return v,BVHTree.FromPolygons(v.tolist(),[tuple(f.vertices) for f in o.data.polygons])
def optical(bulk,core,direct=False):
    o=Vector((0,0,.085));D=Vector((0,0,-1));hit=[]
    for x in np.linspace(-.009,.009,1441):
        o.x=x
        if direct:r=core.ray_cast(o,D,.1)[0]
        else:
            p,N,_,_=bulk.ray_cast(o,D,.1);ci=-D.dot(N)
            k=1.-(1./1.522)**2*(1.-ci*ci)
            t=(D/1.522+(ci/1.522-math.sqrt(max(0.,k)))*N).normalized()
            r=core.ray_cast(p+t*.000002,t,.10)[0]
        if r is not None:hit.append(float(x*1000.))
    if not hit:return 0.
    return max(hit)-min(hit)
def report(out,scene,mode):
    audit(scene,mode);c=geom(scene.objects[CASE])[1];bed=geom(scene.objects[BED]);obs=sorted([o for o in scene.objects if o.name.startswith('Cane ')],key=lambda o:o.name)
    if len(obs)!=49:raise ValueError("missing artworks")
    shapes=[];clear=[];points=0
    for o in obs+[scene.objects[BED]]:
        v,b=geom(o);ix=np.linspace(0,len(v)-1,min(321,len(v))).astype(int)
        for vx,vy,vz in v[ix]:
            top=c.ray_cast(Vector((vx,vy,.086)),Vector((0,0,-1)),.12)[0]
            bot=c.ray_cast(Vector((vx,vy,-.018)),Vector((0,0,1)),.12)[0]
            if top is None or bot is None:raise ValueError("outside casing")
            clear.extend([(top.z-vz)*1000.,(vz-bot.z)*1000.]);points+=1
        if o.name!=BED:
            if b.overlap(bed[1]):raise ValueError("frit ground touches cane")
            shapes.append((v,b))
    hits=0
    for i,(v,b) in enumerate(shapes):
        for v2,b2 in shapes[:i]:
            if b.overlap(b2):hits+=1
    control=optical(c,shapes[0][1],True);glass=optical(c,shapes[0][1])
    stats={'canes':len(shapes),'shell_enclosure_samples':points,'minimum_vertical_glass_mm':round(float(min(clear)),4),'overlapping_cane_pairs':hits,'centreline_width_mm':[control,glass],'ratio':round(glass/control,5)}
    print('IRIDE',mode,json.dumps(stats),flush=True)
    if hits or min(clear)<.14 or glass<=control:raise ValueError(stats)
    with (out/('glass-fit-'+mode+'.json')).open('x') as f:json.dump(stats,f,indent=2)
def sectional(out,scene,mode):
    # A lower point of the tilted cane must be compared to the frit at that same
    # x,y, not to the highest or centre point of the curved bedding.
    bed=geom(scene.objects[BED])[1];g=[];per=[]
    for o in sorted(scene.objects,key=lambda obj:obj.name):
        if not o.name.startswith('Cane '):continue
        v,_=geom(o);ix=np.linspace(0,len(v)-1,801).astype(int);one=[]
        for x,y,z in v[ix]:
            hit=bed.ray_cast(Vector((x,y,.064)),Vector((0,0,-1)),.10)[0]
            if hit is None:raise ValueError("cane extended beyond bedding silhouette")
            one.append(float((z-hit.z)*1000.))
        g.extend(one);per.append(float(min(one)))
    stats=dict(canes=len(per),tested=len(g),min_vertical_bedding_mm=min(g),minima_range_mm=[min(per),max(per)])
    if not per or min(g)<=0.:raise ValueError(stats)
    print('SECTION',mode,stats,flush=True)
    with (out/('glass-section-'+mode+'.json')).open('x') as f:json.dump(stats,f,indent=2)
def main(tag,mode,view,w="960",spp="48"):
    out=ROOT/tag;scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=="audit":return report(out,scene,mode)
    if view=="section":return sectional(out,scene,mode)
    cam=studio(scene);back=seamless_backdrop()
    # Feather reflections as narrow strip lights rather than masking the upper rings
    # with the standard furniture studio's two big grey-white rectangular reflections.
    for o in scene.objects:
        if o.type!="LIGHT":continue
        ob=o.data;ob.size*=.18;ob.size_y*=1.21;ob.energy*=.68
        o.location.x*=1.37;o.location.z*=.76
        orient(o,(0,0,.018))
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.268,.278,.301,1.)
    scene.cycles.max_bounces=14;scene.cycles.transmission_bounces=10
    if view in ('uncovered','control','bare-optic'):scene.objects[CASE].hide_render=True
    if view in ('optic','bare-optic'):
        # Only the selected cane rendered yellow, all else black, under same orthographic camera.
        for o in scene.objects:
            if not(o.name.startswith('Cane ') or o.name==BED):continue
            mat=bpy.data.materials.new("Temporary optic mask "+o.name);mat.use_nodes=True
            tree=mat.node_tree;s=tree.nodes.new("ShaderNodeEmission")
            s.inputs["Color"].default_value=((1.,.12,.003,1.) if o.name=="Cane 00" else (.001,.001,.001,1.))
            tree.links.new(s.outputs[0],tree.nodes["Material Output"].inputs["Surface"])
            for m in o.material_slots:m.material=mat
        for o in scene.objects:
            if o.type=="LIGHT":o.hide_render=True
        scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.0001,.0001,.0001,1.)
    az={
      "hero":((.098,-.172,.144),(0.,.0,.019),.094),"halo":((.007,-.016,.201),(0.,0.,.012),.084),
      "facet":((.062,-.099,.061),(.002,-.012,.021),.046),"botanical":((.018,-.027,.207),(.003,.004,.014),.041),
      "lace":((.123,-.090,.138),(.014,-.010,.013),.049),"side":((.012,-.162,.065),(0.,0.,.017),.09),
      "control":((.007,-.016,.201),(0.,0.,.012),.084),"uncovered":((.098,-.172,.144),(0.,0.,.019),.094),
      "optic":((0.,0.,.21),(0.,0.,0.),.028),"bare-optic":((0.,0.,.21),(0.,0.,0.),.028)}[view]
    pos,aim,size=az;cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=size;cam.data.clip_start=.001
    back.rotation_euler.z=math.atan2(aim[1]-pos[1],aim[0]-pos[0])
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4;scene.cycles.samples=int(spp)
    dest=out/f"{mode}-{view}-{w}.png"
    if dest.exists():raise FileExistsError(dest)
    scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
