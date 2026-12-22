"""Check the dried truss joint graph and real portable membrane appearance."""
from pathlib import Path
import sys,json,numpy as np,bpy
from mathutils import Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from silva import ASSET,ROOT
from lookdev import load,studio,orient
from studio_geometry import shell

def audit(out,scene,fmt):
    M={ob.name:shell(ob) for ob in scene.objects if ob.type=='MESH'}
    issues={k:{'open':v[3]['no_manifold_edges'],'volume':v[3]['signed_volume']} for k,v in M.items() if v[3]['no_manifold_edges'] or v[3]['signed_volume']<=0.}
    joints=[];leaf=[]
    for j in range(21):
        sept=M[f'Persistent silver septum {j:02d}'][0];leaf.append(sept)
        rim=M[f'Closed papery replum {j:02d}'][0];pend=M[f'Pedicel {j:02d}'][0]
        sec=M[f'Secondary dried raceme {j//3:02d}'][0]
        main=M['Main dried cut raceme'][0]
        joints.append([len(sept.overlap(rim)),len(rim.overlap(pend)),len(pend.overlap(sec)),len(sec.overlap(main))])
    pair=[
        [i,j,len(hit)] for i,p in enumerate(leaf) for j,q in enumerate(leaf) if j>i for hit in (p.overlap(q),) if hit
    ]
    valves={};seeds={}
    for k,val in M.items():
        if k.startswith('Retained dull valve '):
            j=int(k.split()[-2]);valves[k]=len(val[0].overlap(M[f'Closed papery replum {j:02d}'][0]))
        if k.startswith('Flat seed retained by valve '):
            j=int(k.split()[-2]);seeds[k]=len(val[0].overlap(M[f'Retained dull valve {j:02d} 1'][0]))
    m=dict(meshes=len(M),shell_issues=issues,real_joints=joints,valve_roots=valves,retained_seed_roots=seeds,septum_crossings=pair)
    print('SILVA QA',fmt,m,flush=True);(out/('silver-fit-'+fmt+'.json')).write_text(json.dumps(m,indent=2))
    if issues or not all(all(row) for row in joints) or not all(valves.values()) or not all(seeds.values()) or pair:
        raise ValueError('Invalid specimen: weld, retain or separate the actual dried bodies')

def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    c=studio(sc)
    viewdat={'stem':((.148,-.601,.371),(.022,-.010,.194),.565),
       'pods':((.083,-.304,.398),(.041,-.005,.335),.194),
       'reverse':((-.102,.357,.368),(.019,-.005,.296),.214)}
    if view in ('detail','back'):
        o=sc.objects['Persistent silver septum 16']
        xyz=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])
        T=xyz.mean(0);_,e=np.linalg.eigh(np.cov(xyz.T));n=e[:,0]
        if n[1]>0:n=-n
        P=T+.169*n+np.array([.009,0,.012]);S=.061
    else:P,T,S=viewdat[view]
    c.location=P;orient(c,T);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    if view=='back':
        bpy.ops.object.light_add(type='AREA',location=T-.105*n);ob=bpy.context.object
        ob.data.shape='DISK';ob.data.size=.165;ob.data.energy=16.;orient(ob,T)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dest=out/f'{mode}-{view}-{w}.png'
    if dest.exists():raise FileExistsError(dest)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
