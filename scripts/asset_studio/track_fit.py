"""Repose an actual tambour from delivered geometry and test curved guide, end capture and storage."""
from pathlib import Path
from math import pi,atan2
import sys,json,numpy as np,bpy,bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Matrix,Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from rivo import ASSET,ROOT,HOME,MAX,START,COUNT,PITCH,rigid,backing
from tambour_track import track,L,C,R,STRAIGHT,ARC
from lookdev import load,studio,orient,seamless_backdrop,audit
def coords(o):
    v=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get("co",v.ravel())
    m=np.asarray(o.matrix_world);return v@m[:3,:3].T+m[:3,3]
def bv(o,v):return BVHTree.FromPolygons(v.tolist(),[tuple(f.vertices) for f in o.data.polygons])
def delta(i,x):return rigid(START+x+(i+.5)*PITCH)@rigid(START+HOME+(i+.5)*PITCH).inverted()
def seam_check(sc):
    # glTF separates faces at shading and UV seams; the imported visible asset is
    # unmodified. Check a temporary mesh per component at a 1-nanometre weld threshold.
    before=0;count=0
    for o in sc.objects:
        if o.type!='MESH':continue
        bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world);count+=1
        raw=sum(not e.is_manifold for e in bm.edges);before+=raw
        if raw:bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
        bad=sum(not e.is_manifold for e in bm.edges);small=sum(f.calc_area()<1e-13 for f in bm.faces)
        vol=bm.calc_volume(signed=True);bm.free()
        if bad or small or vol<=0 or not o.data.uv_layers:raise ValueError((o.name,raw,bad,small,vol))
    return [count,before]
def inspect(out,sc,mode):
    if mode=='blend':audit(sc,mode)
    seam=seam_check(sc)
    reeds=[sc.objects['Reed %02d'%i] for i in range(COUNT)];vs=[coords(o) for o in reeds]
    fixed=[o for o in sc.objects if o.type=='MESH' and not(o in reeds or o.name in ('Linen sail','Turned brass finger pull'))]
    boxes=[(xyz.min(axis=0),xyz.max(axis=0),bv(o,xyz),o.name) for o in fixed for xyz in [coords(o)]]
    knob=sc.objects['Turned brass finger pull'];kn=coords(knob);hits=[];widths=[];gaps=[];capture=[];poses=np.linspace(0,MAX,39);checked=0
    def intersects(box,raw):
        lo,hi,b=box;return np.all(lo<=raw[1]) and np.all(hi>=raw[0]) and bool(b.overlap(raw[2]))
    for x in poses:
        obs=[];points=[]
        for i,(o,v) in enumerate(zip(reeds+[knob],vs+[kn])):
            m=np.asarray(delta(i if i<COUNT else 0,float(x)));w=v@m[:3,:3].T+m[:3,3]
            if i<COUNT:
                upper=w[:,2].max()*1000.;lower=w[:,2].min()*1000.
                capture.append(min(upper-92.2,9.8-lower));points.append(w)
            b=(w.min(axis=0),w.max(axis=0),bv(o,w));obs.append(b)
            for s in boxes:
                if intersects(b,s):hits.append((round(float(x),2),o.name,s[3]))
            if i<COUNT and i>0 and intersects(b,obs[i-1]):hits.append((round(float(x),2),o.name,reeds[i-1].name))
            checked+=1
        # Signed clearance of(actual curved) reed cross-sections from the inside/outside
        # guide walls; sample at both ends rather than rely on the design's centre points.
        for i,w in enumerate(points):
            local=w[(w[:,2]<.007)|(w[:,2]>.095)]
            for xx,yy in local[::max(1,len(local)//30),:2]*1000.:
                if xx<=C:off=abs(yy)-R
                else:off=np.hypot(xx-C,yy)-R
                gaps.append(min(2.81-off,off+2.53))
    print('TAMBOUR',mode,'hits',hits[:20],'gap',min(gaps),'capture',min(capture),flush=True)
    stats=dict(position_weld_objects_and_raw_seam_edges=seam,poses=len(poses),reed_and_pull_pose_tests=checked,solid_collisions=len(hits),first_collisions=hits[:32],
      sampled_end_wall_clearance_mm=round(float(min(gaps)),4),minimum_end_capture_mm=round(float(min(capture)),4))
    with (out/('track-fit-'+mode+'.json')).open('x') as f:json.dump(stats,f,indent=2)
    if hits or min(gaps)<.10 or min(capture)<2.:raise ValueError(stats)
def contact(out,sc,mode):
    obs=[sc.objects['Reed %02d'%i] for i in range(COUNT)]
    bs=[bv(o,coords(o)) for o in obs];fabric=sc.objects['Linen sail'];sail=bv(fabric,coords(fabric))
    handle=sc.objects['Turned brass finger pull'];bh=bv(handle,coords(handle));rec=[];buried=[]
    for i,br in enumerate(bs):
        p,t,n=track(START+HOME+(i+.5)*PITCH);axis=Vector((n[0],n[1],0.))
        for z in [16.,34.,51.,68.,85.]:
            # Look outwards from the inner compartment, encountering the two real rear faces.
            start=Vector(((p[0]-n[0]*12)*.001,(p[1]-n[1]*12)*.001,z*.001))
            back=br.ray_cast(start,axis,.022)[0];lining=sail.ray_cast(start,axis,.022)[0]
            end=Vector(((p[0]+n[0]*11)*.001,(p[1]+n[1]*11)*.001,z*.001))
            outer=sail.ray_cast(end,-axis,.024)[0]
            if back is None or lining is None or outer is None:raise ValueError((i,z,'missing backing or timber'))
            # quantify genuine overlap of the canvas pocket against the reed (not free-floating).
            rec.append(float((outer-back).dot(axis)*1000));buried.append(float((outer-lining).dot(axis)*1000))
    handle_contacts=[idx for idx,b in enumerate(bs) if bh.overlap(b)]
    outdata=dict(reeds=COUNT,tests=len(rec),sail_to_reed_embed_mm=[min(rec),max(rec)],
                 effective_linen_mm=[min(buried),max(buried)],handle_touches=handle_contacts)
    print('CONTACT',mode,outdata,flush=True)
    if min(rec)<-.03 or max(rec)>.69 or handle_contacts!=[0]:raise ValueError(outdata)
    with (out/('sail-fit-'+mode+'.json')).open('x') as f:json.dump(outdata,f,indent=2)
def joinery(out,sc,mode):
    parts={n:bv(sc.objects[n],coords(sc.objects[n])) for n in ('Lower slab','Crown slab','Left jamb')}
    outer=[]
    for y in np.linspace(-46.,46.,25):
        xy=((L-4.1)*.001,y*.001)
        def hit(n,start,direction):return parts[n].ray_cast(Vector((*xy,start)),Vector((0,0,direction)),.18)[0]
        lb=hit('Lower slab',.140,-1);jt=hit('Left jamb',.140,-1)
        jb=hit('Left jamb',-.020,1);ct=hit('Crown slab',-.020,1)
        if any(a is None for a in [lb,jt,jb,ct]):raise ValueError('absent side-panel support')
        outer.extend([float((lb.z-jb.z)*1000),float((jt.z-ct.z)*1000)])
    stat=dict(side_panel_contacts=len(outer),rebate_seat_overlap_mm=[min(outer),max(outer)])
    print('JOINERY',mode,stat,flush=True)
    if min(outer)<-.08 or max(outer)>.30:raise ValueError(stat)
    with (out/('fixed-joints-'+mode+'.json')).open('x') as f:json.dump(stat,f,indent=2)
def animation_owner(sc):
    return next((o for o in sc.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action),None)
def frame_number(sc,integer):
    ob=animation_owner(sc)
    if ob is None:raise ValueError('missing active portable action')
    start,end=ob.animation_data.action.frame_range
    return int(round(start+(integer-1)*(end-start)/95))
def shot(sc,f):
    sc.frame_set(frame_number(sc,f));bpy.context.view_layer.update()
def motion(out,sc,mode):
    from tambour_rig import travel
    arm=animation_owner(sc)
    if not arm or len(arm.data.bones)!=COUNT:raise ValueError(('expected single full carrier',arm))
    obs=[sc.objects['Reed %02d'%i] for i in range(COUNT)];cl=sc.objects['Linen sail']
    dep=bpy.context.evaluated_depsgraph_get()
    def evaluated(o):return o.evaluated_get(dep)
    shot(sc,1);base=[coords(evaluated(o)) for o in obs];maxerr=0.;gap=[];fclash=[];pairs=0;rail=[]
    modeframes=list(range(1,97))
    for f in modeframes:
        shot(sc,f);x=travel(f);cloth=evaluated(cl);vsail=coords(cloth);sail=bv(cloth,vsail)
        for i,o in enumerate(obs):
            oe=evaluated(o);v=coords(oe);m=np.asarray(delta(i,x));target=base[i]@m[:3,:3].T+m[:3,3]
            err=float(np.max(np.linalg.norm(v-target,axis=1))*1000);maxerr=max(maxerr,err)
            loc=v[(v[:,2]<.007)|(v[:,2]>.095)]
            for xx,yy in loc[::max(1,len(loc)//18),:2]*1000.:
                off=abs(yy)-R if xx<=C else np.hypot(xx-C,yy)-R
                rail.append(float(min(2.81-off,off+2.53)))
            vp,t,n=track(START+x+(i+.5)*PITCH);axis=Vector((n[0],n[1],0.))
            ob=bv(oe,v);s=Vector(((vp[0]-12*n[0])*.001,(vp[1]-12*n[1])*.001,.052));e=s+axis*.024
            wood=ob.ray_cast(s,axis,.024)[0];tx=sail.ray_cast(e,-axis,.024)[0]
            if tx is None or wood is None:raise ValueError(('lost upholstery',f,i))
            gap.append(float((tx-wood).dot(axis)*1000));pairs+=1
    shot(sc,1);stat=dict(frames=len(modeframes),bones=len(arm.data.bones),reed_poses=pairs,
      max_actual_vertex_error_mm=maxerr,minimum_guide_clearance_mm=min(rail),
      centre_canvas_embed_mm=[min(gap),max(gap)],action_range=list(arm.animation_data.action.frame_range))
    print('MOTION',mode,stat,flush=True)
    if maxerr>.11 or min(rail)<=.20 or min(gap)<-.20 or max(gap)>.48:raise ValueError(stat)
    with (out/('portable-motion-'+mode+'.json')).open('x') as f:json.dump(stat,f,indent=2)
def pose(sc,shift):
    reed=[o for o in sc.objects if o.name.startswith('Reed ')];kn=sc.objects['Turned brass finger pull']
    for o in reed+[kn]:
        idx=int(o.name.split()[-1]) if o!=kn else 0;o.matrix_world=delta(idx,shift)@o.matrix_world
    old=sc.objects['Linen sail'];material=old.data.materials[0];old.hide_render=True;backing(shift,material)
    bpy.context.view_layer.update()
def main(tag,mode,view,w='960',spp='44'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='motion':return motion(out,sc,mode)
    if view=='joint':return joinery(out,sc,mode)
    if view=='audit':return inspect(out,sc,mode)
    if view=='contact':return contact(out,sc,mode)
    viewkey=view
    if view.startswith('key-'):
        f=int(view.split('-')[1])
        if not(1<=f<=96) or not animation_owner(sc):raise ValueError('use delivered clip frames 1..96')
        shot(sc,f);viewkey='opened'
    elif animation_owner(sc):
        shot(sc,28 if view in ('opened','storage') else 75 if view in ('closed','rib','pull') else 1)
    else:
        if view in ('opened','storage'):pose(sc,MAX)
        if view in ('closed','rib','pull'):pose(sc,0.)
    if view=='track':
        sc.objects['Crown slab'].hide_render=True;sc.objects['Upper groove island'].hide_render=True
        sc.objects['Upper outer guide'].hide_render=True
    cam=studio(sc);back=seamless_backdrop()
    pos,aim,sz={'hero':((.205,-.428,.213),(.009,0,.048),.327),'opened':((-.158,-.416,.161),(.003,0,.045),.323),
        'closed':((.153,-.404,.144),(.005,0,.047),.32),'rib':((-.161,-.203,.124),(-.078,-.049,.052),.080),
        'pull':((-.151,-.226,.091),(-.106,-.054,.052),.035),'track':((.157,-.047,.310),(.079,.005,.059),.157),
        'storage':((-.148,-.225,.101),(-.061,.016,.038),.148),'wood':((.079,-.048,.25),(.053,.01,.100),.138)}[viewkey]
    cam.location=pos;orient(cam,aim);cam.data.type='ORTHO';cam.data.ortho_scale=sz;cam.data.clip_start=.001
    back.rotation_euler.z=atan2(aim[1]-pos[1],aim[0]-pos[0])
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dst=out/f'{mode}-{view}-{w}.png'
    if dst.exists():raise FileExistsError(dst)
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
