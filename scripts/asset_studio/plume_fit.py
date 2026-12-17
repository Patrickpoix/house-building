"""Inspect native and portable Argus meshes and actual optical controls; no source geometry is regenerated."""
from pathlib import Path
from math import atan2,pi
import json,sys,struct,bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from argus import ASSET,ROOT
from lookdev import load,studio,orient
def ins(bb,v):
    p,n,_,ds=bb.find_nearest(v);return p is not None and (v-p).dot(n)<-1.e-8
def inspect(o,baseline,step):
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
    if any(not ed.is_manifold for ed in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
    bad=sum(not ed.is_manifold for ed in bm.edges);tiniest=min(f.calc_area() for f in bm.faces);vol=bm.calc_volume(signed=True)
    bb=BVHTree.FromBMesh(bm);n=0;ck=0;ok=0
    for v in bm.verts:v.tag=False
    for v in bm.verts:
        if v.tag:continue
        v.tag=True;todo=[v];n+=1;sample=baseline is not None and (n-1)%step==0;has=False
        while todo:
            u=todo.pop()
            if sample and not has:has=ins(baseline,u.co)
            for e in u.link_edges:
                k=e.other_vert(u)
                if not k.tag:k.tag=True;todo.append(k)
        if sample:ck+=1;ok+=int(has)
    bm.free();return bb,n,ck,ok,bad,tiniest,vol
def audit(out,sc,mode):
    shaft,n,_,_,bad,_,vol=inspect(sc.objects['Rachis - distal covert'],None,1)
    if bad or n!=1 or vol<=0:raise ValueError('rachis defects')
    rows=[];bvs=[];barbs=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('Barb axes')]
    for seg in sorted(barbs,key=lambda o:o.name):
        tag=seg.name.split()[-1];axes,n,c,a,bc,tc,vc=inspect(seg,shaft,1)
        leaves,m,s,b,bd,td,vd=inspect(sc.objects['Individually rooted barbules '+tag],axes,67)
        rows.append([tag,n,c,a,m,s,b,bc+bd,min(tc,td),min(vc,vd)]);bvs.append(leaves)
    rng=np.random.default_rng(42);vis={}
    for region,xs,ys in [('dense-eye',(-11.5,11.5),(189.,213.)),('lower-loose',(-12.,12.),(87.,114.))]:
        good=0;N=1800
        for x,y in zip(rng.uniform(*xs,N),rng.uniform(*ys,N)):
            p=Vector((x*.001,y*.001,.1));good+=any(bb.ray_cast(p,Vector((0,0,-1)),.2)[0] is not None for bb in bvs)
        vis[region]=[int(good),N]
    info=dict(primary=sum(r[1] for r in rows),primary_root=[sum(r[3] for r in rows),sum(r[2] for r in rows)],
        separately_closed_barbules=sum(r[4] for r in rows),sample_barbule_root=[sum(r[6] for r in rows),sum(r[5] for r in rows)],
        open_edges=sum(r[7] for r in rows),min_face_m2=min(r[8] for r in rows),visibility=vis)
    print('ARGUS FIT',mode,info,flush=True)
    if any(r[9]<=0 for r in rows) or info['open_edges'] or info['min_face_m2']<=1e-16 or info['primary_root'][0]!=info['primary_root'][1] or info['sample_barbule_root'][0]<.975*info['sample_barbule_root'][1]:raise ValueError(info)
    if not vis['lower-loose'][0]<vis['dense-eye'][0]<1800:raise ValueError('vane not open')
    if mode=='glb':
        with (out/(ASSET+'.glb')).open('rb') as f:
            length=struct.unpack('<4sIIII',f.read(20))[3];data=json.loads(f.read(length))
        fields={m['name']:m.get('extensions',{}).get('KHR_materials_iridescence') for m in data['materials'] if m['name'].startswith(('Ocellus','Feather gold','Loose olive'))}
        if len(fields)!=7 or not all(fields.values()):raise ValueError(fields)
        info['iridescence']=fields
    (out/('plume-fit-'+mode+'.json')).write_text(json.dumps(info,indent=2))
def junctions(out,sc,mode):
    def bundles(ob):
        bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
        if any(not e.is_manifold for e in bm.edges):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-9)
        bm.faces.index_update();bm.verts.index_update()
        for v in bm.verts:v.tag=False
        comp=np.empty(len(bm.verts),np.int32);count=0
        for v in bm.verts:
            if v.tag:continue
            v.tag=True;todo=[v]
            while todo:
                k=todo.pop();comp[k.index]=count
                for ed in k.link_edges:
                    vv=ed.other_vert(k)
                    if not vv.tag:vv.tag=True;todo.append(vv)
            count+=1
        cmap=np.zeros(len(bm.faces),np.int32)
        for f in bm.faces:cmap[f.index]=comp[f.verts[0].index]
        bb=BVHTree.FromBMesh(bm);bm.free();return bb,cmap,count
    missing=[];total=0
    for ob in sorted((o for o in sc.objects if o.name.startswith('Individually rooted')),key=lambda o:o.name):
        suf=ob.name.split()[-1];leaves,c,N=bundles(ob);axes,_,_=bundles(sc.objects['Barb axes '+suf])
        touched={int(c[i]) for i,j in leaves.overlap(axes)};absent=sorted(set(range(N))-touched)
        if absent:missing.append((suf,len(absent),absent[:6]))
        total+=N
    stats=dict(independent_barbules=total,without_surface_crossing=sum(r[1] for r in missing),misses=missing)
    print('ROOT INTERSECTION',mode,stats,flush=True)
    (out/('root-junctions-'+mode+'.json')).write_text(json.dumps(stats,indent=2))
    if missing:raise ValueError(stats)
def camera(sc,view,w,spp):
    cam=studio(sc);key=view.replace('plain-','').replace('contrast-','')
    if 'contrast-' in view:
        for m in bpy.data.materials:
            if m.name.startswith(('Loose olive','Ocellus','Feather gold')):
                bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Thin Film IOR'].default_value=1.91;bs.inputs['Metallic'].default_value=.42;bs.inputs['IOR'].default_value=1.43
    if key!='reverse':
        bg=bpy.data.materials.get('Temporary - matte gray')
        if bg:bg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.046,.050,.052,1.)
    if view.startswith('plain-'):
        for m in bpy.data.materials:
            if m.use_nodes:
                bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
                if bs and 'Thin Film Thickness' in bs.inputs:bs.inputs['Thin Film Thickness'].default_value=0.
    if key in ('light-a','light-b'):
        # Same specimen and same camera and exposure. Change the polar angle,
        # not the light distance, power, spectrum or viewing footprint.
        from math import sin,cos,radians
        aim=(.0005,.202,.005);pos=(.001,.193,.198);size=.058
        az=radians(-38.);omega=radians(14 if key=='light-a' else 62)
        lamp=None
        for obj in sc.objects:
            if obj.type=='LIGHT':
                if lamp is None:lamp=obj
                else:obj.hide_render=True
        lamp.location=(aim[0]+.185*sin(omega)*cos(az),aim[1]+.185*sin(omega)*sin(az),aim[2]+.185*cos(omega))
        orient(lamp,aim);lamp.data.shape='DISK';lamp.data.size=.099;lamp.data.energy=1.9;lamp.data.color=(1,1,1)
        sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.062,.062,.062,1.)
    elif key in ('eye','grazing','straight'):
        aim=(.0005,.202,.005);pos={'eye':(.010,.144,.170),'straight':(.001,.20,.244),'grazing':(.093,.124,.080)}[key];size=.070
    elif key=='reverse':
        # Invert just the feather about a horizontal axis through its centre for the reverse plate.
        from mathutils import Matrix
        for ob in sc.objects:
            if ob.type=='MESH' and ob.name.startswith(('Individually','Barb axes','Rachis')):
                ob.matrix_world=Matrix.Translation((0,.250,.014))@Matrix.Rotation(pi,4,'X')@ob.matrix_world
        aim=(0.,.125,.008);pos=(.014,.055,.29);size=.261
    elif key=='root':aim=(.001,.105,.006);pos=(.035,.052,.108);size=.064
    elif key=='macro':aim=(.010,.202,.005);pos=(.024,.177,.118);size=.020
    else:aim=(0,.126,.006);pos=(.019,.055,.331);size=.263
    cam.location=pos;orient(cam,aim);cam.data.type='ORTHO';cam.data.ortho_scale=size;cam.data.clip_start=.001
    # Vertical specimen on portrait plates; optical studies retain horizontal 4:3.
    sc.render.resolution_x=int(w)*(3 if key in ('front','reverse') else 4)//4
    sc.render.resolution_y=int(w)*(4 if key in ('front','reverse') else 3)//4
    sc.cycles.samples=int(spp)
def main(tag,mode,view,w='960',spp='40'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view=='roots':return junctions(out,sc,mode)
    camera(sc,view,w,spp);dst=out/f'{mode}-{view}-{w}.png'
    if dst.exists():raise FileExistsError(dst)
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
