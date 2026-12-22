"""Physical and render checks of Tess stoneware in both native and imported forms."""
from pathlib import Path
from math import pi
import sys,json,bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from tess import ROOT,ASSET,NAME
from lookdev import load,studio,orient

def hits(tree,start,d,size):
    q=Vector(start);v=Vector(d);a=tree.ray_cast(q,v,size)
    if a[0] is None:raise ValueError(('ray miss',start,d))
    return a

def audit(out,sc,fmt):
    ob=sc.objects[NAME]
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    opened=sum(not e.is_manifold for e in b.edges)
    if opened:bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
    tree=BVHTree.FromBMesh(b)
    a=np.arange(88)*2*np.pi/88
    wall=[]
    for z in (.020,.024,.035,.043,.051,.060,.066):
        for u in a:
            d=np.array((np.cos(u),np.sin(u),0.))
            p,n,*_=hits(tree,(.0008,-.0012,z),d,.15)
            q,m,*_=hits(tree,tuple(p+.0000008*Vector(d)),d,.036)
            if n.dot(d)>-.12 or m.dot(d)<.12:
                raise ValueError(('pair reversed',z,float(u),n.dot(d),m.dot(d)))
            wall.append((q-p).length*1000.)
    foot=[];inside=[]
    for u in a[::2]:
        x,y=np.cos(u),np.sin(u)
        foot.append(1000.*hits(tree,(.0477*x,.0477*y,-.008),(0,0,1),.032)[0].z)
        inside.append(1000.*hits(tree,(.044*x,.044*y,.10),(0,0,-1),.12)[0].z)
    lo=1000.*hits(tree,(0,0,-.011),(0,0,1),.047)[0].z
    hi=1000.*hits(tree,(0,0,.093),(0,0,-1),.12)[0].z
    xyz=np.asarray([tuple(v.co) for v in b.verts])
    m=dict(native_open_edges=opened,physical_open=sum(not e.is_manifold for e in b.edges),material_groups=len(ob.data.materials),
      degenerate_faces=sum(f.calc_area()<1e-13 for f in b.faces),volume_ml=b.calc_volume(signed=True)*1e6,
      rim_extent_mm=list(1000.*(xyz.max(0)-xyz.min(0))),wall_samples=len(wall),
      radial_wall_mm=np.percentile(wall,[0,5,50,95,100]).tolist(),
      foot_rays=len(foot),foot_plane_mm=[min(foot),max(foot)],cavity_rays=len(inside),
      cavity_perimeter_z_mm=[min(inside),max(inside)],centre_floor_wall_mm=hi-lo)
    b.free()
    print('TESS QA',fmt,m,flush=True);(out/('tess-fit-'+fmt+'.json')).write_text(json.dumps(m,indent=2))
    if m['physical_open'] or m['degenerate_faces'] or m['material_groups']!=3 or min(wall)<3.1 or hi-lo<4.5 or max(foot)>.18:
        raise ValueError('Physical geometry audit failed')

def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    c=studio(sc);P,T,S={'hero':((.166,-.333,.260),(.004,0,.035),.357),
        'pool':((.118,-.161,.218),(.027,-.002,.023),.165),
        'rim':((.138,-.170,.123),(.074,-.085,.053),.069),
        'above':((.007,-.023,.515),(.002,0,.006),.304),
        'foot':((.167,-.248,.124),(.007,0,.029),.167)}[view]
    if view=='foot':
        g=sc.objects[NAME];g.rotation_euler[0]=pi;bpy.context.view_layer.update()
        g.location.z=.073
    c.location=P;orient(c,T);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dest=out/f'{mode}-{view}-{w}.png'
    if dest.exists():raise FileExistsError(dest)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
