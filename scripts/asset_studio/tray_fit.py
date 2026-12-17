"""Validate an actual maple tray on reopening, including seam and fit."""
from pathlib import Path
from math import pi,cos,sin
import sys,json,numpy as np,bmesh,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from hale import ASSET,ROOT
from hale_bent import frame,L,A,B
from lookdev import load,studio,orient
def geom(ob,check=False):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world);bm.faces.index_update();bm.faces.ensure_lookup_table()
    if any(not e.is_manifold for e in bm.edges):
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9);bm.faces.index_update();bm.faces.ensure_lookup_table()
    b=BVHTree.FromBMesh(bm);n=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
    self_hits=0
    if check:self_hits=sum(a<k and not set(bm.faces[a].verts).intersection(bm.faces[k].verts) for a,k in b.overlap(b))
    bm.free();return b,n,v,self_hits
def audit(out,sc,mode):
    shell=sc.objects['Continuous bent maple strip with two swallowtabs'];a,w,v,h=geom(shell,True)
    floor=sc.objects['Fitted maple bottom'];b,n,o,_=geom(floor)
    supports=[geom(ob)[0] for ob in sc.objects if ob.name.startswith('Thin cork foot')]
    tacks=[geom(ob)[0] for ob in sc.objects if ob.name.startswith('Hammered copper tack')]
    f=[len(b.overlap(cork)) for cork in supports];t=[len(a.overlap(copper)) for copper in tacks];gaps=[]
    for z in [7.8,14.4,22.,31.3,36.8]:
        for s in [9.,15.,23.,29.,34.]:
            p,axis=frame(s);d=Vector((*axis,0.));s0=Vector((*((p+axis*4.5)*.001),z*.001));vals=[]
            for j in range(6):
                h0=a.ray_cast(s0,-d,.010)[0]
                if h0 is None:break
                vals.append((h0-Vector((*tuple(p*.001),z*.001))).dot(d)*1000.);s0=h0-d*.000007
            gaps.append(vals)
    vals=dict(shell_open_edges=w,floor_open_edges=n,rail_solid_m3=v,floor_solid_m3=o,rail_self_intersections=h,
        floor_and_rail_contacts=len(a.overlap(b)),observed_floor_feet_contacts=f,tacks_visible_in_rail=t,
        lap_gaps_samples=gaps)
    print('HALE FIT',mode,vals,flush=True);(out/('lap-fit-'+mode+'.json')).write_text(json.dumps(vals,indent=2))
    mis=[z for z in gaps if len(z)!=4 or not .15<z[1]-z[2]<.4]
    if w or n or h or min(v,o)<=0 or not all(f+t) or not vals['floor_and_rail_contacts'] or mis:raise ValueError('Actual lap or floor fit needs attention')
def main(tag,mode,view='audit',w='960',spp='52'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view=='bottom':
        from mathutils import Matrix
        mat=Matrix.Translation((0,0,.04370))@Matrix.Rotation(pi,4,'X')
        for ob in sc.objects:
            if ob.type=='MESH':ob.matrix_world=mat@ob.matrix_world
    cam=studio(sc);P,A,S={'tray':((-.293,-.435,.376),(.004,-.006,.017),.431),
      'lap':((.132,-.244,.077),(.026,-.108,.027),.093),'edge':((-.279,-.166,.119),(-.148,-.045,.026),.119),
      'maple':((.043,-.127,.209),(.025,-.067,.017),.081),'bottom':((.245,-.311,.254),(.001,0,.028),.424)}[view]
    cam.location=P;orient(cam,A);cam.data.type='ORTHO';cam.data.ortho_scale=S;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
