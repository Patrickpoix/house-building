"""H309 cantilever tailoring sleeve board, tabletop asset.

Build: -- build r01 --project <actual root>
Render: -- render r01 --project <root> --view hero|seam|use [--format glb]
The temporary tubular test swatch never enters the exported asset. This is
geometry, not a real load, heat or pressure endorsement.
"""
import argparse
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H309"
N=200
LEN=.496
M={}

def pbr(key,name,rgb,rough,metal=0.):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1.)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metal
    p.inputs["IOR"].default_value=1.46
    M[key]=m
    return p

def mats(out):
    for args in [
        ("ash","H309 warm pale ash grain",(.457,.307,.170),.48),
        ("cotton","H309 oat plain-weave cotton cover",(.64,.507,.345),.78),
        ("apron","H309 warm shadowed binding",(.318,.226,.143),.76),
        ("pipe","H309 woven pale ivory seam cord",(.74,.637,.463),.81),
        ("steel","H309 matte umber powder-coated bracket",(.145,.106,.078),.42,.44),
        ("brass","H309 muted champagne fasteners",(.48,.381,.267),.37,.71),
        ("foot","H309 aged-free matte slate silicone",(.075,.087,.082),.68),
    ]:pbr(*args)
    td=out/"textures";td.mkdir()
    p=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    q=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    warp=p+.021*np.sin(2*pi*(1.13*q+.4*p))+.007*np.sin(2*pi*(3.2*q-.14*p))
    r=np.cos(2*pi*(warp*8.+np.sin(q*12)*.09))
    grain=.041*r+.021*np.sin(2*pi*(warp*106.2+.3*q))+.012*np.cos(2*pi*(warp*190.1-.53*q))
    ash=np.clip(np.array([.458,.315,.180],dtype=np.float32)[None,None,:]+grain[:,:,None]
                *np.array([.81,.69,.47],dtype=np.float32),0,1)
    def tex(key,file,label,arr,cs,dest):
        m=M[key];nt=m.node_tree;node=nt.nodes.new("ShaderNodeTexImage")
        node.image=image_from_values(label,arr,td/file,cs)
        pnode=nt.nodes["Principled BSDF"]
        if dest=="Normal":
            nm=nt.nodes.new("ShaderNodeNormalMap");nm.inputs["Strength"].default_value=.65
            nt.links.new(node.outputs["Color"],nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"],pnode.inputs["Normal"])
        else:
            nt.links.new(node.outputs["Color"],pnode.inputs[dest])
    tex("ash","H309_ash_color.png","H309 quarter-cut ash",ash,"sRGB","Base Color")
    # Real-scale asymmetrical plain weave; same relief field for tint, roughness
    # and tangent normal. There is no worn fuzz, printed grid or soil.
    U=p*238.+.12*np.sin((q*26.+p*9.)*2*pi)
    V=q*714.+.09*np.sin((p*22.+q*5.)*2*pi)
    ux=1.-(1.-np.sin(pi*U)**2)**2.6
    vy=1.-(1.-np.sin(pi*V)**2)**2.3
    check=(np.floor(U)+np.floor(V))%2
    rel=np.where(check==0, .69*ux+.31*vy, .36*ux+.64*vy).astype(np.float32)
    shear=.008*np.cos(2*pi*(9.*p+3.*q))+.006*np.cos(2*pi*(11.*p-7.*q))
    lum=.047*(rel-.48)+shear
    cover=np.clip(np.array([.63,.508,.359],dtype=np.float32)[None,None,:]
                  +lum[:,:,None]*np.array([1.,.92,.76],dtype=np.float32),0,1)
    rough=np.clip(.78+.062*(rel-.5)-shear,.71,.87)
    Gx=(np.roll(rel,1,1)-np.roll(rel,-1,1))*.68
    Gy=(np.roll(rel,1,0)-np.roll(rel,-1,0))*.55
    nn=np.stack((Gx,Gy,np.ones_like(rel)),axis=-1)
    nn=.5+.5*nn/np.linalg.norm(nn,axis=2,keepdims=True)
    tex("cotton","H309_cotton_color.png","H309 cover fiber color",cover,"sRGB","Base Color")
    tex("cotton","H309_cotton_roughness.png","H309 cover fiber roughness",rough,"Non-Color","Roughness")
    tex("cotton","H309_cotton_normal.png","H309 cover tangent fiber normal",nn,"Non-Color","Normal")

def mesh(name,v,f,mat,units=(.164,.57),smooth=True):
    vv=np.asarray(v)
    ii=np.array([(q[0],i,j) for q in f for i,j in zip(q[1:-1],q[2:])])
    a,b,c=np.swapaxes(vv[ii],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:
        f=[tuple(reversed(q)) for q in f]
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f);me.update()
    me.materials.append(M[mat]);uv=me.uv_layers.new(name="Lengthwise sheet and seam coordinates")
    for p in me.polygons:
        p.use_smooth=smooth and len(p.vertices)==4
        for k in p.loop_indices:
            x,y,z=me.vertices[me.loops[k].vertex_index].co
            q=(.5+x/units[0],.5+y/units[1])
            if abs(p.normal.z)<.84:
                if abs(p.normal.x)>abs(p.normal.y):q=(q[0]+z*1.04*p.normal.x,q[1])
                else:q=(q[0],q[1]+z*.48*p.normal.y)
            uv.data[k].uv=q
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
    return ob

def loft(name,rr,mat,caps=True,units=(.164,.57),smooth=True):
    n=len(rr[0]);v=sum(rr,[])
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%len(rr))*n+(j+1)%n,((i+1)%len(rr))*n+j)
       for i in range(len(rr)-(1 if caps else 0)) for j in range(n)]
    if caps:
        i=len(v);v.extend(tuple(np.mean(layer,axis=0)) for layer in (rr[0],rr[-1]))
        f.extend((i,(j+1)%n,j) for j in range(n))
        f.extend((i+1,(len(rr)-1)*n+j,(len(rr)-1)*n+(j+1)%n) for j in range(n))
    return mesh(name,v,f,mat,units,smooth)

def tip_taper(y):
    t=np.clip((-y-.041)/.206,0,1)
    return 1.-.20*t*t*(3-2*t)

def board_ring(s,z,pleat=0):
    result=[]
    for a in np.arange(N)*2*pi/N:
        sx,sy=cos(a),sin(a)
        y=(LEN/2)*np.sign(sy)*abs(sy)**.66*s
        x=.057*np.sign(sx)*abs(sx)**.62*s*tip_taper(y)
        ze=z+pleat*np.sin(6*a+.38)*np.sin(17*a+.57)
        result.append((x,float(y),float(ze)))
    return result

def box(name,loc,dim,mat,r=.004):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=loc)
    ob=bpy.context.object;ob.name=name;ob.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(M[mat])
    if r:
        b=ob.modifiers.new("Rounded workbench edges","BEVEL");b.width=r;b.segments=4
        bpy.ops.object.modifier_apply(modifier=b.name)
    return ob

def piping():
    v=[];f=[]
    m=10
    path=board_ring(1.001,.133)
    for i,(x,y,z) in enumerate(path):
        p=np.array(path[(i+1)%N])-np.array(path[(i-1)%N])
        normal=np.array([p[1],-p[0]])/np.linalg.norm(p[:2])
        for a in np.arange(m)*2*pi/m:
            r=.00132
            v.append((x+r*cos(a)*normal[0],y+r*cos(a)*normal[1],z+r*sin(a)))
    for i in range(N):
        for j in range(m):
            f.append((i*m+j,i*m+(j+1)%m,((i+1)%N)*m+(j+1)%m,((i+1)%N)*m+j))
    mesh("Continuous cotton welt seam",v,f,"pipe")

def upper():
    # Wrapping pad has a rolled edge and broad nearly flat top. Separate
    # wood, recessed apron and welt meet in the manufactured order.
    loft("Upper quarter-cut ash sleeve deck",[
        board_ring(.21,.110),board_ring(.90,.110),board_ring(.952,.1105),board_ring(.974,.112),
        board_ring(.988,.1144),board_ring(.989,.1216),board_ring(.980,.1241),
        board_ring(.956,.126),board_ring(.91,.1268),board_ring(.21,.1268)
    ],"ash")
    loft("Bound underside tensioned cotton cuff",[
        board_ring(.932,.1214,.00031),board_ring(.962,.1210,.00043),
        board_ring(.982,.1235,.0004),board_ring(.994,.1274,.00028),
        board_ring(.997,.1313,.00008),board_ring(.980,.1317),
        board_ring(.954,.1303),board_ring(.939,.1270),board_ring(.930,.1239)
    ],"apron",False)
    loft("Oat padded working face",[
        board_ring(.28,.1245),board_ring(.94,.1251),board_ring(.979,.129),
        board_ring(.997,.1324),board_ring(1.,.1351),board_ring(.997,.1377),
        board_ring(.985,.1394),board_ring(.957,.1406),board_ring(.920,.1417),
        board_ring(.876,.1422),board_ring(.78,.1425),board_ring(.43,.1428),
        board_ring(.15,.1428)
    ],"cotton",True,(.120,.516))
    piping()

def roundrect(a,b,r,z,cy=0):
    out=[]
    for k,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(23):
            t=(k+j/22)*pi/2
            out.append((x+r*cos(t),cy+y+r*sin(t),z))
    return out

def base():
    loft("Wide ash fixed table foundation",[
        roundrect(.053,.199,.023,.0035,.005),roundrect(.062,.207,.026,.0035,.005),
        roundrect(.068,.214,.032,.0045,.006),roundrect(.071,.218,.034,.006,.006),
        roundrect(.072,.219,.034,.0085,.006),roundrect(.072,.219,.034,.018,.006),
        roundrect(.071,.218,.034,.021,.006),roundrect(.068,.215,.032,.023,.006),
        roundrect(.063,.210,.029,.0245,.006),roundrect(.057,.201,.025,.025,.006),
    ],"ash")
    for x in (-.047,.047):
        for y in (-.172,.182):
            box(f"Non-skid worktop foot {x} {y}",(x,y,.0023),(.039,.037,.0046),"foot",.0015)
    # Rear two squared basalt rails and central bridge avoid a leaf or full
    # board scissor linkage crossing the fabric pass-through area.
    for x in (-.034,.034):
        box(f"Rear footplate {x}",(x,.162,.029),(.025,.088,.010),"steel",.003)
        post=box(f"Rear leaning cantilever strut {x}",(x,.157,.0675),(.017,.025,.081),"steel",.003)
        post.rotation_euler.x=-.22
        box(f"Upper rear saddle tongue {x}",(x,.125,.106),(.026,.113,.010),"steel",.003)
        for y in (.128,.187):
            box(f"Champagne fastener seat {x} {y}",(x,y,.035),(.010,.010,.004),"brass",.0017)
    box("Strong rear cross member",(0,.150,.098),(.083,.031,.009),"steel",.003)

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    mats(out);base();upper()
    ob=next(o for o in sc.objects if o.name=="Oat padded working face")
    ob["references"]="Prym 52 x 12.5 cm sleeve board and Brabantia ecru 60 x 10 cm sleeve board; original fixed brushed bracket, wide base and tapered tube-access shape."
    ob["scope"]="Unbranded working tabletop sleeve board; about 31 cm free overhang and a real narrow removable-sleeve route. Neither a shortening of A197 nor a structural test."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=ob
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print("H309 "+fmt+" "+json.dumps(d),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    return sc,[o for o in sc.objects if o.type=="MESH"]

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);bpy.context.view_layer.update()
    if len(obs)<16:raise ValueError("structural parts missing")
    surfaces={}
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1e-14 for p in bm.faces) or bm.calc_volume(signed=True)<=0.:
            raise ValueError(f"invalid {o.name}")
        bm.free()
        surfaces[o.name]=bvh(o)
    foot_names=[o.name for o in obs if o.name.startswith("Non-skid")]
    if len(foot_names)!=4:raise ValueError("missing support pad")
    for name in foot_names:
        obj=next(o for o in obs if o.name==name)
        g=obj.matrix_world.translation
        h=surfaces[name].ray_cast((g.x,g.y,-.005),(0,0,1))[0]
        if h is None or abs(h.z)>.000045:raise ValueError("support pad not flat against worktop")
    pad=surfaces["Oat padded working face"]
    # Actual front underside remains free for a closed tubular sleeve. Use a
    # conservative working zone beyond the nose and before baffle support.
    Ys=np.linspace(-.222,.043,14)
    openings=[]
    for y in Ys:
        for x in (-.025,0.,.025):
            hs=[(t.ray_cast((x,float(y),.032),(0,0,1))[0],name) for name,t in surfaces.items()]
            hs=[(h.z,n) for h,n in hs if h is not None]
            zz,n=min(hs)
            if not n.startswith(("Upper quarter-cut","Bound","Oat","Continuous cotton")) or zz<.105:
                raise ValueError(f"sleeve access obstructed at {(x,y)} by {n}")
            openings.append(zz-.025)
    pad_z=[]
    for y in np.linspace(-.191,.195,13):
        for x in (-.021,0.,.021):
            h=pad.ray_cast((x,float(y),.165),(0,0,-1))[0]
            if h is None or not .134<=h.z<=.145:raise ValueError("working surface continuity")
            pad_z.append(h.z)
    xyz=np.array([tuple(o.matrix_world @ v.co) for o in obs for v in o.data.vertices])
    dims=np.ptp(xyz,axis=0)*1000
    if not (138<dims[0]<151 and 495<dims[1]<502 and 140<dims[2]<148) or abs(xyz[:,2].min())>3e-5:
        raise ValueError(f"unexpected area and resting dimensions {dims}")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as fp:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or total!=(out/(ID+".glb")).stat().st_size:raise ValueError("bad GLB")
            d=json.loads(fp.read(n))
        m=next(a for a in d["materials"] if "plain-weave cotton" in a["name"])
        if "normalTexture" not in m or "metallicRoughnessTexture" not in m["pbrMetallicRoughness"] or any("bufferView" not in i for i in d["images"]):
            raise ValueError("portable cotton surface failed")
    tube_fit=[]
    for ob in obs:
        if not ob.name.startswith(("Upper quarter-cut","Bound","Oat","Continuous cotton")):continue
        for v in ob.data.vertices:
            x,y,z=ob.matrix_world @ v.co
            if not -.245<=y<=-.005:continue
            w,center=sleeve_section(y)
            score=(abs(x)/w)**5+(abs(z-center)/(.035 if z>=center else .034))**5
            tube_fit.append(score)
    if not tube_fit or max(tube_fit)>1.0:
        raise ValueError("display tube interpenetrates the pressing board")
    return dict(format=fmt,meshes=len(obs),dimensions_mm=dims.round(3).tolist(),
                tube_interface_vertex_samples=len(tube_fit),maximum_fit_fraction=round(max(tube_fit),4),
                unobstructed_sleeve_probes=len(openings),free_clearance_mm=round(min(openings)*1000,3),
                pad_supports=len(foot_names),padded_surface_probes=len(pad_z),
                purpose="geometric sleeve clearance; not a pressure, heat or structural load test")

def sleeve_section(y):
    t=np.clip((y+.272)/.267,0,1)
    return .043+.025*t,.1145+.0021*sin(pi*t)

def use_swatch():
    # A closed tube in the garment sense: continuous circumference, true
    # two open ends. All visible surface geometry supports the claim of
    # a sleeve-access use case; not exported with the board.
    p=pbr("swatch","Temporary smoke blue cuff swatch",(.113,.170,.186),.78)
    p.inputs["Sheen Weight"].default_value=.24
    nz=112;seg=96
    rr=[]
    yy=np.linspace(-.272,-.005,nz)
    for i,y in enumerate(yy):
        xw,zc=sleeve_section(y)
        line=[]
        for a in np.arange(seg)*2*pi/seg:
            x=xw*np.sign(cos(a))*abs(cos(a))**.40
            z=zc+(.034 if sin(a)<0 else .035)*np.sign(sin(a))*abs(sin(a))**.40
            # Minor taut hems, bulge in the free lower sleeve only.
            dz=max(0.,-sin(a))*.0018*sin(14*y+3*a)*sin(pi*i/(nz-1))
            line.append((x,y,z+dz))
        rr.append(line)
    v=sum(rr,[]);f=[]
    for i in range(nz-1):
        for j in range(seg):
            z=(j+1)%seg
            f.append((i*seg+j,i*seg+z,(i+1)*seg+z,(i+1)*seg+j))
    ob=mesh("Temporary pure cotton tubular demo sleeve",v,f,"swatch")
    s=ob.modifiers.new("Woven sleeve thickness","SOLIDIFY");s.thickness=.0014
    return ob

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    cam=studio(sc)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.25
    bg=sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.24,.217,.193,1.);bg.inputs["Strength"].default_value=.21
    for o in list(sc.objects):
        if o.type=="LIGHT":
            if o.location.x<0:
                o.location=(-.485,-.316,.420);o.data.energy=29.;o.data.size=.305;o.data.size_y=.190
            elif o.location.y>0:
                o.location=(.355,.365,.343);o.data.energy=23.;o.data.size=.326;o.data.size_y=.112
            else:
                o.location=(-.110,-.424,.255);o.data.energy=4.7;o.data.size=.280;o.data.size_y=.192
            orient(o,(0,0,.091))
        elif o.type=="MESH" and o not in obs:
            o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.139,.111,.085,1.)
    if view=="use":use_swatch()
    opts=dict(hero=((.488,-.523,.337),(0,-.010,.074),.595),
              seam=((.248,-.392,.242),(.023,-.194,.131),.218),
              use=((.371,-.472,.266),(0,-.006,.088),.563))
    loc,tr,scale=opts[view]
    cam.location=loc;orient(cam,tr);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.80)
    sc.cycles.samples=spp;sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","seam","use"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=72)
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
