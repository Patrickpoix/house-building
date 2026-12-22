"""H328 denture soaking box with latch, hinge, and lift-out perforated basket.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view detail
-- render r01 --project <project> --format glb --view lifted

A bathroom scene asset, not a clinical or real physical product. No fluid,
hygiene, leakage, cleaning, interoperability or treatment claims.
"""
import argparse
import json
from math import cos,pi,sin,sqrt
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H328"
COLS,ROWS=11,8
AY=.0461
AZ=.056
MX=.0388
MY=.0304
N=112
M={}

def rr(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
            ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
            for j in range(28) for t in ((i+j/27)*pi/2,)]

def loft(rings,closed=False):
    v=sum(rings,[]);n=len(rings[0]);f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not closed:f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def box(x,y,z,a,b,h,r,axis="z"):
    k=min(.22*h,.37*r)
    if axis=="z":
        return loft([[(x+u,y+v,Z) for u,v in rr(a/2-q,b/2-q,r-q)]
                   for Z,q in ((z-h/2,k),(z-h/2+k,0.),(z+h/2-k,0.),(z+h/2,k))])
    return loft([[(x+u,Y,z+v) for u,v in rr(a/2-q,b/2-q,r-q)]
                  for Y,q in ((y-h/2,k),(y-h/2+k,0.),(y+h/2-k,0.),(y+h/2,k))])

def shell():
    p=[
        (.044,.0337,.016,.000),(.048,.0370,.0175,.0018),
        (.050,.0391,.0180,.0050),(.0520,.0413,.0191,.013),
        (.0544,.0426,.0200,.023),(.0564,.0444,.0212,.038),
        (.0573,.0450,.0215,.048),(.0576,.0452,.0218,.0536),
        (.0561,.0441,.0215,.055),(.0542,.0421,.0202,.055),
        (.0535,.0418,.0200,.0527),(.0535,.0417,.0199,.0499),
        (.0503,.03875,.0181,.0481),(.0497,.0383,.0179,.0450),
        (.0491,.0380,.0177,.037),(.0482,.0374,.0175,.023),
        (.0469,.0361,.0167,.014),(.0440,.0344,.0159,.009),
        (.041,.0319,.0149,.0066)]
    return loft([[(x,y,z) for x,y in rr(a,b,r)] for a,b,r,z in p])

def lid():
    p=[(.0441,.0327,.016,.0667),(.0510,.0386,.018,.0661),
       (.056,.0439,.0202,.0642),(.0582,.0451,.0210,.0613),
       (.0586,.0452,.0211,.0576),(.0576,.0444,.0210,.0556),
       (.0555,.0427,.0198,.0556),(.0555,.0424,.0197,.0577),
       (.0546,.0417,.0193,.0608),(.0513,.0374,.0177,.0623),
       (.044,.032,.016,.0639)]
    return loft([[(x,y,z) for x,y in rr(a,b,r)] for a,b,r,z in p])

def xp(v,a,b,r):
    y=b*v;k=max(0.,abs(y)-b+r)
    return a-r+sqrt(max(0.,r*r-k*k))

def XY(u,v,a,b,r):
    return u*xp(v,a,b,r),v*b

def ports():
    for j in range(ROWS):
        Y=-1+(j+.5)*2/ROWS
        for i in range(COLS):
            if j in (0,ROWS-1) and i in (0,COLS-1):continue
            U=-1+(i+.5)*2/COLS
            yield XY(U,Y,MX,MY,.0130)

def drainer():
    # The 84 holes are created through a continuous panel, not cut by
    # material transparency. Both panel skins join the upper rim.
    V=[];F=[];idx={}
    def point(u,v,a,b,r,z,tab=.0):
        x,y=XY(u,v,a,b,r)
        x+=tab*np.sign(u)*abs(u)**12*max(0.,1.-abs(v)/.37)**2
        k=round(x,10),round(y,10),z
        if k not in idx:idx[k]=len(V);V.append((x,y,z))
        return idx[k]
    for j in range(ROWS):
        V0=-1+2*j/ROWS;V1=-1+2*(j+1)/ROWS;Y=(V0+V1)/2
        for i in range(COLS):
            U0=-1+2*i/COLS;U1=-1+2*(i+1)/COLS;X=(U0+U1)/2
            Q=((U0,V0),(U1,V0),(U1,V1),(U0,V1));B=[]
            for a,b in zip(Q,Q[1:]+Q[:1]):
                for c in range(3):
                    s=c/3;B.append((a[0]*(1-s)+b[0]*s,a[1]*(1-s)+b[1]*s))
            lower=[point(u,v,MX,MY,.013,.0147) for u,v in B]
            upper=[point(u,v,MX,MY,.013,.01675) for u,v in B]
            if j in (0,ROWS-1) and i in (0,COLS-1):
                ca=point(X,Y,MX,MY,.013,.0147);cb=point(X,Y,MX,MY,.013,.01675)
                for k in range(12):
                    l=(k+1)%12;F.extend(((ca,lower[k],lower[l]),(cb,upper[l],upper[k])))
            else:
                rings=[]
                for z,scale in ((.0147,1.),(.01503,.83),(.01642,.83),(.01675,1.)):
                    H=[]
                    for u,v in B:
                        a=(u-X)*COLS;b=(v-Y)*ROWS;w=sqrt(a*a+b*b)
                        H.append(point(X+.47*a/COLS/w*scale,Y+.48*b/ROWS/w*scale,MX,MY,.013,z))
                    rings.append(H)
                for k in range(12):
                    l=(k+1)%12
                    F.extend(((lower[k],lower[l],rings[0][l],rings[0][k]),
                              (upper[l],upper[k],rings[-1][k],rings[-1][l])))
                    for a,b in zip(rings,rings[1:]):F.append((a[k],a[l],b[l],b[k]))
    rim=[(-1+2*j/(COLS*3),-1.) for j in range(COLS*3)]
    rim+=[(1.,-1+2*j/(ROWS*3)) for j in range(ROWS*3)]
    rim+=[(1-2*j/(COLS*3),1.) for j in range(COLS*3)]
    rim+=[(-1.,1-2*j/(ROWS*3)) for j in range(ROWS*3)]
    p=[(MX,MY,.013,.0147,0.),(.0400,.0317,.0137,.0194,0.),
       (.0422,.0334,.0146,.029,0.),(.0443,.0349,.0158,.039,0.),
       (.0460,.0360,.0170,.0466,0.),(.0481,.0377,.0180,.0485,0.),
       (.0503,.0395,.0182,.0494,.00110),(.0510,.0400,.01875,.0513,.00145),
       (.0501,.0394,.0184,.0524,.00130),(.0455,.0352,.0166,.0524,0.),
       (.0440,.03455,.0157,.0505,0.),(.0439,.0341,.0156,.0462,0.),
       (.0429,.0330,.0147,.039,0.),(.0410,.0318,.0139,.029,0.),
       (.0391,.03075,.01315,.0195,0.),(MX,MY,.013,.01675,0.)]
    W=[[point(u,v,a,b,r,z,t) for u,v in rim] for a,b,r,z,t in p]
    for A,B in zip(W,W[1:]):
        for k in range(len(A)):
            j=(k+1)%len(A);F.append((A[k],A[j],B[j],B[k]))
    return V,F

def eye():
    x=0.;z=.05485
    E=[[(x+u,y,z+v) for u,v in rr(a,b,r)] for a,b,r,y in (
        (.0159,.00435,.0025,.0347),(.0168,.0048,.0029,.0355),
        (.0168,.0048,.0029,.0389),(.0159,.00435,.0025,.0397),
        (.0111,.0022,.00135,.0397),(.0106,.00185,.0011,.0391),
        (.0106,.00185,.0011,.0353),(.0111,.0022,.00135,.0347))]
    return loft(E,True)

def circ(s,closed=False,n=N):
    return loft([[(x,AY+r*cos(t),AZ+r*sin(t)) for j in range(n) for t in (2*pi*j/n,)]
                 for x,r in s],closed)

def latch():
    p=[(-.0443,.0617),(-.048,.0617),(-.0502,.0600),(-.051,.0570),(-.0513,.051),
       (-.0508,.0470),(-.0495,.0452),(-.0464,.0449),(-.04565,.04525),
       (-.0460,.04552),(-.0475,.04585),(-.0485,.0473),(-.0487,.0504),
       (-.0482,.0542),(-.0472,.0571),(-.0443,.0595)]
    path=[]
    for j,b in enumerate(p):
        a,c=p[j-1],p[(j+1)%len(p)]
        path.extend(tuple(b[k]+.19*((1-t)**2*(a[k]-b[k])+t*t*(c[k]-b[k]))
                          for k in range(2)) for t in np.linspace(0,1,6))
    return loft([[(u*(.0118+.0014*max(0.,(z-.048)/.014)),y-.00042,
                    z+.00036*u*u) for y,z in path] for u in np.linspace(-1,1,23)])

def parts():
    jaw=lambda a,b:circ(((a,.00199),(a,.0031),(a+.0006,.00415),
                       (b-.0006,.00415),(b,.0033),(b,.00199)),True)
    return [
       ("H328 warm oat continuous denture bath hollow bowl",shell(),"body"),
       ("H328 eucalyptus hinged molded cover",lid(),"sage"),
       ("H328 terracotta perforated lift-out rinse basket",drainer(),"basket"),
       ("H328 basket rounded lifting eye",eye(),"basket"),
       ("H328 hinge base barrel left",jaw(-.040,-.013),"sage"),
       ("H328 hinge base barrel right",jaw(.013,.040),"sage"),
       ("H328 hinge cover center barrel",jaw(-.0121,.0121),"sage"),
       ("H328 warm alloy rear hinge axial pin",circ(((-.0413,.00165),(-.0408,.00186),
                       (.0408,.00186),(.0413,.00165))),"metal"),
       ("H328 covered front release latch main",latch(),"sage"),
       ("H328 shallow front latch receiver",box(0.,-.0444,.0477,.0204,.0034,.0051,.0013,"y"),"rubber"),
    ]

def materials(out):
    for k,n,c,r,m in (
      ("body","H328 warm flecked oat cast base",(.580,.500,.397),.54,.04),
      ("sage","H328 matte field-sage cover",(.183,.268,.208),.49,.06),
      ("basket","H328 soft terracotta draining insert",(.420,.227,.159),.56,.03),
      ("metal","H328 warm satin pin",(.410,.344,.244),.41,.68),
      ("rubber","H328 deep dry olive closure details",(.105,.129,.098),.65,.04)):
        q=bpy.data.materials.new(n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.30;M[k]=q
    T=out/"textures";T.mkdir()
    U=np.linspace(0,1,2048,dtype=np.float32)[None,:];V=U.T
    a=.54+.035*np.sin(2*pi*(307*U+183*V))*np.sin(2*pi*(201*U-441*V))+.016*np.sin(2*pi*(513*U+192*V))
    b=.49+.038*np.sin(2*pi*(192*U+381*V))*np.sin(2*pi*(423*U-213*V))
    for k,n,v in (("body","H328 satin oat mold roughness",a),("sage","H328 handmade-soft molded powder",b)):
        im=image_from_values(n,v,T/(k+".png"),"Non-Color")
        nt=M[k].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[k])
    uv=d.uv_layers.new(name="Molded basin grain")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.140+.48*y*p.normal.x,.51+y/.105+.96*z*p.normal.y)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def open_pose(deg):
    T=Matrix.Translation((0.,AY,AZ))
    return T @ Matrix.Rotation(-deg*pi/180,4,"X") @ T.inverted()

def lid_part(o):
    return any(t in o.name for t in ("hinged molded cover","cover center barrel","release latch main"))

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*g) for g in parts()]
    o[0]["reference"]="ITS Dental Care and Pearlie White official images document covered denture bath and basket. Original oat/eucalyptus/terracotta form, cassette, drainage apertures, finger lifting eye and closure."
    o[0]["scope"]="Static representation; no treatment, hygiene, chemical, safety, pressure, or leakage seal claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H328 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    d={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(d)!=10:raise ValueError(f"unexpected component count {len(d)}")
    return sc,d

def tree(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"invalid manifold component {name}")
        nv+=len(bm.verts);bm.free()
    pt=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dims=np.ptp(pt,axis=0)*1e3
    if not (115<dims[0]<120 and 94<dims[1]<103 and 65<dims[2]<68):
        raise ValueError(f"assembled footprint mismatch {dims}")
    get=lambda s:next(o for k,o in obs.items() if s in k)
    base=get("continuous denture bath");C=tree(base)
    tray=get("perforated lift-out");D=tree(tray)
    eye0=get("lifting eye");E=tree(eye0)
    lid0=get("hinged molded");Q=tree(lid0)
    if any(Q.overlap(t) for t in (C,D,E)) or C.overlap(D):
        raise ValueError("actual closed lid, basket or body envelopes cross")
    holes=[]
    for x,y in ports():
        if D.ray_cast((x,y,.028),(0,0,-1),.019)[0] is not None:
            raise ValueError(f"basket perforation obstructed {x,y}")
        floor=C.ray_cast((x,y,.028),(0,0,-1),.031)[0]
        if floor is None or not .0064<floor.z<.0075:
            raise ValueError(f"bath no longer has intact lower wall {x,y,floor}")
        holes.append((x,y))
    contacts=[]
    for a in np.linspace(0,2*pi,12,endpoint=False):
        d=(cos(a),sin(a),0.);z=.0508
        start=(.083*d[0],.083*d[1],z)
        tx=D.ray_cast(start,(-d[0],-d[1],0.),.083)[0]
        if tx is None:raise ValueError("basket flange missing")
        v=C.ray_cast((0.,0.,z),d,.083)[0]
        if v is None:raise ValueError("bath wall shoulder missing")
        gap=(v.x-tx.x)*d[0]+(v.y-tx.y)*d[1]
        if not .001<gap<.013:raise ValueError(f"basket-to-case inward clearance invalid {a,gap}")
        contacts.append(gap)
    handled=0
    for x in (-.0075,-.0037,0.,.0037,.0075):
        if E.ray_cast((x,.030,.05485),(0.,1.,0.),.016)[0] is not None:
            raise ValueError("actual rinse basket lifting eye is blocked")
        handled+=1
    lever=get("release latch");R0=tree(lever);stop=tree(get("latch receiver"))
    if R0.overlap(C) or R0.overlap(stop):raise ValueError("closed latch has solid interpenetration")
    latch_gaps=[]
    for x in (-.006,-.003,0.,.003,.006):
        rec=stop.ray_cast((x,-.04625,.043),(0,0,1),.008)[0]
        lever_tip=R0.ray_cast((x,-.04625,.046),(0,0,-1),.006)[0]
        if rec is None or lever_tip is None or not .00022<rec.z-lever_tip.z<.00145:
            raise ValueError("latch real under-tab clearance not present")
        latch_gaps.append(rec.z-lever_tip.z)
    sweep=0
    for deg in (32.,44.,55.,67.,78.,91.,102.,111.):
        R=tree(lid0,open_pose(deg) @ lid0.matrix_world)
        RR=tree(lever,open_pose(deg) @ lever.matrix_world)
        if any(R.overlap(t) for t in (C,E,D)) or any(RR.overlap(t) for t in (C,stop)):
            raise ValueError(f"lid cover crosses product interior at open display position {deg}")
        sweep+=1
    pin_rays=0
    for x,tag in ((-.041,"base barrel left"),(-.0125,"cover center barrel"),(.0124,"base barrel right")):
        F=tree(get(tag))
        for d in (-.00165,0.,.00165):
            if F.ray_cast((x,AY,AZ+d),(1.,0.,0.),.028)[0] is not None:
                raise ValueError("actual open hinge barrel bore blocked")
            pin_rays+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,typ=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            g=json.loads(f.read(n0))
        if len(g.get("images",[]))!=2 or any("bufferView" not in i for i in g["images"]):
            raise ValueError("packed mold roughness does not travel")
    return dict(format=fmt,dimensions_mm=dims.round(3).tolist(),closed_parts=len(obs),welded_vertices=nv,
      genuinely_open_under_basket_holes=len(holes),whole_closed_bath_floor_rays=len(holes),
      actual_partitioned_rim_checks=len(contacts),least_measured_rim_probe_clearance_mm=round(min(contacts)*1e3,3),
      actual_lifting_eye_rays=handled,open_hinge_positions_without_crossing=sweep,
      actual_latch_underside_checks=len(latch_gaps),minimum_latch_free_mm=round(min(latch_gaps)*1e3,4),
      true_clear_pin_bore_rays=pin_rays,no_cleaning_seal_or_denture_fit_claim=True)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.131,.101,.078,1.)
    for o in obs.values():
        if lid_part(o):
            a=52. if view=="hero" else (86. if view=="detail" else 103.)
            o.matrix_world=open_pose(a) @ o.matrix_world
        if view=="lifted" and "basket" in o.name:
            o.matrix_world=Matrix.Translation((.118,-.013,-.0147))@o.matrix_world
    s=sc.view_settings;s.view_transform="AgX";s.look="None";s.exposure=-1.31
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.235,.211,.194,1.)
    bg.inputs["Strength"].default_value=.17
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.162,-.177,.225);o.data.energy=15.8;o.data.size=.145;o.data.size_y=.073
        elif o.location.y>0:
            o.location=(.146,.158,.198);o.data.energy=9.4;o.data.size=.167;o.data.size_y=.044
        else:
            o.location=(.147,-.147,.123);o.data.energy=2.2;o.data.size=.119;o.data.size_y=.081
        orient(o,(.026 if view=="lifted" else .003,-.009,.053))
    opts={
      "hero":((.148,-.205,.189),(.000,.009,.064),.202),
      "detail":((.100,-.133,.162),(.003,-.003,.066),.149),
      "lifted":((.154,-.199,.204),(.051,.005,.062),.299),
    }
    a,b,s=opts[view];cam.location=a;orient(cam,b)
    cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","detail","lifted"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=64)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve();out=p/"assets"/"Studio"/ID/a.revision
    if not (p/"DOT_TASK.md").is_file() or not out.parent.parent.is_dir():raise ValueError("pass actual project")
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
