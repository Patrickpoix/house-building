"""H403 Kinu: original desk eraser with a true sliding, die-relieved folded paper sleeve.

References for scale and sliding sleeve / end relief only:
 https://www.staedtler.com/intl/en/products/pencils-and-accessories/erasers/mars-plastic-526-50-eraser-in-premium-quality-526-50/
 https://tombow.com/en/products/mono_smart/
No reproduced brand, source geometry or photos. All printed mark graphics procedural.
Geometry only: actual erasing, friction, adhesives, and composition not measured.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use [width] [spp]
"""
import json, math, re, sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]

import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio
from worsted import plain

ASSET="H403"
BLOCK="01 Warm porcelain eraser refill"
WRAP="02 One-piece fold-lap printed paper sleeve"
MN={BLOCK:"Porcelain-white clean eraser compound", WRAP:"Oat and moss printed uncoated sleeve"
}
A,B,R=11.60,5.60,1.30
ZC=6.7
GAP=.178
THICK=.342
LAP=.448
START=-math.pi/2+.12
NS=192


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def direction(t):
    return np.array((math.cos(t),math.sin(t)))


def yz(angle,a=A,b=B,r=R):
    c,d=direction(angle)
    v,w=max(abs(c),1e-14),max(abs(d),1e-14)
    t=min(a/v,b/w)
    if not ((v*t<=a-r+1e-12) or (w*t<=b-r+1e-12)):
        h=(a-r)*v+(b-r)*w
        t=h+math.sqrt(max(0.,h*h+r*r-(a-r)**2-(b-r)**2))
    return t*c,t*d


def mouth(t):
    c,s=direction(t)
    # Broad shallow thumb scallop on top; gentler repeat around the die-cut corners.
    top=max(s,0.)**6
    corners=(2.*abs(c*s))**6
    return -17.75+3.65*top+.39*corners,19.15-1.32*top-.28*corners


def wrap_rows():
    out=[]
    for t in np.linspace(0.,math.tau+.34,NS+1):
        a=START+t
        x0,x1=mouth(a)
        # Rise before crossing the first turn; before/after remain one folded sheet.
        rise=LAP*ease((t-(math.tau-.48))/.45)
        row=[]
        for ext in (0.,THICK):
            d=GAP+rise+ext
            y,z=yz(a,A+d,B+d,R+d)
            row.extend([(x0,y,z+ZC),(x1,y,z+ZC)])
        out.append(row)
    return np.array(out)


def core_rows():
    # True soft molded edges at both ends, without an abrupt planar seam or stray emboss.
    p=[(-25.70,.90),(-25.63,.69),(-25.48,.48),(-25.24,.27),(-24.91,.12),
       (-24.50,.041),(-23.95,0.),(23.95,0.),(24.48,.041),(24.90,.12),
       (25.23,.268),(25.47,.48),(25.63,.69),(25.70,.90)]
    return np.array([[(x,*yz(t,A-q,B-q,max(.34,R-q))) for t in np.linspace(START,START+math.tau,NS,endpoint=False)]
                     for x,q in p])


def mesh_obj(name,points,faces,uvs,mat):
    m=bpy.data.meshes.new(name)
    m.from_pydata((np.asarray(points)*.001).tolist(),[],faces)
    if m.validate():
        raise ValueError("Invalid constructed faces "+name)
    ob=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(ob)
    m.materials.clear();m.materials.append(mat)
    layer=m.uv_layers.new(name="Development UV")
    layer.data.foreach_set("uv",np.asarray(uvs,np.float32).ravel())
    for f in m.polygons:
        f.material_index=0
        f.use_smooth=len(f.vertices)==4
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    b.to_mesh(m);b.free()
    m.update()
    return ob


def core(mat,z_floor):
    rows=core_rows()
    rows[:,:,2]+=ZC-z_floor
    faces=[tuple(reversed(range(NS)))];uv=[(.5+rows[0,i,1]/57.,.5+rows[0,i,2]/57.) for i in reversed(range(NS))]
    for j in range(len(rows)-1):
        u0=.5+rows[j,0,0]/57.;u1=.5+rows[j+1,0,0]/57.
        for k in range(NS):
            h=(k+1)%NS
            faces.append((j*NS+k,j*NS+h,(j+1)*NS+h,(j+1)*NS+k))
            uv.extend(((u0,k/NS),(u0,(k+1)/NS),(u1,(k+1)/NS),(u1,k/NS)))
    faces.append(tuple((len(rows)-1)*NS+i for i in range(NS)))
    uv.extend((.5+rows[-1,i,1]/57.,.5+rows[-1,i,2]/57.) for i in range(NS))
    return mesh_obj(BLOCK,rows.reshape(-1,3),faces,uv,mat)


def wrap(mat,rows,z_floor):
    rr=rows.copy();rr[:,:,2]-=z_floor
    a=rr[:,2,1:]
    v=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    v/=v[-1]
    faces=[];uv=[]
    for j in range(len(rr)-1):
        k=4*j; h=k+4
        local=[(k,k+1,h+1,h),(k+2,h+2,h+3,k+3),
               (k,h,h+2,k+2),(k+1,k+3,h+3,h+1)]
        for face in local:
            faces.append(face)
            for ind in face:
                pos=rr[ind//4,ind%4]
                # Inside unprinted; paper edge fibers share the plain section.
                inside=face is local[0]
                edge=face is local[2] or face is local[3]
                if edge:
                    uv.append((.25+.026*(ind%4>=2),.012+.065*float(v[ind//4])))
                else:
                    uv.append((.5+pos[0]/43.,.012+.065*float(v[ind//4]) if inside else float(v[ind//4])))
    for j in (0,len(rr)-1):
        faces.append(tuple(4*j+p for p in (0,2,3,1)))
        uv.extend(((.08,.05),(.09,.05),(.09,.06),(.08,.06)))
    return mesh_obj(WRAP,rr.reshape(-1,3),faces,uv,mat)


def finish(out):
    rng=np.random.default_rng(403721);n=2048;a=(np.arange(n,dtype=np.float32)+.5)/n
    u=a[None,:];v=a[:,None]
    micro=lattice(rng,581);body=lattice(rng,44)
    gel=material(out,MN[BLOCK],(1+.010*body+.006*micro)[...,None]*np.array([.837,.789,.703]),
                 .675+.021*body+.026*micro,.0022*body+.0032*micro,57.)
    g=gel.node_tree.nodes.get("Principled BSDF")
    g.inputs["Subsurface Weight"].default_value=.055
    g.inputs["Subsurface Scale"].default_value=.00065
    # Main print panel has two calm cut-paper bands, a thin rain-line and treatment dots.
    fiber=lattice(rng,602);fine=lattice(rng,223);shade=lattice(rng,31)
    painted=ease((v-.17)/.034)*ease((.83-v)/.034)*ease((.52-u+.096*np.cos(math.tau*(v-.30)))/.014)
    soft=ease((v-.17)/.034)*ease((.83-v)/.034)*ease((u-.53)/.015)*ease((.60-u)/.014)
    halo=np.exp(-((np.sqrt((u-.72)**2+(v-.445)**2)-.055)/.0048)**2)
    marks=np.zeros((n,n),dtype=np.float32)
    for i in range(3):
        marks=np.maximum(marks,np.exp(-(((u-(.69+.03*i))/.005)**2+((v-.542)/.006)**2))*0.84)
    mix=np.clip(halo*.67+marks,0,1)
    paper=np.array([.775,.701,.578],dtype=np.float32)
    moss=np.array([.454,.512,.410],dtype=np.float32)
    sand=np.array([.684,.529,.405],dtype=np.float32)
    base=paper+(moss-paper)*painted[...,None]+(sand-paper)*soft[...,None]
    base=(1.-mix[...,None])*base+mix[...,None]*np.array([.410,.459,.371],dtype=np.float32)
    case=material(out,MN[WRAP],base*(1.+.027*shade+.036*fiber+.014*fine)[...,None],
                  .78+.030*fine+.030*fiber-.054*painted,.009*fiber+.005*fine+.004*shade,69.)
    return gel,case


def path_for(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from house-building as cwd")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def material_check(ob):
    slots=[s.material for s in ob.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=MN[ob.name] or \
       {p.material_index for p in ob.data.polygons}!={0} or not ob.data.uv_layers:
        raise ValueError("Material binding or UV missing "+ob.name)


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    g,p=finish(out);rows=wrap_rows();floor=float(np.min(rows[:,:,2]))
    for ob in (core(g,floor),wrap(p,rows,floor)):
        material_check(ob)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=True)


def check_mesh(ob,mode):
    material_check(ob)
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    raw=sum(not e.is_manifold for e in b.edges)
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    bad=sum(not e.is_manifold for e in b.edges);tiny=sum(f.calc_area()<1e-14 for f in b.faces)
    vol=b.calc_volume(signed=True)
    seen=set();parts=0
    for f in b.faces:
        if f in seen:
            continue
        seen.add(f);todo=[f];parts+=1
        while todo:
            for e in todo.pop().edges:
                for q in e.link_faces:
                    if q not in seen:
                        seen.add(q);todo.append(q)
    xyz=np.array([tuple(v.co) for v in b.verts])*1000
    tree=BVHTree.FromBMesh(b);b.free()
    if bad or tiny or parts!=1 or vol<=0:
        raise ValueError("Broken closed mesh "+str((ob.name,bad,tiny,parts,vol)))
    return tree,dict(raw_open=raw,open=bad,tiny=tiny,parts=parts,material=MN[ob.name],
                    dims_mm=list(xyz.max(0)-xyz.min(0)),bottom_mm=float(xyz[:,2].min()))


def ray(tree,xyz,d=(1.,0.,0.),length=.11):
    return tree.ray_cast(Vector(xyz),Vector(d),length)[0]


def crossings(tree,xyz,d,L=.026,with_normals=False):
    o=Vector(xyz);v=Vector(d);hits=[]
    for _ in range(10):
        pt,normal,_,_=tree.ray_cast(o,v,L)
        if pt is None:
            return hits
        m=(pt-o).length
        dist=(pt-Vector(xyz)).dot(v)*1000.
        hits.append((dist,abs(normal.dot(v))) if with_normals else dist)
        o=pt+v*.000002
        L-=m+.000002
    raise ValueError("Excess crossings")


def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(obs)!=set(MN):
        raise ValueError("Wrong deliverable object set")
    eraser, a=check_mesh(obs[BLOCK],mode); paper,b=check_mesh(obs[WRAP],mode)
    if not all(abs(s-t)<.045 for s,t in zip(a["dims_mm"],(51.4,23.2,11.2))) or abs(b["bottom_mm"])>.006:
        raise ValueError("Scale or grounding error")
    z=ZC-float(np.min(wrap_rows()[:,:,2]))
    gaps=[]; thickness=[]; flat_thickness=[]; double_lap=[]
    for x in (-11.,-7.,-1.,4.,11.):
        for deg in range(0,360,4):
            t=START+math.radians(deg)+.005
            c,s=direction(t);O=(x*.001,0.,z*.001);d=(0,c,s)
            h=crossings(eraser,O,d)
            w=crossings(paper,O,d,with_normals=True)
            if len(h)!=1 or len(w) not in (2,4):
                raise ValueError(f"Expected open-bore and one sheet or a folded lap at {x,deg,h,w}")
            gaps.append(w[0][0]-h[0])
            # Radial travel broadens apparent thickness at rounded corners; use
            # local face-normal projection to evaluate the physical paper thickness.
            thickness.append((w[1][0]-w[0][0])*(w[0][1]+w[1][1])*.5)
            if deg in (72,88,176):
                flat_thickness.append(thickness[-1])
            if len(w)==4:
                double_lap.append(w[2][0]-w[1][0])
                thickness.append((w[3][0]-w[2][0])*(w[2][1]+w[3][1])*.5)
    if len(flat_thickness)!=15 or any(abs(d-THICK)>.015 for d in flat_thickness):
        raise ValueError("Paper stock thickness correct on flat faces required: "+str(flat_thickness))
    if min(gaps)<.115 or max(gaps)>.705 or min(thickness)<.285 or max(thickness)>.427:
        raise ValueError("Bad sleeve/refill geometric fit: "+str((min(gaps),max(gaps),min(thickness),max(thickness))))
    if len(double_lap)<20 or min(double_lap)<.026:
        raise ValueError("Lap must be present with no overlapping paper: "+str(double_lap[:10]))
    if len(eraser.overlap(paper)):
        raise ValueError("Eraser intersects sleeve in saved pose")
    obj=obs[BLOCK]
    loc=obj.location.copy()
    shifts=[]
    # Check actual triangle meshes in a set of translated use poses without saving.
    for k in range(-10,11,2):
        obj.location.x=loc.x+k*.001;bpy.context.view_layer.update()
        tree,_=check_mesh(obj,mode)
        if tree.overlap(paper):
            raise ValueError("Blocked slide at %g mm"%k)
        shifts.append(k)
    obj.location=loc;bpy.context.view_layer.update()
    # Open empty corner channel is continuous along X through both real sleeve mouths.
    clear=0
    for y in (-8.,-4.,0.,4.,8.):
        for dz in (-3.,0.,3.):
            for sign in (-1,1):
                clear+=ray(paper,(-sign*.038,y*.001,(z+dz)*.001),(sign,0,0)) is None
    if clear!=30:
        raise ValueError("Paper sleeve has an obstructed long-axis opening")
    receipt=dict(status="passed",mode=mode,parts=[a,b],bay_probes=len(gaps),gap_mm=[min(gaps),max(gaps)],
                 paper_thickness_projected_normal_mm=[min(thickness),max(thickness)],flat_stock_thickness_probes=len(flat_thickness),lap_probes=len(double_lap),
                 lap_air_mm=[min(double_lap),max(double_lap)],safe_sampled_axial_offsets_mm=shifts,
                 open_axial_paths=clear,limitation="Geometric clearance only; no physical erasing or gripping trial")
    with (out/("h403-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(receipt,fp,indent=2)
    print(json.dumps(receipt),flush=True)


def render(out,mode,view,w="1920",spp="64"):
    cameras={"hero":((-.080,-.090,.077),(0,0,.0048),.075),
             "detail":((-.047,-.039,.056),(-.014,-.002,.006),.043),
             "use":((-.065,-.083,.112),(-.004,0,.0047),.092)}
    p,t,s=cameras[view]
    dest=out/(mode+"-"+view+"-"+w+".png")
    if dest.exists():raise FileExistsError(dest)
    sc=load(out,ASSET,mode)
    cam=studio(sc);cam.location=p;orient(cam,t)
    if view=="use":
        # Clear, supported comparison pose on matte paper. The interrupted line
        # is staging, not a measured erasing test; no prop is saved into the asset.
        ob=next(o for o in sc.objects if o.name==BLOCK)
        ob.location.x-=.008
        for ob in (o for o in sc.objects if o.name in MN):
            ob.location.z+=.000085
        bpy.ops.mesh.primitive_plane_add(size=.13,location=(0,.013,.000085))
        sheet=bpy.context.object
        sheet.name="Photo-only cotton paper"
        sheet.data.materials.append(plain("Photo-only cotton paper",(.752,.711,.649),.82))
        ghost=plain("Photo-only graphite rule",(.350,.326,.289),.86)
        for lo,hi in ((-.036,-.018),(.006,.035)):
            cv=bpy.data.curves.new("Photo-only interrupted graphite",type="CURVE")
            cv.dimensions="3D";cv.bevel_depth=.000033;cv.bevel_resolution=2
            spline=cv.splines.new("POLY");spline.points.add(11)
            for i,linept in enumerate(spline.points):
                f=i/11.;x=lo+(hi-lo)*f
                linept.co=(x,-.0157+.00023*math.sin(x*85),.000109,1.)
            mark=bpy.data.objects.new("Photo-only graphite trace",cv)
            sc.collection.objects.link(mark);mark.data.materials.append(ghost)
    cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.00045
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)


def main(rev,action,*args):
    out=path_for(rev)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Expected build, audit blend|glb, or render blend|glb hero|detail|use [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
