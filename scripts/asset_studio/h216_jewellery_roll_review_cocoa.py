"""H216 supplemental cocoa photographs; never rewrites any asset.
Run the use or detail command, with project and revision. Staged jewelry is temporary.
"""
import argparse
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector

M=.001
STEM="h216-sienna-jewellery-roll"

# Recalibrate the diffuse palette for this photographic setup only.
PALETTE={
    "01":((.198,.072,.042),.57,0.,1700.,.10),
    "02":((.285,.164,.087),.83,0.,1930.,.20),
    "03":((.410,.296,.206),.83,0.,2140.,.18),
    "04":((.127,.048,.028),.64,0.,1880.,.14),
    "05":((.073,.024,.014),.67,0.,1800.,.12),
    "06":((.628,.417,.251),.77,0.,0.,0.),
    "07":((.61,.404,.213),.28,.85,0.,0.),
}

def shader(mat,rgb,r,metal,scale=0.,strength=0.):
    mat.use_nodes=True
    mat.diffuse_color=(*rgb,1.)
    n=mat.node_tree.nodes;l=mat.node_tree.links
    p=next(k for k in n if k.type=="BSDF_PRINCIPLED")
    for k in ("Base Color","Roughness","Metallic","Normal"):
        for e in list(p.inputs[k].links):l.remove(e)
    p.inputs["Base Color"].default_value=(*rgb,1.)
    p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=metal
    if scale:
        c=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise")
        g=n.new("ShaderNodeBump");g.inputs["Strength"].default_value=strength
        g.inputs["Distance"].default_value=.00010
        f.inputs["Scale"].default_value=scale;f.inputs["Detail"].default_value=2.2
        l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],g.inputs["Height"])
        l.new(g.outputs["Normal"],p.inputs["Normal"])
    return mat

def fresh(n,rgb,r,metal=0.,scale=0.,strength=0.):
    return shader(bpy.data.materials.new(n),rgb,r,metal,scale,strength)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def mesh(n,v,f,mat):
    d=bpy.data.meshes.new(n);d.from_pydata([tuple(M*x for x in p) for p in v],[],f);d.update()
    d.materials.append(mat)
    for p in d.polygons:p.use_smooth=True
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def revolve_z(name,xy,profile,mat,n=64):
    ts=[j*math.tau/n for j in range(n)];v=[];f=[]
    for z,r in profile:
        v.extend((xy[0]+r*math.cos(t),xy[1]+r*math.sin(t),z) for t in ts)
    f.append(tuple(range(n-1,-1,-1)))
    for i in range(len(profile)-1):
        for j in range(n):
            k=(j+1)%n;f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    f.append(tuple(range((len(profile)-1)*n,len(profile)*n)))
    return mesh(name,v,f,mat)

def fitted_band(x,bore,outer,axial,mat):
    # Top inside surface contacts the 24.90 mm top of the measured leather rail.
    center=24.90-bore;yy=36.
    rr=(bore+outer)*.5;dr=(outer-bore)*.5
    v=[];f=[];n=128;w=28
    def power(v,e):return math.copysign(abs(v)**e,v)
    for i in range(w):
        a=i*math.tau/w;ox=axial*power(math.cos(a),.63);r=rr+dr*power(math.sin(a),.70)
        for j in range(n):
            p=j*math.tau/n
            v.append((x+ox,yy+r*math.cos(p),center+r*math.sin(p)))
    for i in range(w):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;k=((i+1)%w)*n
            f.append((k+j,k+(j+1)%n,b,a))
    return mesh("Review only / seated comfort band",v,f,mat)

def model_witnesses():
    gold=fresh("Review only / satin pale brass",(.68,.47,.240),.24,.87)
    silver=fresh("Review only / muted white metal",(.47,.477,.460),.27,.86)
    pearl=fresh("Review only / cream button",(.59,.49,.376),.27,.09)
    green=fresh("Review only / smoke-green small cabochon",(.075,.168,.133),.26,.15)
    fitted_band(-31.,7.50,10.80,1.50,gold)
    fitted_band(0.,8.40,11.0,1.83,silver)
    for x,stone,R in ((-50.,pearl,2.63),(-30.,pearl,2.63),(30.,green,2.26),(50.,green,2.26)):
        # The stud cap underside meets the bridge face at z=10.69 mm.
        profile=((5.60,.29),(5.75,.48),(10.60,.48),(10.69,.81),(10.69,R-.35),
                 (10.90,R-.09),(11.46,R),(11.75,R-.14),(11.89,R-.39))
        revolve_z("Review only / fitted earring pin and bezel",(x,-26.),profile,gold)
        profile=((11.72,R-.46),(11.98,R-.35),(12.25,R-.48),(12.58,R-.91),(12.81,R-1.51),(12.89,.38))
        revolve_z("Review only / pearl or moss stud",(x,-26.),profile,stone)

def render(a):
    family=a.project.resolve()/"assets"/"Studio"/"H216"/a.rev
    asset=family/(STEM+".blend")
    if not asset.is_file():raise FileNotFoundError(asset)
    dest=family/"review-cocoa";dest.mkdir(exist_ok=True)
    png=dest/f"blend-cocoa-{a.view}-{a.size}.png"
    if png.exists():raise FileExistsError(png)
    bpy.ops.wm.open_mainfile(filepath=str(asset),load_ui=False)
    s=bpy.context.scene
    filtered=set()
    for o in s.objects:
        if o.type!="MESH":continue
        for ma in o.data.materials:
            if ma.name[:2] in PALETTE and ma not in filtered:
                shader(ma,*PALETTE[ma.name[:2]]);filtered.add(ma)
    assert len(filtered)==len(PALETTE),[m.name for m in filtered]
    model_witnesses()
    bpy.ops.mesh.primitive_plane_add(size=3.,location=(0,0,.00008))
    cocoa=fresh("Review only / bitter cocoa brushed table dressing",(.027,.014,.011),.93,0.,1490.,.18)
    bpy.context.object.data.materials.append(cocoa)
    for name,pos,pow,a1,a2,tone in (
        ("Long reflected side window",(-.295,-.133,.315),37,.110,.344,(1.,.921,.851)),
        ("Back rim through cloth",(.118,.285,.204),16,.134,.235,(1.,.899,.822)),
        ("Quiet frontal lift",(.208,-.229,.216),10,.125,.226,(.872,.941,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=pow;d.size=a1;d.size_y=a2;d.color=tone
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,-.011,.019))
    world=bpy.data.worlds.new("Review only / low dusky loft ambient")
    world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.48,.433,.414,1)
    b.inputs["Strength"].default_value=.134
    d=bpy.data.cameras.new("Cocoa review");cam=bpy.data.objects.new("Cocoa review",d);s.collection.objects.link(cam)
    s.camera=cam;d.type="ORTHO";d.clip_start=.0008;d.clip_end=6
    if a.view=="use":
        cam.location=(.214,-.286,.371);aim(cam,(0,-.015,.020));d.ortho_scale=.325
    else:
        cam.location=(.156,-.179,.125);aim(cam,(.004,-.010,.014));d.ortho_scale=.181
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.009
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.4
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H216 COCOA REVIEW",png,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("view",choices=("use","detail"))
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert 480<=a.size<=4096 and 8<=a.samples<=256 and (a.project/"DOT_TASK.md").is_file()
    render(a)
