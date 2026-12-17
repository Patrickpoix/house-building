"""Reopen a cut fruit and verify visible sac sections, rind and membranous gaps using actual rays."""
from pathlib import Path
from math import atan2,pi,sin,cos
import sys,json,bpy,numpy as np,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from citra import ASSET,ROOT,G,axes,loc,R,rindw,cut,inner
from lookdev import load,studio,orient,seamless_backdrop
def mesh(o):
    v=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',v.ravel())
    m=np.asarray(o.matrix_world);v=v@m[:3,:3].T+m[:3,3]
    return v,BVHTree.FromPolygons(v.tolist(),[tuple(f.vertices) for f in o.data.polygons])
def topology(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
    if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
    bad=sum(not e.is_manifold for e in bm.edges);zero=sum(f.calc_area()<1e-14 for f in bm.faces)
    unseen=set(bm.verts);parts=0
    while unseen:
        todo=[unseen.pop()];parts+=1
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in unseen:unseen.remove(v);todo.append(v)
    vol=bm.calc_volume(signed=True);bm.free();return bad,zero,parts,vol
def audit(out,sc,mode):
    aa=axes();cells=[];beds=[];sacs=[];bad=[];zeros=[];vs=[]
    for o in sc.objects:
        if o.type!='MESH':continue
        b,z,n,vol=topology(o)
        if b or vol<=0.:bad.append((o.name,b,round(vol,10)))
        if z:zeros.append((o.name,z))
        if o.name.startswith('Cut juice'):sacs.append(n)
    skin=mesh(sc.objects['Flavedo and cut albedo'])[1]
    def ray(b,x,y):return b.ray_cast(Vector((x*.001,y*.001,.101)),Vector((0,0,-1)),.12)[0]
    for i in range(G):vs0,bb=mesh(sc.objects['Cut juice mosaic %02d'%i]);cells.append(bb);vs.append(vs0);beds.append(mesh(sc.objects['Segment bed %02d'%i])[1])
    membrane=[];widths=[];coverage=0;total=0;intersect=[]
    for i in range(G):
        a,b=aa[i:i+2]
        for t in np.linspace(.13,.93,17):
            xx,yy=loc(a,t);p=ray(skin,xx,yy)
            if p is None:raise ValueError('missing pith base')
            exposed=not any(ray(bb,xx,yy) is not None for bb in (cells[i],cells[(i-1)%G],beds[i],beds[(i-1)%G]))
            membrane.append(exposed)
        ang=(a+b)*.5
        for t in np.linspace(.13,.94,16):
            for f in np.linspace(.06,.94,12):
                x,y=loc(a+f*(b-a),t);coverage+=int(ray(cells[i],x,y) is not None);total+=1
        # Trace the rind width from real segment-body and real exterior cut silhouettes
        r=np.arange(45.,84.01,.12);rows=[ray(beds[i],q*cos(ang),q*sin(ang)) is not None for q in r]
        sk=[ray(skin,q*cos(ang),q*sin(ang)) is not None for q in r]
        if not any(rows) or not any(sk):raise ValueError('citrus silhouette')
        widths.append(float(r[sk].max()-r[rows].max()))
        for j in range(i):
            if cells[i].overlap(cells[j]):intersect.append((i,j))
    stats=dict(visible_components=sum(sacs),per_segment=sacs,membrane_visible=[sum(membrane),len(membrane)],juice_coverage=[coverage,total],
        rind_mm=[min(widths),max(widths)],inter_segment_overlaps=intersect,topology_errors=bad,small_faces=zeros)
    print('CITRUS CHECK',mode,stats,flush=True)
    if bad or zeros or intersect or sum(membrane)<.96*len(membrane) or not .61<coverage/total<.997:raise ValueError(stats)
    with (out/('cut-fit-'+mode+'.json')).open('x') as f:json.dump(stats,f,indent=2)
def axial(out,sc,mode):
    sh=mesh(sc.objects['Flavedo and cut albedo'])[1]
    beds=[mesh(sc.objects['Segment bed %02d'%i])[1] for i in range(G)]
    def top(b,x,y):return b.ray_cast(Vector((x*.001,y*.001,.110)),Vector((0,0,-1)),.14)[0]
    wrong=[];attached=0
    for i in range(8):
        ob=sc.objects['Axis pith strand %02d'%i];v,f=mesh(ob)
        if f.overlap(sh):attached+=1
        bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
        if any(not ed.is_manifold for ed in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
        ends=[v for v in bm.verts if len(v.link_edges)==8]
        if len(ends)!=2:raise ValueError((i,'end cap count',len(ends)))
        for cent in ends:
            vv=[cent]+[ed.other_vert(cent) for ed in cent.link_edges]
            wrong.append(any(top(bb,point.co.x*1000.,point.co.y*1000.) is not None for bb in beds for point in vv))
        bm.free()
    cp=top(sh,0,0);depth=float(cut(0,0)-cp.z*1000.)
    stat=dict(attached_strands=attached,end_caps_with_any_pulp_underneath=sum(wrong),centre_relief_mm=depth)
    print('AXIAL',mode,stat,flush=True)
    if attached!=8 or sum(wrong) or depth<3:raise ValueError(stat)
    with (out/('axial-'+mode+'.json')).open('x') as f:json.dump(stat,f,indent=2)
def menisci(out,sc,mode):
    pops={False:[],True:[]}
    for i in range(G):
        o=sc.objects['Cut juice mosaic %02d'%i];bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
        if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
        bb=BVHTree.FromBMesh(bm);unseen=set(bm.verts)
        while unseen:
            seed=unseen.pop();todo=[seed];members=[]
            while todo:
                u=todo.pop();members.append(u)
                for ed in u.link_edges:
                    t=ed.other_vert(u)
                    if t in unseen:unseen.remove(t);todo.append(t)
            opened=any(o.data.materials[face.material_index].name.startswith('Exposed juice') for v in members for face in v.link_faces)
            vs=np.array([v.co[:] for v in members])*1000.;x,y=vs[:,:2].mean(axis=0)
            h=bb.ray_cast(Vector((float(x*.001),float(y*.001),.12)),Vector((0,0,-1)),.15)[0]
            if h is None:raise ValueError(('empty flesh cut',i))
            rim=float(np.max(vs[:,2]-cut(vs[:,0],vs[:,1])));centre=float(h.z*1000.-cut(x,y))
            pops[opened].append(rim-centre)
        bm.free()
    stat={('open_cut' if k else 'intact_tip'):{'count':len(v),'ridge_minus_centre_mm_p10_p50_p90':np.percentile(v,[10,50,90]).tolist()} for k,v in pops.items()}
    print('MENISCUS',mode,stat,flush=True)
    if min(len(v) for v in pops.values())<400 or np.median(pops[True])<.050 or np.median(pops[False])>.070:raise ValueError(stat)
    with (out/('surface-finish-'+mode+'.json')).open('x') as f:json.dump(stat,f,indent=2)
def pocket(out,sc,mode):
    aa=axes();sac=[mesh(sc.objects['Cut juice mosaic %02d'%i])[1] for i in range(G)]
    bed=[mesh(sc.objects['Segment bed %02d'%i])[1] for i in range(G)];crest=[mesh(sc.objects['White septum %02d'%i])[1] for i in range(G)]
    skin=mesh(sc.objects['Flavedo and cut albedo'])[1]
    def top(bb,xy):return bb.ray_cast(Vector((float(xy[0]*.001),float(xy[1]*.001),.115)),Vector((0,0,-1)),.14)[0]
    depth=[];floor=[];walls=[]
    for j in range(G):
        for t in np.linspace(.14,.92,13):
            xy=loc(aa[j],t);w=top(crest[j],xy)
            if w is None:raise ValueError(('broken septum',j,t))
            walls.append(float(w.z*1000.-cut(*xy)))
            for k in [.14,.34,.59,.83]:
                xy=loc(aa[j]+k*(aa[j+1]-aa[j]),t);p=top(sac[j],xy);b=top(bed[j],xy);s=top(skin,xy)
                if b is None or s is None:raise ValueError('missing bed')
                floor.append(float((b.z-s.z)*1000.))
                if p:depth.append(float((p.z-b.z)*1000.))
    stat=dict(checked_flesh=len(depth),flesh_to_ground_mm=np.percentile(depth,[0,50,100]).tolist(),
        verified_septa=len(walls),membrane_relief_mm=[min(walls),max(walls)],ground_above_pith_floor_mm=[min(floor),max(floor)])
    print('LOCULE',mode,stat,flush=True)
    if min(depth)<2.25 or min(floor)<.06 or len(walls)!=169:raise ValueError(stat)
    with (out/('locule-depth-'+mode+'.json')).open('x') as f:json.dump(stat,f,indent=2)
def main(tag,mode,view,w='960',spp='56'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view=='tissue':return axial(out,sc,mode)
    if view=='fluid':return menisci(out,sc,mode)
    if view=='pockets':return pocket(out,sc,mode)
    cam=studio(sc);back=seamless_backdrop()
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=7
    viewkey=view
    if view=='opaque-juice':
        for mat in bpy.data.materials:
            if mat.name.startswith(('Blush vesicle','Exposed juice')):mat.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=0.
        viewkey='juice'
    pos,aim,size={'half':((.099,-.204,.234),(0,0,.045),.198),'cut':((.004,-.013,.275),(0,0,.065),.181),
       'juice':((.036,-.042,.219),(.014,-.020,.067),.036),'pith':((-.110,-.082,.183),(-.044,-.044,.063),.047),
       'skin':((.162,.112,.080),(.056,.04,.034),.044),'wall':((.092,-.164,.126),(.04,-.049,.057),.058),
       'axis':((.037,.013,.193),(0.,0.,.066),.041),'low':((.031,-.230,.106),(0.,0.,.037),.198)}[viewkey]
    cam.location=pos;orient(cam,aim);cam.data.type='ORTHO';cam.data.ortho_scale=size;cam.data.clip_start=.001
    back.rotation_euler.z=atan2(aim[1]-pos[1],aim[0]-pos[0]);sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);dst=out/f'{mode}-{view}-{w}.png'
    if dst.exists():raise FileExistsError(dst)
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
