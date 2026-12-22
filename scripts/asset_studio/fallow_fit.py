"""Fit and presentation for Fallow's real drawer and hand-cranked burr geometry."""
from pathlib import Path
from math import pi
import sys,json,bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from fallow import ASSET,ROOT
from lookdev import load,studio,orient
from studio_geometry import shell

DRAWER=('Drawer solid open cavity','Drawer solid shaped front plate','Drawer curved cast bronze pull')
ROTOR='Spiral ceramic inner burr'
STATOR='Fixed outer conical burr with true outlet'
HOPPER='Turned warm brass open hopper'
CRANK=('Central spindle and cap','Soft S-curved brushed bronze crank','Crank handgrip spindle','Turned oiled ash hand knob')

def tree_at(obj,mat=None):
    b=bmesh.new();b.from_mesh(obj.data);b.transform((mat or Matrix.Identity(4))@obj.matrix_world)
    if any(not e.is_manifold for e in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
    t=BVHTree.FromBMesh(b);b.free();return t

def audit(sc,out,fmt):
    M={o.name:shell(o) for o in sc.objects if o.type=='MESH'}
    if any(m['signed_volume']<=0 or m['no_manifold_edges'] for _,_,_,m in M.values()):
        raise ValueError({name:m for name,(_,_,_,m) in M.items() if m['signed_volume']<=0 or m['no_manifold_edges']})
    cases=[M[k][0] for k in M if k.startswith(('Oiled ash case','Internal drawer runner','Closed case back','Front wall','Solid foot plinth'))]
    moving=[sc.objects[k] for k in DRAWER]
    drawer_bad=[]
    for d in np.linspace(0.,74.0,35):
        trans=Matrix.Translation((0,-.001*d,0))
        if any(tree_at(ob,trans).overlap(f) for ob in moving for f in cases):drawer_bad.append(float(d))
    deck=M['Hopper deck with true bore'][0]
    rotor=M[ROTOR][0];outer=M[STATOR][0];brass=M[HOPPER][0]
    crank_bad=[];burr_bad=[]
    for phi in np.linspace(0.,2*pi,43,endpoint=False):
        T=Matrix.Rotation(float(phi),4,'Z')
        t=tree_at(sc.objects[ROTOR],T);c=tree_at(sc.objects[CRANK[1]],T);k=tree_at(sc.objects[CRANK[3]],T)
        if t.overlap(outer):burr_bad.append(float(phi))
        if c.overlap(brass) or k.overlap(brass):crank_bad.append(float(phi))
    gap=[]
    for z in (.1169,.1176,.1184,.121,.124,.127,.129):
        for phi in np.linspace(0.,2*pi,96,endpoint=False):
            u=np.array([np.cos(phi),np.sin(phi),0.])
            origin=Vector((0,0,z));vec=Vector(u)
            p=rotor.ray_cast(origin,vec,.018)[0];q=outer.ray_cast(origin,vec,.023)[0]
            if p is None or q is None:raise ValueError('Missing burr radial hit')
            gap.append(1000.*(q-p).dot(vec))
    joins={
      'fascia_to_drawer':len(M[DRAWER[0]][0].overlap(M[DRAWER[1]][0])),
      'pull_to_fascia':len(M[DRAWER[2]][0].overlap(M[DRAWER[1]][0])),
      'hopper_to_deck':len(brass.overlap(deck)),
      'spindle_to_burr':len(M[CRANK[0]][0].overlap(rotor)),
      'arm_to_spindle':len(M[CRANK[0]][0].overlap(M[CRANK[1]][0])),
      'knob_to_pivot':len(M[CRANK[2]][0].overlap(M[CRANK[3]][0])),
    }
    # Axial geometric opening test, avoids solid housing and exposed mill mechanism.
    open_deck=sum(deck.ray_cast(Vector((.012*np.cos(p),.012*np.sin(p),.153)),Vector((0,0,-1)),.060)[0] is None
       for p in np.linspace(0,2*pi,56,endpoint=False))
    r=dict(meshes=len(M),drawer_positions=35,drawer_bad_mm=drawer_bad,crank_positions=43,crank_bad_rad=crank_bad,
        burr_bad_rad=burr_bad,burr_samples=len(gap),burr_gap_mm=np.percentile(gap,[0,5,50,95,100]).tolist(),
        open_deck_rays=open_deck,contact_triangles=joins)
    print('FALLOW QA',fmt,r,flush=True);(out/('fallow-fit-'+fmt+'.json')).write_text(json.dumps(r,indent=2))
    if drawer_bad or crank_bad or burr_bad or min(gap)<.32 or open_deck!=56 or not all(joins.values()):
        raise ValueError('Drawer, burr or contact failed')

def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(sc,out,mode)
    c=studio(sc)
    P,T,S={'hero':((.237,-.381,.261),(.012,0,.098),.327),
           'drawer':((.138,-.282,.149),(0,-.053,.032),.184),
           'burr':((.042,-.065,.268),(0,0,.140),.126),
           'knob':((.203,-.134,.247),(.062,0,.177),.127),
           'drawerfit':((.161,-.214,.156),(0,-.023,.042),.160)}[view]
    if view=='drawer':
        for k in DRAWER:sc.objects[k].location.y-=.047
    if view=='burr':
        for k in CRANK[1:]:sc.objects[k].hide_render=True
    c.location=P;orient(c,T);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dest=out/f'{mode}-{view}-{w}.png'
    if dest.exists():raise FileExistsError(dest)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
