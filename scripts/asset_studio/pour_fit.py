"""Check portable pot topology, real bore paths and finite seating clearance."""
from pathlib import Path
from math import pi,cos,sin
import sys,json,bmesh,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from kestrel import ASSET,ROOT,spout,coordinates,VENT
from lookdev import load,studio,orient
def body(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
    if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
    seen=set(bm.verts);parts=0
    while seen:
        stack=[seen.pop()];parts+=1
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                h=e.other_vert(v)
                if h in seen:seen.remove(h);stack.append(h)
    vals=dict(parts=parts,signed_volume=bm.calc_volume(signed=True),euler=len(bm.verts)-len(bm.edges)+len(bm.faces),nonmanifold=sum(not e.is_manifold for e in bm.edges))
    bb=BVHTree.FromBMesh(bm);bm.free();return bb,vals
def audit(out,sc,mode):
    po=sc.objects['Thrown body and continuous spout'];lo=sc.objects['Turned lid with seating lip'];pot,p=body(po);lid,l=body(lo)
    params=[]
    def ray(bb,p,d,ds):return bb.ray_cast(Vector(np.array(p)*.001),Vector(d),ds*.001)[0]
    for y,z in coordinates():
        a=all(ray(pot,(42.6,y+j,z+k),(1,0,0),10.1) is None for j,k in [(0.,0.),(.44,0.),(-.44,0.),(0.,.44),(0.,-.44)])
        params.append(a)
    solid=[]
    for r in [2.0,5.30,8.72]:
        solid.extend(ray(pot,(43.,r*cos(th),24.7+r*sin(th)),(1,0,0),8.9) is not None for th in np.arange(32)*2*pi/32)
    _,_,centers,rs=spout();ax=[];wall=[]
    for j in range(28,len(centers)-4,3):
        q,q0=centers[j:j+2];delta=q0-q;d=np.linalg.norm(delta);ax.append(ray(pot,q,delta/d,d+.002) is None)
        for s in [-1,1]:
            hit=ray(pot,q,(0,s,0),rs[j]+4.)
            wall.append((hit-Vector(q*.001)).length*1000 if hit else None)
    fit=[]
    for r in [34.85,35.28,35.79]:
        for th in np.arange(72)*2*pi/72:
            x,y=r*cos(th),r*sin(th);a=ray(pot,(x,y,80),(0,0,-1),48.);b=ray(lid,(x,y,51.50),(0,0,1),12.)
            if a and b:fit.append((b.z-a.z)*1000.)
    vent=all(ray(lid,(VENT[0]+dx,VENT[1]+dy,52.),(0,0,1),12.) is None for dx,dy in [(0.,0.),(.3,0),(-.3,0),(0,.3),(0,-.3)])
    vals=dict(pot=p,lid=l,filter_open=[sum(params),len(params)],filter_inter_hole_walls=[sum(solid),len(solid)],vent=vent,
        bore_segment_visibility=[sum(ax),len(ax)],bore_wall_samples=sum(v is not None for v in wall),bore_total=len(wall),
        lid_to_seat_mm=np.percentile(fit,[0,50,100]).tolist() if fit else [],seat_samples=len(fit),lid_seated_crossings=len(pot.overlap(lid)))
    print('POT FIT',mode,vals,flush=True);(out/('pot-fit-'+mode+'.json')).write_text(json.dumps(vals,indent=2))
    if any(a['parts']!=1 or a['nonmanifold'] or a['signed_volume']<=0 for a in (p,l)) or not all(params+solid+ax) or not vent or None in wall or len(fit)!=216 or min(fit)<.008 or pot.overlap(lid):raise ValueError('Actual shell, bore or seat failed')
def vessel(out,sc,mode):
    po=sc.objects['Thrown body and continuous spout'];lo=sc.objects['Turned lid with seating lip']
    pot,p=body(po);lid,l=body(lo)
    def band_at(z,A):
        pts=[]
        for ang in np.arange(A)*(2*pi/A):
            h=pot.ray_cast(Vector((0,0,z*.001)),Vector((cos(ang),sin(ang),0)),.160)[0]
            if h:pts.append((h.x*1000.,h.y*1000.))
        if len(pts)!=A:return None
        a=np.array(pts);b=np.roll(a,-1,axis=0);return .5*abs(float(np.sum(a[:,0]*b[:,1]-a[:,1]*b[:,0])))
    # Row-integrated cavity volume; two quadratures to show mesh/step sensitivity.
    capac=[]
    for delta,rays in [(1.0,168),(.50,336)]:
        volume=0.;zfill=46.5
        for i in range(int(np.ceil(zfill/delta))):
            z=(i+.5)*delta
            toward=pot.ray_cast(Vector((0,0,z*.001)),Vector((0,0,-1)),.080)[0]
            if not toward or toward.z<.005:continue
            any_inside=band_at(z,rays)
            if any_inside is not None:volume+=min(delta,zfill-i*delta)*any_inside
        capac.append(volume/1000.)
    lifts=[]
    for sz in [0.,.2,.7,1.1,1.7,2.5,4.5,7.,11.5,16.]:
        lo.location.z=sz*.001;bpy.context.view_layer.update();raised,_=body(lo);lifts.append([sz,len(pot.overlap(raised))])
    nominal=[]
    for ang in np.arange(144)*2*pi/144:
        d=Vector((cos(ang),sin(ang),0))
        for z in [53.02,53.56,54.05]:
            a=pot.ray_cast(Vector((0,0,z*.001)),d,.100)[0]
            # Lid has moved in the raw scene, but "lid" is the static seated BVH.
            b=lid.ray_cast(d*.095+Vector((0,0,z*.001)),-d,.095)[0]
            if a and b:nominal.append((a.length-b.length)*1000.)
    data=dict(capacity_at_nominal_fill_mL=capac,fill_plane_mm=46.5,axial_lift_crossings=lifts,
       radial_gap_min_med_max_mm=np.percentile(nominal,[0,50,100]).tolist(),radial_checks=len(nominal))
    print('POT CAPACITY',mode,data,flush=True);(out/('load-fit-'+mode+'.json')).write_text(json.dumps(data,indent=2))
    if any(v for _,v in lifts) or len(nominal)!=432 or min(nominal)<.30 or max(nominal)>1.24:raise ValueError('Actual lift or fit failed')
def main(tag,mode,view,w='960',spp='52'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    key=view.removeprefix('flat-')
    if view.startswith('flat-'):
        finish=next(m for m in bpy.data.materials if ' flow glaze' in m.name or ' pool glaze' in m.name);tree=finish.node_tree;bs=tree.nodes['Principled BSDF'];tree.links.remove(bs.inputs['Base Color'].links[0]);bs.inputs['Base Color'].default_value=(.681,.570,.439,1) if 'cream' in finish.name else (.046,.028,.015,1)
    if view=='audit':return audit(out,sc,mode)
    if view=='vessel':return vessel(out,sc,mode)
    if key in ('filter','open','seat'):
        ob=sc.objects['Turned lid with seating lip'];ob.location+=Vector((-.100,.016,-.047));bpy.context.view_layer.update()
    cam=studio(sc);pos,aim,sz={'pot':((.183,-.203,.183),(.001,-.024,.036),.236),'open':((.075,-.066,.252),(-.011,-.018,.039),.221),
      'filter':((-.051,-.016,.121),(.050,0,.023),.053),'seat':((.021,-.141,.129),(0.,-.029,.044),.098),
      'nozzle':((.172,-.037,.113),(.083,0.,.054),.059),'foot':((-.037,-.145,.058),(-.020,-.021,.021),.083),'glaze':((.108,-.208,.089),(.029,-.042,.025),.054)}[key]
    cam.location=pos;orient(cam,aim);cam.data.type='ORTHO';cam.data.ortho_scale=sz;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp);f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
