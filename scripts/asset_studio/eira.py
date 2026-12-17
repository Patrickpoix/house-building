"""Eira-T06: warm nonwoven felt basket, true hand cutouts and independent top binding."""
from pathlib import Path
from math import pi,cos,sin
import sys,bpy,bmesh,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from eira_felt import woolfelt,geodesic
from lune import surface
from isola import sweepyarn
from ocellus import Batch
from worsted import plain
ASSET='Eira-T06';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def cup(mat):
    q=np.arange(248)*2*pi/248;v=[];r=[];f=[];uv=[]
    def ring(h,rr,scale=1.):
        factor=np.asarray(geodesic(q,h,rr));factor[:,:2]*=scale
        r.append(list(range(len(v),len(v)+len(q))));v.extend(factor)
    v.append((0.,0.,.25));r.append([0])
    for k in np.linspace(.06,1.0,16):ring(.25+(k**8)*2.28,0,float(k))
    for h in np.linspace(3.35,150.0,96):ring(h,0.)
    for a in np.linspace(0.,pi,18)[1:]:ring(150.+2.39*sin(a),-2.39+2.39*cos(a))
    for h in np.linspace(149.4,8.35,93):ring(h,-4.78+.31*sin(h*.019))
    for k in np.linspace(.98,.045,16):ring(7.9+(k**5)*.43,-4.78,float(k))
    r.append([len(v)]);v.append((0,0,7.9))
    for j,(a,b) in enumerate(zip(r,r[1:])):
        for i in range(len(q)):
            k=(i+1)%len(q);x=i/len(q);y=(i+1)/len(q)
            if len(a)==1:ff=[a[0],b[k],b[i]];uu=[((x+y)*.5,0),(y,.014),(x,.014)]
            elif len(b)==1:ff=[a[i],a[k],b[0]];uu=[(x,.014),(y,.014),((x+y)*.5,0)]
            else:
                ff=[a[i],a[k],b[k],b[i]]
                # Use planar mm chart on both bottoms; polar chart up the fabric.
                if max(v[t][2] for t in ff)<8.4:uu=[(v[t][0]/223.+.5,v[t][1]/176.+.5) for t in ff]
                else:uu=[(5.*x,v[ff[0]][2]/153.),(5.*y,v[ff[1]][2]/153.),(5.*y,v[ff[2]][2]/153.),(5.*x,v[ff[3]][2]/153.)]
            f.append(ff);uv.extend(uu)
    return surface('Single turned felt wall and floor',(np.array(v)*.001).tolist(),f,uv,mat)
def cuts(o):
    for sign in [-1,1]:
        n=64;p=[];f=[]
        for X in ([.077,.151] if sign>0 else [-.151,-.077]):
            for a in np.arange(n)*2*pi/n:
                y=np.sign(cos(a))*abs(cos(a))**.53*25.80
                z=np.sign(sin(a))*abs(sin(a))**.60*8.78+112.5
                p.append((X,y*.001,z*.001))
        for j in range(n):
            k=(j+1)%n;f.append([j,k,k+n,j+n])
        f.extend([list(range(n-1,-1,-1)),list(range(n,2*n))])
        mesh=bpy.data.meshes.new('Temporary slot punch');mesh.from_pydata(p,[],f)
        t=bpy.data.objects.new('Temporary slot punch',mesh);bpy.context.scene.collection.objects.link(t)
        b=bmesh.new();b.from_mesh(mesh);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(mesh);b.free()
        mod=o.modifiers.new('True two-sided grip','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=t
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(t,do_unlink=True)
def binding():
    ba=Batch();q=np.arange(450)*2*pi/450
    for outer in [.18,-4.66]:
        for z in [146.2,148.04,149.9,151.3]:
            p=geodesic(q,z,outer)
            # Actual wrapped tape bounds the shell. Closed-loop paths have no coincident endcaps.
            from glove_sewing import bound_loop
            bound_loop('Wrapped rim row '+str(outer)+' / '+str(z),p,.84,np.array([0.,0.,1.]),bpy.data.materials['Clay felt binding'])
def blanket(o,mat):
    # One connected length each across a line of individually shaped locking passes.
    a=Batch();theta=np.arange(180)*2*pi/180;pts=[]
    for i,t in enumerate(theta):
        for dt,h,r in [(0,148.7,.48),(.0024,144.41,.43),(.0059,142.04,-.99),(.0085,142.30,-4.85),
            (.0113,145.51,-5.10),(.0144,149.10,-5.18),(.0174,151.9,-2.25),(.0203,149.5,.43)]:
            pts.append(geodesic(t+dt,h,r))
    r=np.full(len(pts),.245);sweepyarn(a,np.array(pts),r);a.finish('Original saddle blanket stitch around rim',[mat])
def loft(o,mat):
    from glove_web import source_bvh
    from ocellus import sweep
    from mathutils import Vector
    b=source_bvh(o);rng=np.random.default_rng(72);fibres=Batch();N=2600;dos=0
    for j in range(N):
        if j>1750:
            a=(0 if j%2 else pi)+rng.uniform(-.36,.36);h=rng.uniform(124.,147.)
        else:a=rng.uniform(0.,2*pi);h=rng.uniform(18.,149.8)
        p=geodesic(a,h,0.);side=np.array([p[0],p[1],0.]);side/=np.linalg.norm(side)
        d=Vector(side);point,n,_,_=b.ray_cast(Vector(p*.001)+d*.0031,-d,.012)
        if point is None:continue
        p=np.array(point[:])*1000.;out=np.array(n[:]);out/=np.linalg.norm(out)
        if np.dot(out,side)<.47:continue
        ta=np.cross([0,0,1.],out);ta/=np.linalg.norm(ta);up=np.cross(out,ta)
        az=rng.uniform(0,2*pi);span=rng.uniform(.35,1.24);lift=rng.uniform(.038,.29);g=np.linspace(0,1,6)
        w=np.sin(pi*g*.84);center=p+span*g[:,None]*(ta*cos(az)+up*sin(az))+out*(-.087+lift*w+.14*g)[:,None]
        center+=.17*np.sin(g*pi*1.57)[:,None]*ta*(.88-.48*w)[:,None];rr=.004+.035*(1-g)**.82
        sweep(fibres,center,rr,rr*.78,5);dos+=1
    b2=fibres.finish('Rooted nonwoven felt nap',[mat]);b2['original_drawn_fibres']=dos
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    wool=woolfelt(out);trim=woolfelt(out,'clay');sew=plain('Undyed woven edge cord',(.48,.375,.257),.77)
    o=cup(wool)
    b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(o.data);b.free()
    cuts(o);binding();blanket(o,sew);nap=plain('Oat short felt fibre nap',(.579,.501,.403),.82,.13);loft(o,nap)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    for m in (wool,trim,nap):
        s=m.node_tree.nodes['Principled BSDF'];w=s.inputs['Sheen Weight'].default_value;t=s.inputs['Sheen Tint']
        t.default_value=(*[w*x for x in t.default_value[:3]],1.);s.inputs['Sheen Weight'].default_value=1.
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
