"""H327 rounded hollow orthodontic aligner seater, countertop scene asset.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view bore
-- render r01 --project <project> --format glb --view context

Not an appliance design for patient use. No treatment, fit, safety, hardness,
bite-pressure, material-contact, or performance claim. A generic clear
arch prop in the context view is not included in either deliverable.
"""
import argparse
import json
from math import cos,exp,pi,sin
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

ID="H327"
Z=.00642
END=.017
N=192
GROOVES=(.95,1.258,1.57079632679,1.884,2.192)
M={}

def flip(v):
    return np.sign(v)*abs(v)**.89

def loft(rings,closed=False):
    n=len(rings[0]);v=sum(rings,[]);f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not closed:f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def near(a,b):
    return ((a-b+pi)%(2*pi))-pi

def section(y,t,inner=False):
    y0=abs(y)
    sw=np.interp(y0,(0.,.008,.011,.0140,.01535,.0163,END),
                       (.00715,.00713,.00718,.00735,.00730,.00682,.00587))
    sh=np.interp(y0,(0.,.008,.011,.0140,.01535,.0163,END),
                       (.00613,.00611,.00612,.00632,.00631,.00592,.00492))
    if inner:
        A=np.interp(y0,(0,.012,.0148,.0161,END),(.00366,.00366,.00371,.00389,.00419))
        B=np.interp(y0,(0,.012,.0148,.0161,END),(.00262,.00263,.00269,.00285,.00315))
        return float(A*cos(t)),y,float(Z+B*sin(t))
    a=cos(t);b=sin(t)
    lead=max(0.,min(1.,(.01414-y0)/.0039))
    groove=max(exp(-(near(t,g)/.053)**2) for g in (*GROOVES,*(n+pi for n in GROOVES)))
    z=Z+(sh-.00054*lead*groove)*flip(b)
    return float(sw*flip(a)),y,float(z)

def seater():
    steps=sorted(set(round(x,9) for x in [
        *np.linspace(-END,END,124),*[-u for u in (.0163,.01535,.0140,.012,.011,.008)],
        .0163,.01535,.0140,.012,.011,.008,0.]))
    p=[]
    for inner in (False,True):
        for y in (list(reversed(steps)) if inner else steps):
            p.append([section(y,j*2*pi/N,inner) for j in range(N)])
    return loft(p,True)

def arch():
    # Anonymous thin clear architecture, without teeth, dimensions for a
    # patient, or articulation. This stage prop exists only during rendering.
    states=[]
    prof=((-1.,.002),(-.96,.006),(-.86,.010),(-.67,.013),(-.44,.015),
          (-.16,.016),(.13,.016),(.45,.0152),(.69,.0132),(.88,.010),
          (.98,.005),(.99,.002),(.83,.002),(.78,.0056),(.69,.0090),
          (.53,.0117),(.34,.0136),(.14,.0140),(-.10,.0142),(-.35,.0136),
          (-.57,.0118),(-.72,.0091),(-.83,.0055),(-.85,.002))
    for a in np.linspace(0.,pi,128):
        b=(sin(a))**.75
        width=.00365+.00172*b+.00066*cos(19*a+.22)**2
        y=.032+.0277*sin(a);x=.0288*cos(a)+.004
        zmod=.79+.21*sin(a)+.05*cos(20*a+.3);zbase=.0008
        rr=[]
        for u,z in prof:
            r=u*width
            rr.append((x+r*cos(a),y+r*sin(a),zbase+z*zmod))
        states.append(rr)
    return loft(states)

def parts():
    return [("H327 hollow rose rounded fluted aligner seater",seater(),"rose")]

def materials(out):
    m=bpy.data.materials.new("H327 warm dusty rose matte elastomer")
    m.diffuse_color=(.482,.210,.154,1.);m.use_nodes=True
    P=m.node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value=m.diffuse_color
    P.inputs["Roughness"].default_value=.52
    P.inputs["Transmission Weight"].default_value=.17
    P.inputs["IOR"].default_value=1.44
    P.inputs["Specular IOR Level"].default_value=.29
    M["rose"]=m
    q=out/"textures";q.mkdir()
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:];y=x.T
    h=.52+.023*np.sin(2*pi*(111*x+297*y)+.16*np.sin(28*x))*np.sin(2*pi*(109*x-243*y))
    g=.49+.062*np.sin(2*pi*(23*x-4*y)+.81*np.sin(14*y))+.036*np.cos(2*pi*(331*x+217*y))
    rose=np.stack((.409+.175*g,.159+.116*g,.109+.084*g),axis=-1)
    for label,v,space,port in (("rose_pigment",rose,"sRGB","Base Color"),("rose_matte",h,"Non-Color","Roughness")):
        im=image_from_values("H327 original "+label,v,q/(label+".png"),space)
        nt=m.node_tree;tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im
        nt.links.new(tex.outputs["Color"],P.inputs[port])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[k])
    uv=d.uv_layers.new(name="Molded finish projection")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.48+x/.020+2.6*z*p.normal.x,.51+y/.045+1.1*z*p.normal.y)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*s) for s in parts()]
    o[0]["reference"]="Dentsply Sirona Chewies tray seaters official short hollow morphology. Original flattened rose shape, five longitudinal shallow grooves per opposing face and flared gentle ends."
    o[0]["scope"]="Unloaded display asset only; not an appliance specification or claim of material, safety, fit, biting or dental operation."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H327 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    s=bpy.context.scene;bpy.context.view_layer.update();obs=[o for o in s.objects if o.type=="MESH"]
    if len(obs)!=1:raise ValueError(f"unexpected part count {len(obs)}")
    return s,obs[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,o=load(out,fmt);bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
    if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1.e-14 for p in bm.faces):
        raise ValueError("invalid continuous molded solid")
    points=np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    dim=np.ptp(points,axis=0)*1e3;n=len(bm.verts)
    genus=int(1-(len(bm.verts)-len(bm.edges)+len(bm.faces))/2)
    if genus!=1 or not (14.<dim[0]<15.5 and 33.9<dim[1]<34.1 and 11.5<dim[2]<13.5):
        raise ValueError(f"section or tunnel topology wrong {dim,genus}")
    bm.free();D=tree(o);bore=0
    for x in np.linspace(-.0027,.0027,11):
        for z in np.linspace(-.00218,.00218,9):
            if (x/.00366)**2+(z/.00262)**2>.79:continue
            for edge,sign in ((-.021,1),(.021,-1)):
                if D.ray_cast((float(x),edge,Z+float(z)),(0.,sign,0.),.044)[0] is not None:
                    raise ValueError(f"actual display lumen blocked at {x,z}")
                bore+=1
    seat=[]
    for y in np.linspace(-.014,.014,17):
        for a in np.arange(32)*2*pi/32:
            d=np.array((cos(a),0.,sin(a)));c=np.array((0.,y,Z))
            p,_,_,r=D.ray_cast(c,d,.010)
            q,_,_,m=D.ray_cast(c+.010*d,-d,.010)
            if p is None or q is None or not .0028<.010-m-r<.0042:
                raise ValueError(f"wall cross-section fails {y,a,r,m}")
            seat.append(.010-r-m)
    grooves=[]
    for y in (-.007,-.0035,0.,.0035,.007):
        for g in (*GROOVES,*(n+pi for n in GROOVES)):
            # Measure along Z at the true mold parametric points; the
            # non-round oval means its section parameter is not a ray angle.
            sign=1. if sin(g)>0 else -1.
            x0,x1,x2=(section(y,q)[0] for q in (g,g-.12,g+.12))
            P=[D.ray_cast((float(x),y,Z+.011*sign),(0.,0.,-sign),.011)[0]
               for x in (x0,x1,x2)]
            if any(q is None for q in P):raise ValueError("groove mold face absent")
            u=(x0-x1)/(x2-x1)
            delta=sign*(P[1].z+(P[2].z-P[1].z)*u-P[0].z)
            if not .00018<delta<.00063:
                raise ValueError(f"molded softened groove does not exist at {y,g,delta}")
            grooves.append(delta)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,typ=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(n0))
        t=next(m for m in d["materials"] if "dusty rose" in m["name"])
        if len(d.get("images",[]))!=2 or any("bufferView" not in a for a in d["images"]) or t.get(
           "extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0)<.15:
            raise ValueError("portable subtle optical surface is missing")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=1,welded_vertices=n,
         through_tunnel_topological_genus=genus,actual_axis_through_rays=bore,
         actual_wall_thickness_probes=len(seat),min_observed_geometric_shell_mm=round(min(seat)*1e3,4),
         actual_soft_groove_relative_depth_probes=len(grooves),
         minimum_measured_groove_mm=round(min(grooves)*1e3,4),
         no_medical_bite_material_or_fit_claim=True)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,o=load(out,fmt);cam=studio(sc)
    stage=next(q for q in sc.objects if q.type=="MESH" and q!=o)
    ground=min((o.matrix_world@p.co).z for p in o.data.vertices)
    stage.location.z=ground-.000035
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.123,.090,.073,1.)
    if view=="context":
        m=bpy.data.materials.new("Context only generic clear arch");m.use_nodes=True
        P=m.node_tree.nodes["Principled BSDF"]
        P.inputs["Base Color"].default_value=(.749,.753,.660,1.)
        P.inputs["Transmission Weight"].default_value=.91
        P.inputs["IOR"].default_value=1.445
        P.inputs["Roughness"].default_value=.165
        M["clear"]=m;mesh("Context only nonpatient clear arch",arch(),"clear")
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.37
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.246,.216,.201,1.)
    b.inputs["Strength"].default_value=.16
    for q in sc.objects:
        if q.type!="LIGHT":continue
        if q.location.x<0:
            q.location=(-.048,-.049,.067);q.data.energy=2.7;q.data.size=.052;q.data.size_y=.025
        elif q.location.y>0:
            q.location=(.047,.045,.057);q.data.energy=2.25;q.data.size=.064;q.data.size_y=.012
        else:
            q.location=(.038,-.036,.043);q.data.energy=.55;q.data.size=.040;q.data.size_y=.033
        orient(q,(.002,.029 if view=="context" else -.005,.009))
    placements={
      "hero":((.038,-.043,.048),(0.,-.001,.0056),.050),
      "bore":((.028,-.038,.026),(0.,-.008,.0061),.039),
      "context":((.054,-.095,.092),(.002,.020,.005),.112),
    }
    a,b,s=placements[view];cam.location=a;orient(cam,b)
    cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.86)
    sc.cycles.samples=spp;sc.cycles.max_bounces=9;sc.cycles.transmission_bounces=5
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","bore","context"),default="hero")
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
