"""Measure real openings and stitch geometry on standalone Eira masters."""
from math import pi
from pathlib import Path
import sys,json,numpy as np,bmesh,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from eira import ASSET,ROOT
from eira_felt import geodesic
from lookdev import load,studio,orient
def shape(o,selftest=False):
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
    if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
    bm.faces.index_update();bm.faces.ensure_lookup_table();bb=BVHTree.FromBMesh(bm)
    h=sum(1 for a,b in bb.overlap(bb) if a<b and not set(bm.faces[a].verts).intersection(bm.faces[b].verts)) if selftest else 0
    d=dict(open_edges=sum(not e.is_manifold for e in bm.edges),volume_m3=bm.calc_volume(signed=True),
        euler=len(bm.verts)-len(bm.edges)+len(bm.faces),self_hits=h)
    bm.free();return bb,d
def napfit(o,shell):
    a=bmesh.new();a.from_mesh(o.data);a.transform(o.matrix_world)
    if any(not ed.is_manifold for ed in a.edges):bmesh.ops.remove_doubles(a,verts=list(a.verts),dist=1.e-9)
    a.faces.index_update()
    b=BVHTree.FromBMesh(a);hit={i for i,j in b.overlap(shell)}
    edges=sum(not ed.is_manifold for ed in a.edges)
    total=0;root=0
    for f in a.faces:f.tag=False
    for f in a.faces:
        if f.tag:continue
        total+=1;good=False;s=[f];f.tag=True
        while s:
            v=s.pop();good |= v.index in hit
            for ed in v.edges:
                for n in ed.link_faces:
                    if not n.tag:n.tag=True;s.append(n)
        root+=good
    a.free();return dict(total=total,rooted=root,open_edges=edges)
def audit(out,sc,mode):
    shell,geo=shape(sc.objects['Single turned felt wall and floor']);rope,d=shape(sc.objects['Original saddle blanket stitch around rim'],True)
    flags={};flo=[];seams=[]
    for sign in [-1,1]:
        free=[];backs=[]
        for y in np.linspace(-20.9,20.9,19):
            for z in np.linspace(107.6,117.4,7):
                o=Vector((sign*.174,y*.001,z*.001));v=Vector((-sign,0,0));free.append(shell.ray_cast(o,v,.090)[0] is None)
            for z in [102.75,122.5]:
                o=Vector((sign*.174,y*.001,z*.001));v=Vector((-sign,0,0));backs.append(shell.ray_cast(o,v,.090)[0] is not None)
        flags[str(sign)]=dict(slot_open=[sum(free),len(free)],surrounding_web=[sum(backs),len(backs)])
    for theta in np.arange(84)*2*pi/84:
        p=geodesic(theta,145.,0.0);v=Vector((*p[:2],0));v.normalize()
        o=Vector(p*.001)+v*.009;first=shell.ray_cast(o,-v,.020)[0]
        if first:
            q=shell.ray_cast(first-v*.000007,-v,.025)[0]
            if q:flo.append((first-q).length*1000)
    for ob in sc.objects:
        if ob.name.startswith('Wrapped rim'):
            b,s=shape(ob);seams.append((ob.name,len(b.overlap(shell)),s['open_edges']))
    mat=sc.objects.get('Rooted nonwoven felt nap');fibres=napfit(mat,shell) if mat is not None else None
    vals=dict(nap=fibres,basket=geo,rope=d,slot=flags,wall_mm=np.percentile(flo,[0,50,100]).tolist(),measured_rim_thickness=len(flo),
              collar_passes=seams,stitch_roots=len(rope.overlap(shell)))
    print('EIRA FIT',mode,vals,flush=True);(out/('felt-fit-'+mode+'.json')).write_text(json.dumps(vals,indent=2))
    if geo['open_edges'] or geo['euler']!=-2 or d['open_edges'] or d['self_hits'] or len(flo)!=84 or any(a!=b for v in flags.values() for a,b in v.values()) or any(not a or b for _,a,b in seams):raise ValueError('Inspect physical felt shell or binding')
    if fibres and (fibres['open_edges'] or fibres['total']!=fibres['rooted']):raise ValueError('Some loose nap components')
def main(tag,mode,view='audit',w='960',spp='50'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    c=studio(sc);C,A,S={'basket':((.30,-.34,.32),(0,0,.069),.327),'grip':((.31,.097,.180),(.101,.002,.108),.101),
      'binding':((.074,-.229,.215),(.027,-.086,.140),.069),'inside':((.094,-.124,.370),(0,0,.070),.306)}[view]
    c.location=C;orient(c,A);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp);p=out/f'{mode}-{view}-{w}.png'
    if p.exists():raise FileExistsError(p)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
