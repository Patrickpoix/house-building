"""Audit Vela's actual closed shell elements, piping and functional-looking zipper assembly."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils import Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from vela import ROOT,ASSET,SKIN_NAMES,A0,A1,outline,outward
from studio_geometry import shell,part_crossing
from lookdev import load,studio,orient

def audit(out,scene,fmt):
    trees={o.name:shell(o) for o in scene.objects if o.type=='MESH'}
    top=trees[SKIN_NAMES[0]][0];bottom=trees[SKIN_NAMES[1]][0]
    welt=trees['Bias-cut welt around uninterrupted seams'][0]
    assembly={}
    for sign,body in ((-1,bottom),(1,top)):
        lip=trees['Folded seam lip '+str(sign)][0];tape=trees['Recessed woven tape '+str(sign)][0]
        flange=trees['Inner sewn zipper flange '+str(sign)][0]
        assembly[str(sign)]=dict(lip_cover=len(lip.overlap(body)),flange_cover=len(flange.overlap(body)),
            tape_flange=len(tape.overlap(flange)),welt_cover=len(welt.overlap(body)))
    z,ids,_,zz=trees['Interleaving recessed zipper nylon coils']
    tests=[trees['Recessed woven tape '+str(sign)][0] for sign in (-1,1)]
    anchored={int(ids[i]) for q in tests for i,j in z.overlap(q)}
    hd=trees['Closed-fitted satin bronze slider'][0];p=trees['Open eye bronze pull'][0]
    q=np.linspace(A0+.13,A1-.13,83);B=outline(q);N=outward(q);clear=0
    for v,n in zip(B,N):
        o=Vector(.001*(v+4.*n));d=Vector(-n)
        if top.ray_cast(o,d,.0037)[0] is None and bottom.ray_cast(o,d,.0037)[0] is None:clear+=1
    counts={k:m for k,(_,_,_,m) in trees.items()}
    m=dict(counts=counts,assembly=assembly,coils_anchored=len(anchored),
       coil_pair_crossings=part_crossing(z,ids),front_gap_rays=[clear,len(q)],
       slider_zip_pairs=len(z.overlap(hd)),pull_hinge_pairs=len(p.overlap(hd)))
    print('VELA QA',fmt,m,flush=True);(out/('vela-fit-'+fmt+'.json')).write_text(json.dumps(m,indent=2))
    if any(v['no_manifold_edges'] or v['signed_volume']<=0. for v in counts.values()):
        raise ValueError('Invalid actual shell or assembly')
    if any(not all(a.values()) for a in assembly.values()) or not clear or not m['slider_zip_pairs'] or not m['pull_hinge_pairs']:
        raise ValueError('Disconnected part or no actual cover seam line')
    if len(anchored)!=zz['closed_parts'] or m['coil_pair_crossings']:
        raise ValueError('Loose or intersecting coil')

def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    c=studio(sc)
    p=outline(np.array([A1+.031]))[0]*.001
    P,T,S={'full':((.405,-.52,.407),(0,0,.048),.685),
        'weave':((.178,-.243,.321),(.047,-.078,.088),.125),
        'welt':((-.228,.217,.171),(-.149,.100,.057),.099),
        'zip':((p[0]+.022,p[1]-.123,p[2]+.040),tuple(p),.086),
        'above':((.009,-.006,.91),(0,0,.06),.620)}[view]
    c.location=P;orient(c,T);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dest=out/f'{mode}-{view}-{w}.png'
    if dest.exists():raise FileExistsError(dest)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
