"""Reload a real Morrow lamp. Trace independent weave, support and liner; run matched light states."""
from pathlib import Path
from math import pi,sin,cos
import sys,json,numpy as np,bmesh,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from morrow import ASSET,ROOT
from oat_flax import N_WARP,N_WEFT,TOP,BOTTOM,canvas
from lookdev import load,studio,orient
def audit_one(ob,walk=False):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
    raw=sum(not e.is_manifold for e in bm.edges)
    if raw:bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
    closed=not any(not e.is_manifold for e in bm.edges);n=0
    if walk:
        for v in bm.verts:v.tag=False
        for v in bm.verts:
            if v.tag:continue
            v.tag=True;n+=1;todo=[v]
            while todo:
                u=todo.pop()
                for ed in u.link_edges:
                    w=ed.other_vert(u)
                    if not w.tag:w.tag=True;todo.append(w)
    tree=BVHTree.FromBMesh(bm);b=bm.calc_volume(signed=True);a,b2=np.min(np.array([v.co[:] for v in bm.verts]),axis=0)*1000.,np.max(np.array([v.co[:] for v in bm.verts]),axis=0)*1000.
    bm.free();return closed,tree,n,b,a,b2
def audit(out,sc,mode):
    canvas_objects={};support={};other={}
    for ob in sc.objects:
        if ob.type!='MESH':continue
        if ob.name.startswith('Linen '):canvas_objects[ob.name]=audit_one(ob,True)
        elif ob.name.startswith('Independent copper'):support[ob.name]=audit_one(ob)
        else:other[ob.name]=audit_one(ob)
    sockets=other['Satin copper socket shell'][1];rim=other['Bound lower rim'][1];top=other['Bound upper rim'][1]
    liner=other['Continuous opal liner inside weave'][1];emitter=other['Portable warm luminous bulb'][1]
    sut=[];fit=[]
    for n,(cl,tree,*_) in support.items():
        fit.append([len(tree.overlap(sockets)),len(tree.overlap(rim))])
    nwarp=sum(r[2] for n,r in canvas_objects.items() if n.startswith('Linen warp'));nweft=sum(r[2] for n,r in canvas_objects.items() if n.startswith('Linen weft'))
    near=0;hull=0;seated=0;incoming=0;alternate=[];total=0
    for j in range(384):
        theta=2*pi*(j*.62183985135%1.)
        z=190.+125.*(j*.22762227052%1.);x=cos(theta);y=sin(theta);v=(z-BOTTOM)/(TOP-BOTTOM)
        origin=Vector((.115*x,.115*y,z*.001));d=Vector((-x,-y,0));q=liner.ray_cast(origin,d,.09)[0]
        hull+=q is not None
        for kk in [0,.39,.65]:
            ang=theta+kk*.006
            o=Vector((.115*cos(ang),.115*sin(ang),z*.001));dr=Vector((-cos(ang),-sin(ang),0))
            found=False
            for key,(_,bb,n,_,a,b2) in canvas_objects.items():
                if not(a[2]<=z<=b2[2]):continue
                if key.startswith('Linen warp'):
                    pos=o+dr*.019
                    if not (a[0]-18<=pos.x*1000.<=b2[0]+18 and a[1]-18<=pos.y*1000.<=b2[1]+18):continue
                if bb.ray_cast(o,dr,.035)[0]:found=True;break
            near+=found;total+=1
    for j in range(110):
        y=2*pi*j/110.;rr=cos(y);ss=sin(y);z=234.+22.*sin(y)
        pr=liner.ray_cast(Vector((rr*.035,ss*.035,z*.001)),Vector((rr,ss,0)),.1)[0]
        if pr:incoming+=1
    data=dict(independent_warp=nwarp,independent_weft=nweft,light_window_samples=[total-near,total],liner_front_paths=[hull,384],
        liner_inside_paths=[incoming,110],support_passes=fit,closed={key:r[0] for key,r in {**canvas_objects,**support,**other}.items()},
        air_gap_at_bulb_liner=not bool(liner.overlap(emitter)))
    print('MORROW FIT',mode,data,flush=True);(out/('shade-fit-'+mode+'.json')).write_text(json.dumps(data,indent=2))
    if nwarp!=N_WARP or nweft!=N_WEFT or not all(data['closed'].values()) or hull!=384 or not 0<total-near<total or any(not a or not b for a,b in fit):raise ValueError('Inspect real weave and frame')
def stitches(out,sc,mode):
    _,lo,*_=audit_one(sc.objects['Bound lower rim']);_,hi,*_=audit_one(sc.objects['Bound upper rim'])
    cover={};warps={};wefts={}
    for ob in sc.objects:
        if ob.name.startswith('Linen warp'):warps[int(ob.name.split()[-1])]=audit_one(ob)[1]
        if ob.name.startswith('Linen weft'):wefts[int(ob.name.split()[-1])]=audit_one(ob)[1]
    rng=np.random.default_rng(174);pair=[];wrong=[];end=[]
    for i in sorted(warps):
        b=warps[i];end.append([i,len(b.overlap(lo)),len(b.overlap(hi))])
    for _ in range(864):
        j=int(rng.integers(N_WARP));i=int(rng.integers(1,N_WEFT-1));th=2*pi*j/N_WARP;v=(i-.15)/(N_WEFT-.30);flo=canvas(np.array(th),np.array(v))
        n=Vector((cos(th),sin(th),0));s=Vector(flo*.001)+n*.0015
        wb=warps[(j//24)*24].ray_cast(s,-n,.004)[0];fb=wefts[(i//10)*10].ray_cast(s,-n,.004)[0]
        if wb and fb:
            d=(wb-fb).dot(n)*1000.;pair.append(d if (i+j)%2==0 else -d)
            if pair[-1]<.06:wrong.append((i,j,pair[-1]))
        else:wrong.append((i,j,None))
    stat=dict(ray_checks=864,measured_over_under=len(pair),errors=wrong,warp_weft_outer_gap_mm=np.percentile(pair,[0,50,100]).tolist() if pair else [],
        both_trim_contacts=[sum(bool(a and b) for _,a,b in end),len(end)])
    print('LOOM AUDIT',mode,stat,flush=True);(out/('woven-order-'+mode+'.json')).write_text(json.dumps(stat,indent=2))
    if wrong or any(not a or not b for _,a,b in end):raise ValueError('Inspect actual loom geometry')
def main(tag,mode,view,w='960',spp='54'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view=='loom':return stitches(out,sc,mode)
    if view.endswith('off'):
        m=next(m for m in bpy.data.materials if m.name.startswith('Warm opal emitter'));m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0.
    if view.endswith('bare'):sc.objects['Continuous opal liner inside weave'].hide_render=True
    viewkey=view.split('-')[0];dim=viewkey=='evening'
    if dim:viewkey='glow'
    c=studio(sc)
    # Keep calibrated white light, exposure and camera identical across switches.
    # Hero is a commercial unlit-room product plate; glow plates use reduced neutral illumination.
    if viewkey in ('glow','macro','underside'):
        for o in sc.objects:
            if o.type=='LIGHT':o.data.energy*=.17 if dim else .39
        sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.032,.035,.039,1.) if dim else (.064,.068,.072,1.)
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=6;sc.cycles.diffuse_bounces=5
    pos,aim,size={'hero':((.377,-.499,.351),(0,0,.163),.385),'glow':((.309,-.433,.354),(0,0,.169),.385),
        'macro':((.174,-.244,.241),(.061,-.063,.243),.062),'underside':((.292,-.335,.125),(0,0,.196),.225),
        'rim':((-.226,-.309,.449),(-.046,-.045,.319),.111),'wood':((.154,-.225,.098),(0,-.033,.046),.117)}[viewkey]
    c.location=pos;orient(c,aim);c.data.type='ORTHO';c.data.ortho_scale=size;c.data.clip_start=.001
    sc.render.resolution_x=int(w)*3//4 if viewkey in ('hero','glow') else int(w)
    sc.render.resolution_y=int(w) if viewkey in ('hero','glow') else int(w)*3//4;sc.cycles.samples=int(spp)
    f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
