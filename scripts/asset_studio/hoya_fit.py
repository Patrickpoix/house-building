"""Check opposing leaves, actual inflorescence roots and visible flowers on each portable format."""
from pathlib import Path
import sys,json,numpy as np,bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from luma import ASSET,ROOT
from lookdev import load,studio,orient
def bounds(ob,walk=False):
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    if any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
    b.faces.index_update();b.faces.ensure_lookup_table();tree=BVHTree.FromBMesh(b)
    invalid=sum(not e.is_manifold for e in b.edges);signed=b.calc_volume(signed=True);comps=np.zeros(len(b.faces),np.int32);n=0;lod=[]
    if walk:
        for f in b.faces:f.tag=False
        for f in b.faces:
            if f.tag:continue
            start=f;f.tag=True;todo=[f];samples=[]
            while todo:
                u=todo.pop();comps[u.index]=n;samples.append(u)
                for ed in u.edges:
                    for v in ed.link_faces:
                        if not v.tag:v.tag=True;todo.append(v)
            name=ob.data.materials[start.material_index].name;lod.append(name);n+=1
    out=dict(index=comps,parts=n,types=lod,nonmanifold=invalid,signed_volume=signed);b.free();return tree,out
def unique_from(a,b,ix):
    return {int(ix[i]) for i,j in a.overlap(b)}
def audit(out,sc,mode):
    wir,_=bounds(sc.objects['Upright ash training bow']);ground,_=bounds(sc.objects['Loam and bark bed'])
    stem,_=bounds(sc.objects['Stem system and opposite petioles'])
    foliage,L=bounds(sc.objects['Rigid fleshy paired leaves'],True)
    roots=unique_from(foliage,stem,L['index']);fl=[]
    bark,bark_data=bounds(sc.objects['Bark flecks actually embedded in soil'],True)
    bark_hits=unique_from(bark,ground,bark_data['index'])
    contact={}
    for label,rr in [('bow',wir),('stems',stem)]:
        hits=rr.overlap(ground);obj=sc.objects['Loam and bark bed'];seats=[]
        for _,j in hits:
            if j<len(obj.data.polygons):seats.append((obj.matrix_world@obj.data.polygons[j].center).x*1000.)
        contact[label]=[bool(len(seats) and min(seats)<-35),bool(len(seats) and max(seats)>35)]
    pairs={(min(int(L['index'][a]),int(L['index'][b])),max(int(L['index'][a]),int(L['index'][b]))) for a,b in foliage.overlap(foliage) if L['index'][a]!=L['index'][b]}
    for j in ['1','2']:
        umbel,C=bounds(sc.objects['Two-tier wax corolla and corona '+j],True);ped,_=bounds(sc.objects['Flower pedicel fan '+j],True)
        contacts=unique_from(umbel,ped,C['index'])
        count={n:C['types'].count(n) for n in set(C['types'])}
        roots0=sum(C['types'][i].startswith('Shell-pink') for i in contacts)
        core=set()
        for a,b in umbel.overlap(umbel):
            if C['index'][a]!=C['index'][b]:
                i=C['index'][a];typ=C['types'][i]
                if typ.startswith(('Burgundy','Warm ivory')):core.add(i)
        fl.append(dict(total=C['parts'],materials=count,open_edges=C['nonmanifold'],corollas_on_pedicel=roots0,attached_nested_cores=len(core),volume=C['signed_volume']))
    t=dict(opposing_leaves=L['parts'],actual_leaf_roots=len(roots),leaf_manifold=L['nonmanifold'],
        vine_hoop_contact_pairs=len(stem.overlap(wir)),ground_contacts=contact,leaf_contacts=sorted(pairs),bark_contact=[len(bark_hits),bark_data['parts']],flower_counts=fl)
    print('LUMA FIT',mode,t,flush=True);with_report=out/('plant-fit-'+mode+'.json');with_report.write_text(json.dumps(t,indent=2))
    if L['parts']!=52 or len(roots)!=52 or L['nonmanifold'] or pairs or len(bark_hits)!=bark_data['parts'] or not all(all(c) for c in contact.values()):raise ValueError('Inspect real plant and soil attachments')
    if any(c['total']!=84 or c['open_edges'] or c['volume']<=0 or c['corollas_on_pedicel']!=28 or c['attached_nested_cores']!=56 for c in fl):raise ValueError('Inspect waxflower pedicels and nested coronas')
def main(tag,mode,view='audit',w='960',spp='52'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    cam=studio(sc);P,A,S={'plant':((.236,-.562,.329),(0,0,.186),.456),'cluster':((.135,-.168,.341),(.070,-.053,.297),.109),
        'petals':((.115,-.174,.330),(.075,-.058,.303),.042),'vine':((-.111,-.260,.323),(-.075,-.010,.288),.100),
        'pot':((.144,-.194,.121),(.01,-.030,.048),.170),'reverse':((.132,.520,.256),(.006,.013,.179),.440)}[view]
    cam.location=P;orient(cam,A);cam.data.type='ORTHO';cam.data.ortho_scale=S;cam.data.clip_start=.001
    sc.render.resolution_x=int(w)*3//4 if view in ('plant','reverse') else int(w);sc.render.resolution_y=int(w) if view in ('plant','reverse') else int(w)*3//4
    sc.cycles.samples=int(spp);f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
