"""Trace fitting probes from the open wrist through the real, reloaded glove shell."""
from math import pi
from pathlib import Path
import json,sys,numpy as np,bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from lucca import ASSET,ROOT
from fielder_field import guide,mid,cuff_open
from lookdev import load,studio,orient
def audit(out,sc,mode):
    ob=sc.objects['Cupped hide shell and hand cavity'];bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
    raw=sum(not e.is_manifold for e in bm.edges)
    if raw:bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
    op=sum(not e.is_manifold for e in bm.edges);bm.faces.index_update();bm.faces.ensure_lookup_table()
    bb=BVHTree.FromBMesh(bm);under=sum(f.calc_area()<1e-16 for f in bm.faces);volume=bm.calc_volume(signed=True);chi=len(bm.verts)-len(bm.edges)+len(bm.faces)
    openback=0;unexpected=0;paths=[];names=['thumb','index','long','ring','little'];hits=0;enclosed=0
    for i in range(5):
        t=np.linspace(0,.88,50);xy=guide(i,t);x0=np.array([0.,3.]);lead=x0+(xy[0]-x0)*np.linspace(0,1,29)[:-1,None];p=np.vstack([lead,xy]);x,y=p.T
        z=mid(x,y)+.87+(i==0)*np.r_[np.linspace(0,3.2,len(lead)),np.full(len(xy),3.2)]
        pts=np.c_[p,z];r=[]
        for j,(x,y,z) in enumerate(pts):
            c=Vector((x*.001,y*.001,z*.001));loc,no,face,dd=bb.find_nearest(c);r.append(dd*1000.)
            if j:
                prev=Vector(pts[j-1]*.001);dv=c-prev
                if bb.ray_cast(prev,dv.normalized(),dv.length)[0] is not None:hits+=1
            conf=[]
            for v in [(0,0,1),(0,0,-1)]:
                loc,n,k,ds=bb.ray_cast(c,Vector(v),.15)
                conf.append(loc is not None and ob.data.materials[bm.faces[k].material_index].name.startswith('Sanded inner lining'))
            enclosed+=int(all(conf))
            if not all(conf):
                inwindow=cuff_open(x,y)<.18
                if inwindow and conf[0] and not conf[1]:openback+=1
                else:unexpected+=1
        paths.append(dict(stall=names[i],samples=len(r),swept_min_mm=float(np.min(r)),tip_clearance_mm=r[-1]))
    sep=[]
    for i in range(4):
        for t in np.linspace(.54,.84,6):
            ends=[]
            for j in [i,i+1]:
                x,y=guide(j,t);ends.append(Vector((x*.001,y*.001,(mid(x,y)+.87+(j==0)*3.2)*.001)))
            a,b=ends;d=(b-a).normalized();seq=[];rest=(b-a).length;pos=a.copy()
            for n in range(10):
                co,norm,k,ds=bb.ray_cast(pos,d,rest)
                if co is None:break
                seq.append(ob.data.materials[bm.faces[k].material_index].name);pos=co+d*.000008;rest=(b-pos).dot(d)
                if rest<=0:break
            sep.append(dict(pair=names[i]+'/'+names[i+1],t=round(float(t),3),wall_crossings=len(seq)))
    results=dict(topology_open_edges=op,raw_seam_edges=raw,boundary_euler=chi,signed_volume_m3=volume,tiny_triangles=under,
        wrist_to_stall_crossings=hits,section_points_enclosed_by_lining=enclosed,deliberately_open_at_back=openback,unexpected_unenclosed=unexpected,paths=paths,transverse_separation=sep)
    print('LUCCA FIT',mode,results,flush=True);(out/('cavity-'+mode+'.json')).write_text(json.dumps(results,indent=2));bm.free()
    if op or volume<=0 or hits or unexpected>0 or min(v['swept_min_mm'] for v in paths)<3.7:raise ValueError('Invalid continuous stall; inspect local evidence')
def webfit(out,sc,mode):
    from glove_web import xy,PORTV
    def bvh(o):
        bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
        if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
        tree=BVHTree.FromBMesh(bm);chi=len(bm.verts)-len(bm.edges)+len(bm.faces);op=sum(not e.is_manifold for e in bm.edges);bm.free();return tree,chi,op
    shell,ss,so=bvh(sc.objects['Cupped hide shell and hand cavity']);panel,cc,co=bvh(sc.objects['Two open windows in single web panel'])
    lbs=[bvh(sc.objects['Continuous rawhide web lace '+x])[0] for x in ('thumb','index')]
    def down(tree,x,y):return tree.ray_cast(Vector((x*.001,y*.001,.160)),Vector((0,0,-1)),.195)[0]
    def up(tree,x,y):return tree.ray_cast(Vector((x*.001,y*.001,-.010)),Vector((0,0,1)),.192)[0]
    punches=[];laces=[];wnd=[];openair=[];frame=[];touch=[]
    for k,u in enumerate([.068,.932]):
        for v in PORTV:
            x,y=xy(u,v);flank=down(shell,x+2.55,y);below=up(shell,x+2.55,y)
            if flank is None or below is None:raise ValueError(('blind side',u,v))
            for a,b in [(0,0),(.62,0),(-.62,0),(0,.62),(0,-.62)]:
                punches.append(down(shell,x+a,y+b) is None and down(panel,x+a,y+b) is None)
            for h in [.18,.51,.83]:
                z=(below.z*(1-h)+flank.z*h)*1000.
                r=lbs[k].ray_cast(Vector(((x-1.9)*.001,y*.001,z*.001)),Vector((1,0,0)),.0038)[0]
                laces.append(r is not None)
    for u in [.26,.31,.37,.63,.68,.74]:
        for v in np.linspace(.28,.73,8):
            x,y=xy(u,v);wnd.append(down(panel,x,y) is None);openair.append(down(shell,x,y) is None)
    for u,v in [(.5,k) for k in np.linspace(.08,.92,10)]+[(u,v) for u in np.linspace(.13,.86,12) for v in [.093,.911]]:
        x,y=xy(u,v);frame.append(down(panel,x,y) is not None)
    for u in [.017,.12,.88,.983]:
        for v in np.linspace(.05,.96,20):
            x,y=xy(u,v);f=down(shell,x,y);w=up(panel,x,y)
            if f and w:touch.append(float((w.z-f.z)*1000.))
    vals=dict(shell_euler=ss,web_euler=cc,web_open_edges=co,punched=[sum(punches),len(punches)],
        lace_through=[sum(laces),len(laces)],window_panel=[sum(wnd),len(wnd)],window_to_air=[sum(openair),len(openair)],
        frame_hits=[sum(frame),len(frame)],web_support_gap_mm=np.percentile(touch,[0,50,100]).tolist() if touch else [],
        rawhide_shell_overlaps=[len(b.overlap(shell)) for b in lbs],rawhide_web_overlaps=[len(b.overlap(panel)) for b in lbs])
    print('WEB FIT',mode,vals,flush=True);(out/('web-fit-'+mode+'.json')).write_text(json.dumps(vals,indent=2))
    if cc!=-26 or co or so or not all(punches+laces+wnd+openair+frame) or any(vals['rawhide_shell_overlaps']+vals['rawhide_web_overlaps']):raise ValueError('Inspect web geometry')
def trimfit(out,sc,mode):
    skin=sc.objects['Cupped hide shell and hand cavity'];bm=bmesh.new();bm.from_mesh(skin.data);bm.transform(skin.matrix_world)
    b=bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9);ref=BVHTree.FromBMesh(bm);bm.free()
    outdata={}
    for ob in [o for o in sc.objects if o.type=='MESH' and o.name.startswith(('Rolled pad welt','Saddle stitches','Hand-back rolled binding','Bound wrist lip','Continuous rawhide web'))]:
        bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
        if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
        bm.verts.index_update();bm.faces.index_update();bm.faces.ensure_lookup_table()
        closed=not any(not e.is_manifold for e in bm.edges);bb=BVHTree.FromBMesh(bm);pairs=bb.overlap(ref)
        shared={a for a,b in pairs}
        self_hits=sum(1 for a,b in bb.overlap(bb) if a<b and not set(bm.faces[a].verts).intersection(bm.faces[b].verts))
        for f in bm.faces:f.tag=False
        count=0;touch=0
        for f in bm.faces:
            if f.tag:continue
            f.tag=True;todo=[f];count+=1;touches=False
            while todo:
                z=todo.pop();touches |= z.index in shared
                for e in z.edges:
                    for other in e.link_faces:
                        if not other.tag:other.tag=True;todo.append(other)
            touch+=touches
        outdata[ob.name]=dict(parts=count,roots_at_skin=touch,closed=closed,self_hits=self_hits)
        bm.free()
    print('TRIM FIT',mode,outdata,flush=True);(out/('trim-fit-'+mode+'.json')).write_text(json.dumps(outdata,indent=2))
def opening_edge(out,sc,mode):
    from glove_web import source_bvh
    tree=source_bvh(sc.objects['Cupped hide shell and hand cavity']);profile=[]
    for a in np.arange(720)*2*np.pi/720.:
        def hit(t):
            y=40.+24.5*t*np.sin(a);x=3.8-.12*(y-41)+33.5*t*np.cos(a)
            return tree.ray_cast(Vector((x*.001,y*.001,-.025)),Vector((0,0,1)),.140)[0]
        edge1=hit(.70);edge2=hit(1.2)
        if edge1 is None or edge2 is None:raise ValueError('hole falls beyond glove')
        zmin=(edge1.z+edge2.z)*.50;lo,hi=.88,1.15
        for _ in range(18):
            t=(lo+hi)*.5;h=hit(t)
            if h is not None and h.z<zmin:hi=t
            else:lo=t
        profile.append(np.array(hit(hi+.0019)[:])*1000.)
    p=np.array(profile);second=np.roll(p,-1,axis=0)+np.roll(p,1,axis=0)-2*p
    dl=np.linalg.norm(second,axis=1);data=dict(actual_rays=len(dl),jump_mm_p50_p90_p95_p99=np.percentile(dl,[50,90,95,99]).tolist())
    print('CUFF PROFILE',mode,data,flush=True);(out/('edge-fit-'+mode+'.json')).write_text(json.dumps(data,indent=2))
def main(tag,mode,view,w='960',spp='48'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view=='webfit':return webfit(out,sc,mode)
    if view=='trimfit':return trimfit(out,sc,mode)
    if view=='edgefit':return opening_edge(out,sc,mode)
    if view in ('back','handback','stitches'):
        from mathutils import Matrix
        assets=[o for o in sc.objects if o.type=='MESH'];high=max((o.matrix_world@Vector(c)).z for o in assets for c in o.bound_box)
        change=Matrix.Translation((0,0,high+.001))@Matrix.Rotation(pi,4,'Y')
        for ob in assets:ob.matrix_world=change@ob.matrix_world
    cam=studio(sc)
    pos,at,sz={'back':((.13,-.174,.345),(.019,.123,.068),.376),'handback':((.117,-.072,.212),(.0,.043,.090),.157),'stitches':((-.094,.245,.234),(-.018,.191,.063),.085),'palm':((-.14,-.19,.334),(-.026,.122,.031),.365),'wrist':((.073,-.200,.077),(-.010,.030,.032),.174),
      'web':((-.182,.088,.234),(-.076,.166,.055),.143),'tip':((.036,.350,.197),(-.019,.200,.056),.168),'grain':((.085,.010,.166),(.008,.083,.032),.064)}[view]
    cam.location=pos;orient(cam,at);cam.data.type='ORTHO';cam.data.ortho_scale=sz;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp);dst=out/f'{mode}-{view}-{w}.png'
    if dst.exists():raise FileExistsError(dst)
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
