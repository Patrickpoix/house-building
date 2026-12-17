"""Reopen the actual notebook. Count topological punctures and trace sewing channels in each format."""
from pathlib import Path
from math import pi
import sys,bpy,bmesh,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from isola import ASSET,ROOT,LID,BOTTOM
from bifolia import NQ,NF,BASE,PITCH,STATIONS
from lookdev import load,studio,orient
def mesh(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
    if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
    chi=len(bm.verts)-len(bm.edges)+len(bm.faces);vol=bm.calc_volume(signed=True);op=sum(not e.is_manifold for e in bm.edges)
    small=sum(f.calc_area()<=5e-15 for f in bm.faces);zmin=min(v.co.z for v in bm.verts)*1000.
    bb=BVHTree.FromBMesh(bm);bm.free();return bb,chi,vol,op,small,zmin
def audit(out,sc,mode):
    allm={ob.name:mesh(ob) for ob in sc.objects if ob.type=='MESH'}
    pages={k:v[0] for k,v in allm.items() if k.startswith('Gathering')}
    boards={k:v[0] for k,v in allm.items() if k.endswith('covered board')}
    yarn={k:v[0] for k,v in allm.items() if k.startswith('Single waxed length')}
    def xray(bb,y,z):return bb.ray_cast(Vector((-.011,y*.001,z*.001)),Vector((1,0,0)),.014)[0]
    for name,expected in [('Front covered board','Front coast foil'),('Back covered board','Petrol bookcloth')]:
        ob=sc.objects[name]
        assigned={ob.data.materials[f.material_index].name if ob.data.materials[f.material_index] else None for f in ob.data.polygons}
        if assigned!={expected}:raise ValueError((name,'inactive bookcloth',assigned))
    op=[];wrong=[];backed=[];threaded=0;window=0;fail=[]
    for q in range(NQ):
        z=BASE+q*PITCH
        for k in range(NF):
            name='Gathering %02d folio %d'%(q+1,k+1);bb=pages[name];cen=allm[name]
            if cen[1]!=-10:wrong.append((name,cen[1]))
            for y in STATIONS:
                op.append(xray(bb,y,z) is None)
                backed.append(xray(bb,y+.88,z) is not None)
        for y in STATIONS:
            # Verify each cord is actually present within the narrow throat; more than one
            # cord can sew a station. Ray down through real geometry in the perforated zone.
            n=0
            for sgn in [-1,1]:
                ori=Vector((.00085,(y+sgn*.13)*.001,(z+.70)*.001))
                if any(ref.ray_cast(ori,Vector((0,0,-1)),.0014)[0] is not None for ref in yarn.values()):n+=1
            window+=2;threaded+=n
            if n!=2:fail.append((q,int(y),n))
    drilled=[];edge=[]
    for name,bb in boards.items():
        z=LID+3.25 if name.startswith('Front') else BOTTOM+.90
        for y in STATIONS:
            for dx,dy in [(0,0),(.24,0),(-.24,0),(0,.24),(0,-.24)]:
                drilled.append(bb.ray_cast(Vector(((4.2+dx)*.001,(y+dy)*.001,z*.001)),Vector((0,0,-1)),.0045)[0] is None)
            edge.append(bb.ray_cast(Vector((.00505,y*.001,z*.001)),Vector((0,0,-1)),.0045)[0] is not None)
    collision=[]
    for tn,thread in yarn.items():
        for nm,body in {**pages,**boards}.items():
            cross=thread.overlap(body)
            if cross:
                ob=sc.objects[nm];coords=[(ob.matrix_world@ob.data.polygons[ix].center)*1000. for ix in sorted({j for i,j in cross}) if ix<len(ob.data.polygons)]
                span=np.array(coords);collision.append((tn,nm,len(cross),np.round(np.min(span,axis=0),3).tolist(),np.round(np.max(span,axis=0),3).tolist()))
    row=dict(bifolia=len(pages),gatherings=NQ,closed_board_bores=[sum(drilled),len(drilled)],surrounding_board=[sum(edge),len(edge)],
        through_fold_punch=[sum(op),len(op)],solid_paper_away_from_punch=[sum(backed),len(backed)],
        threaded_half_stations=[threaded,window],missing_thread=fail,wrong_paper_euler=wrong,
        nonmanifold=[n for n,r in allm.items() if r[3]],zero_or_negative=[n for n,r in allm.items() if r[2]<=0. or r[4]],
        thread_sheet_or_board_collisions=collision,lowest_point_mm=min(r[5] for r in allm.values()))
    print('ISOLA FIT',mode,row,flush=True);(out/('signature-fit-'+mode+'.json')).write_text(json.dumps(row,indent=2))
    if wrong or not all(op+backed+drilled+edge) or fail or collision or row['nonmanifold'] or row['zero_or_negative']:raise ValueError('See local signature-fit report')
def cord_pairs(out,sc,mode):
    sticks={o.name:mesh(o)[0] for o in sc.objects if o.name.startswith('Single waxed length')}
    objects={o.name:o for o in sc.objects if o.name in sticks};inter=[]
    for a,aa in sticks.items():
        for b,bb in sticks.items():
            if b<=a:continue
            overlaps=aa.overlap(bb)
            if overlaps:
                ob=objects[a];ids={x for x,y in overlaps};xyz=np.array([list(ob.matrix_world@ob.data.polygons[k].center) for k in ids if k<len(ob.data.polygons)])*1000.
                inter.append(dict(pair=[a,b],faces=len(overlaps),inside=int(sum(xyz[:,0]>.8)),near=int(sum((xyz[:,0]<=.8)&(xyz[:,0]>-.7))),outside=int(sum(xyz[:,0]<=-.7)),examples=np.round(xyz[::max(1,len(xyz)//8)][:9],3).tolist()))
    checks=0;both=0;clear=[];failed=[];H=-1.56
    for g in range(3):
        for limb in range(2):
            own=sticks['Single waxed length %d%s'%(g+1,'AB'[limb])];prev=sticks['Single waxed length %d%s'%(g+1,'BA'[limb])]
            for qs in range(NQ):
                y=STATIONS[2*g+((1-limb) if qs%2==0 else limb)];m=1 if limb==0 else -1
                base=BASE+PITCH*qs+(.027 if limb==0 else -.027);miss=[]
                for phi in np.linspace(84.,383.,19):
                    angle=phi*pi/180.;f=(phi-78.)/312.;z=base-.54-.28*f
                    origin=Vector((H*.001,float(y)*.001,z*.001));d=Vector((np.cos(angle),m*np.sin(angle),0.));checks+=1
                    h1=prev.ray_cast(origin,d,.00021)[0];h2=own.ray_cast(origin,d,.00067)[0]
                    if h1 and h2:
                        gap=(h2-origin).dot(d)*1000-(h1-origin).dot(d)*1000
                        if gap>.02:both+=1;clear.append(gap)
                        else:miss.append(round(phi,1))
                    else:miss.append(round(phi,1))
                if miss:failed.append((g,limb,qs,miss))
    stats=dict(contacts=inter,lock_angle_checks=checks,verified_inner_and_outer=both,
        measured_clearance_mm=np.percentile(clear,[0,50,100]).tolist() if clear else None,failed=failed)
    print('CORD PAIRS',mode,stats,flush=True)
    (out/('cord-pairs-'+mode+'.json')).write_text(json.dumps(stats,indent=2))
    if inter or failed:raise ValueError('Thread routing needs physical inspection')
def selfcheck(out,sc,mode):
    stats={};examples=[]
    for ob in (o for o in sc.objects if o.name.startswith('Single waxed length')):
        bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
        if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
        bm.faces.index_update();bm.faces.ensure_lookup_table();bb=BVHTree.FromBMesh(bm)
        hits=[(a,b) for a,b in bb.overlap(bb) if a<b and not set(bm.faces[a].verts).intersection(bm.faces[b].verts)]
        stats[ob.name]=len(hits)
        for a,b in hits[::max(1,len(hits)//4)][:5]:examples.append([ob.name,np.round(np.array(bm.faces[a].calc_center_median())*1000,3).tolist()])
        bm.free()
    print('SELF CORD',mode,stats,examples,flush=True);(out/('cord-self-'+mode+'.json')).write_text(json.dumps(dict(stats=stats,examples=examples),indent=2))
    if sum(stats.values()):raise ValueError('see self-contact diagnostic')
def main(tag,mode,view,w='960',samp='56'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view=='cords':return cord_pairs(out,sc,mode)
    if view=='self':return selfcheck(out,sc,mode)
    cam=studio(sc);pos,aim,size={'cover':((-.099,-.164,.185),(.059,0,.011),.244),'chain':((-.082,-.063,.047),(-.0008,-.049,.012),.035),
      'tail':((-.055,-.193,.045),(.021,-.076,.013),.078),'foil':((.087,.009,.147),(.066,.008,.026),.067),
      'station':((-.069,-.012,.047),(.001,-.013,.017),.025),'edge':((.171,-.084,.054),(.116,-.031,.012),.061),
      'top':((.058,-.004,.270),(.059,0,.014),.243),'closed':((-.176,-.059,.062),(.049,0,.013),.236)}[view]
    cam.location=pos;orient(cam,aim);cam.data.type='ORTHO';cam.data.ortho_scale=size;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(samp);dst=out/f'{mode}-{view}-{w}.png'
    if dst.exists():raise FileExistsError(dst)
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
