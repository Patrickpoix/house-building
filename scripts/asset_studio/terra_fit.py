"""Audit actual polished chip field, base geometry and product renders."""
from pathlib import Path
import sys, json, bpy, numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from sora import ASSET,ROOT,RZ
from lookdev import load,studio,orient
from studio_geometry import shell,part_crossing

def audit(out,sc,mode):
    top,_,_,topology=shell(sc.objects['Polished cream mineral tabletop']);a,labels,z,av=shell(sc.objects['Individual visible polished face stone chips'])
    e,ei,elev,ed=shell(sc.objects['True edge-exposed mineral chips']) if sc.objects.get('True edge-exposed mineral chips') else (None,None,None,None)
    sides=len({int(ei[k]) for k,j in e.overlap(top)}) if e else 0
    touches=len({int(labels[k]) for k,j in a.overlap(top)})
    legs=[]
    for i in range(1,4):
        f,*_=shell(sc.objects['Tapered ash leg '+str(i)]);pad,*_=shell(sc.objects['Solid cork shoe '+str(i)])
        legs.append([len(f.overlap(top)),len(f.overlap(pad))])
    cross=len({(int(i[k]),int(ei[j])) for k,j in a.overlap(e)}) if e else 0
    mat=dict(top_chip_crossings=part_crossing(a,labels),edge_chip_crossings=part_crossing(e,ei),top_edge_crossings=cross,top=topology,aggregate=av,actual_chip_roots=touches,actual_edge_roots=sides,edge_stats=ed,chip_cap_mm=np.percentile(z,[0,50,100]).tolist(),foot_to_top_contacts=legs)
    print('SORA FIT',mode,mat,flush=True);(out/('minerals-fit-'+mode+'.json')).write_text(json.dumps(mat,indent=2))
    if any(g['no_manifold_edges'] or g['signed_volume']<=0. for g in (topology,av,ed) if g):
        raise ValueError('Open or inverted physical shell')
    if touches!=av['closed_parts'] or (ed and sides!=ed['closed_parts']) or any(not all(p) for p in legs):
        raise ValueError('Disconnected mineral, leg or floor pad')
    if any(mat[k] for k in ('top_chip_crossings','edge_chip_crossings','top_edge_crossings')):
        raise ValueError('Intersecting distinct aggregate chips')
def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    c=studio(sc);P,A,S={'table':((.448,-.617,.557),(0,0,.239),.847),'stone':((.164,-.254,.580),(.063,-.099,.466),.121),
        'edge':((.185,-.355,.531),(.087,-.197,.461),.106),'leg':((.223,-.345,.393),(.076,-.089,.423),.156),'above':((.093,-.151,.945),(0,0,.433),.508)}[view]
    c.location=P;orient(c,A);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp);f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
