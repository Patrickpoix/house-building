"""Load actual deliverables; audit surfaces and render on RTX without saving lights into assets."""
import json
from pathlib import Path
import sys
import struct
import time

import bpy
import bmesh
from mathutils import Vector

ROOT = Path.cwd() if (Path.cwd()/"scripts"/"texture_a019_study.py").is_file() else Path(__file__).resolve().parents[2]
CAMERAS = {
    "tub": ((1.02,-2.26,.833),(0,0,.366),62),
    "tuck": ((.087,-.261,.694),(.021,.259,.533),73),
    "loop": ((.134,-.519,.517),(.054,-.325,.379),87),
    "armrest": ((.567,-.722,.774),(.292,-.126,.488),78),
    "rear": ((-.893,2.001,.912),(0,0,.371),59),
    "skirt": ((.533,-.753,.168),(.148,-.326,.117),70),
    "strings": ((.433,-.841,.816),(-.038,0,.039),57),
    "soundboard": ((-.122,-.004,.747),(-.132,0,.038),68),
    "rosette": ((-.164,-.141,.217),(-.111,.000,.064),78),
    "tuning": ((.311,-.159,.226),(.247,.002,.048),59),
    "saddle": ((-.306,-.113,.179),(-.185,.001,.067),77),
    "octave": ((.03,-.123,.131),(.004,-.003,.071),81),
    "head": ((.001,-.002,1.323),(.001,0,.043),64),
    "threadpost": ((.265,-.091,.123),(.231,-.016,.063),88),
    "reversebody": ((-.312,-.632,.772),(-.051,0,.047),52),
    "gear": ((.263,-.139,.19),(.253,0,.031),68),
    "heel": ((.145,-.314,.103),(-.013,0,.048),69),
    "casebag": ((.431,-.733,.386),(0,0,.13),61),
    "gusset": ((.504,-.132,.235),(.14,-.007,.114),47),
    "flap": ((.104,-.147,.302),(0,0,.195),77),
    "ferrule": ((.149,-.183,.25),(.067,0,.211),84),
    "welt": ((.26,-.179,.073),(.136,-.058,.044),87),
    "leather": ((.174,-.214,.134),(.142,-.057,.092),91),
    "overhead": ((.17,.354,.677),(0,0,.109),52),
    "portage": ((-.292,.697,.227),(0,0,.131),54),
    "phones": ((.322,-.514,.287),(0,0,.105),59),
    "socketdetail": ((.123,-.095,.011),(.086,-.039,.024),75),
    "leftcup": ((-.244,-.146,.089),(-.084,-.007,.064),50),
    "baffle": ((.313,-.089,.123),(.09,.002,.055),51),
    "driver": ((.191,-.061,.093),(.097,-.007,.057),70),
    "cushion": ((.027,-.167,.107),(-.061,-.018,.044),73),
    "slider": ((.195,-.129,.141),(.086,-.008,.121),84),
    "bow": ((.082,-.271,.309),(.012,0,.193),56),
    "spray": ((.183,-.937,.543),(.043,-.009,.195),55),
    "face": ((-.050,-.224,.335),(.000,-.031,.283),64),
    "labellum": ((-.027,-.138,.284),(-.003,-.042,.277),79),
    "raceme": ((.312,.681,.359),(.045,-.006,.262),50),
    "buds": ((.285,-.225,.377),(.191,-.024,.309),58),
    "loupe": ((.028,-.107,.151),(-.0005,0,.004),54),
    "bevel": ((.048,-.048,.046),(.020,-.009,.006),78),
    "bridge": ((.021,-.045,.027),(.003,0,.006),74),
    "lacquer": ((-.046,-.036,.078),(-.026,0,.012),67),
    "throw": ((.79,-1.65,1.58),(.005,.015,.021),66),
    "border": ((-.468,-.297,.19),(-.286,-.071,.044),66),
    "ply": ((.202,-.352,.165),(.139,-.136,.034),67),
    "nap": ((-.245,-.235,.163),(-.259,-.097,.039),84),
    "return": ((.746,.518,.285),(.29,.251,.017),71),
    "cross": ((.951,-1.246,.588),(.02,.019,.018),48),
    "lantern": ((.286,-.672,.367),(0,0,.146),52),
    "pleat": ((.247,-.056,.17),(.088,.001,.113),72),
    "socket": ((.189,-.157,.363),(.043,-.005,.212),74),
    "halo": ((.325,-.838,.604),(0,0,.117),51),
    "sling": ((1.21,-1.92,1.18),(0,0,.356),48),
    "profile": ((2.26,-.06,.728),(0,0,.391),49),
    "fold": ((.474,-.471,.557),(.302,-.297,.429),75),
    "back": ((-.98,1.83,.941),(0,0,.381),45),
    "stud": ((-.418,.588,.680),(-.281,.361,.791),68),
    "gauge": ((.129,-.083,.188), (0,-.006,.010), 57),
    "scale": ((0,-.007,.283),(0,-.007,.010),57),
    "print": ((0,-.0001,.170),(0,0,.015),62),
    "lock": ((-.064,.037,.071),(-.018,.021,.014),76),
    "bezel": ((.083,-.024,.067),(.021,.007,.017),78),
    "contact": ((.046,-.09,.048),(0,-.050,.008),65),
    "foliage": ((.64,-1.49,.907),(0,0,.307),58),
    "opposite": ((-.91,1.31,.861),(0,0,.30),57),
    "vein": ((.027,-.406,.571),(-.017,-.191,.291),71),
    "backlit": ((-.135,-.454,.115),(-.018,-.175,.278),71),
    "crown": ((0,-.002,1.84),(0,0,.298),58),
    "scroll": ((.109,-.321,.616),(.011,-.048,.442),60),
    "front": ((.72,-1.32,.815), (0,0,.193), 62),
    "reverse": ((-.55,1.52,.692), (0,0,.193), 65),
    "plan": ((0,-.001,1.66), (0,0,.195), 58),
    "seam": ((.15,-.48,.422), (.060,-.225,.341), 73),
    "pull": ((.18,-.157,.556),(.109,0,.386),72),
}


def audit(scene, flag):
    rows = []
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        me = obj.data
        geom = bmesh.new()
        geom.from_mesh(me)
        geom.transform(obj.matrix_world)
        # Flat normals can split a glTF primitive at every sharp corner. Retain the raw
        # count and check position continuity on this temporary mesh only, never the asset.
        raw_open = sum(not e.is_manifold for e in geom.edges)
        if flag == "glb" and raw_open == len(me.loops) == len(me.vertices):
            bmesh.ops.remove_doubles(geom,verts=list(geom.verts),dist=1e-9)
            print("POSITION CHECK", obj.name, raw_open, len(geom.verts), flush=True)
        bad = sum(not e.is_manifold for e in geom.edges)
        zero = sum(f.calc_area()<1e-13 for f in geom.faces)
        volume = geom.calc_volume(signed=True)
        points = [v.co for v in geom.verts]
        lo = [round(min(p[j] for p in points),6) for j in range(3)]
        hi = [round(max(p[j] for p in points),6) for j in range(3)]
        rows.append(dict(name=obj.name, verts=len(points), faces=len(geom.faces),
                         raw_open=raw_open, nonmanifold=bad, area_zero=zero, volume=volume, lo=lo, hi=hi,
                         uv=bool(me.uv_layers),material=me.materials[0].name))
        geom.free()
    print("QA",flag,len(rows),sum(r["verts"] for r in rows),
          "open",sum(r["nonmanifold"] for r in rows),"zero",sum(r["area_zero"] for r in rows),
          "negative",[r["name"] for r in rows if r["volume"] <= 0], flush=True)
    if not rows or any(r["nonmanifold"] or r["area_zero"] or r["volume"] <= 0 or not r["uv"] for r in rows):
        raise ValueError("Invalid mesh or missing UV")
    return rows


def load(out, asset, mode):
    file = out/(asset+"."+mode)
    if mode == "blend":
        bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
        print("PACKED", [(i.name,tuple(i.size),bool(i.packed_file)) for i in bpy.data.images
                         if i.source=="FILE"], flush=True)
    else:
        with file.open("rb") as fp:
            magic,ver,total,length,kind = struct.unpack("<4sIIII",fp.read(20))
            assert magic==b"glTF" and ver==2 and total==file.stat().st_size
            doc = json.loads(fp.read(length))
            print("EMBED",len(doc.get("images", [])),[(m["name"],"normalTexture" in m,
                  "metallicRoughnessTexture" in m["pbrMetallicRoughness"])
                  for m in doc["materials"]],flush=True)
            assert all("bufferView" in i for i in doc.get("images",[]))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(file),merge_vertices=True)
    return bpy.context.scene


def orient(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def studio(scene):
    bpy.ops.mesh.primitive_plane_add(size=200)
    backdrop = bpy.context.object
    mat = bpy.data.materials.new("Temporary - matte gray")
    mat.use_nodes = True
    inputs = mat.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value = (.426,.426,.412,1)
    inputs["Roughness"].default_value = .87
    backdrop.data.materials.append(mat)
    for pos,power,size,width,tint in (((-1.12,-.57,1.57),102,1.16,.92,(1,.954,.896)),
                                     ((.87,1.04,1.1),60,.64,1.15,(.858,.926,1)),
                                     ((1.12,-1.52,.65),20,.92,.82,(1,1,1))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.size=size
        ob.data.size_y=width
        ob.data.energy=power
        ob.data.color=tint
        orient(ob,(0,0,.22))
    world=bpy.data.worlds.new("Temporary - neutral")
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.173,.194,.22,1)
    bpy.ops.object.camera_add()
    camera=bpy.context.object
    camera.data.clip_start=.003
    camera.data.clip_end=200
    scene.camera=camera
    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=="OPTIX" and "RTX" in dev.name
    active=[(d.name,d.type) for d in prefs.devices if d.use]
    assert active, "OptiX GPU required"
    scene.cycles.device="GPU"
    scene.cycles.use_denoising=True
    scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=3
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.009
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    print("RENDER ENGINE",scene.render.engine,scene.cycles.device,active,flush=True)
    return camera


def seamless_backdrop():
    """Temporary curved reflector for low-angle furniture views; no horizon in frame."""
    from math import cos, sin, pi
    profile=[(2.55+1.35*sin(k*pi/48),1.35*(1-cos(k*pi/48))) for k in range(25)]
    profile.append((3.9,5.8))
    n=81
    points=[(r*cos((i-40)*pi/90),r*sin((i-40)*pi/90),z)
            for r,z in profile for i in range(n)]
    faces=[(j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1)
           for j in range(len(profile)-1) for i in range(n-1)]
    mesh=bpy.data.meshes.new("Temporary cove")
    mesh.from_pydata(points,[],faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth=True
    obj=bpy.data.objects.new("Temporary cove",mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials["Temporary - matte gray"])
    return obj


def main(asset,version,mode,size,samples,*views):
    assert mode in ("blend","glb") and asset.isascii() and asset.replace("-","").isalnum()
    assert version.startswith("r") and version[1:].isdigit()
    family=asset.removesuffix("-on")
    label=mode+("-on" if family!=asset else "")
    out=ROOT/"assets"/"Studio"/family/version
    scene=load(out,asset,mode)
    rows=audit(scene,mode)
    receipt=out/("audit-"+label+".json")
    if not receipt.exists():
        receipt.write_text(json.dumps(rows,indent=1),encoding="utf8")
    if not views:
        return
    if family=="Orin-U01":
        from mathutils import Matrix
        instrument=[(o,o.matrix_world.copy()) for o in scene.objects if o.type=="MESH"]
        flip=Matrix.Diagonal((1.,-1.,-1.,1.))
        flip.translation.z=max(row["hi"][2] for row in rows)+.000001
    camera=studio(scene)
    if family in ("Orin-U01","Cove-S02"):
        mat=bpy.data.materials["Temporary - matte gray"]
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.122,.14,.145,1)
        for o in scene.objects:
            if o.type=="LIGHT" and o.data.energy>25:
                o.data.energy*=.72
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.73
    if family=="Maris-G01":
        # Bring the key along the grain, away from the top of the sloping panel.
        key=max((o for o in scene.objects if o.type=="LIGHT"),key=lambda o:o.data.energy)
        base_key=key.location.copy(),key.data.size,key.data.size_y
    fill=[(obj.data,obj.data.energy) for obj in scene.objects if obj.type=="LIGHT"]
    cove=None
    scene.render.resolution_x=int(size)
    scene.render.resolution_y=int(size)*3//4
    scene.cycles.samples=int(samples)
    for view in views:
        target=out/f"{label}-{view}-{size}.png"
        if target.exists():
            raise FileExistsError(str(target))
        pos,look,lens=CAMERAS[view]
        if family=="Maris-G01":
            key.location,key.data.size,key.data.size_y=(
                base_key if view=="gusset" else ((-1.76,-.87,.91),.87,1.41))
            orient(key,(0,0,.142))
        if family=="Lepal-B02":
            for light,energy in fill:
                light.energy=energy*(.69 if view=="spray" and energy==20 else .43)
            scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.495
            studio_mat=bpy.data.materials["Temporary - matte gray"]
            studio_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(
                .120,.141,.144,1)
        if family=="Tide-L01":
            # Matched studio light and exposure in both states; only the asset changes.
            for light,energy in fill:
                light.energy=energy*(.019 if view=="halo" else .21)
            scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=(
                .032 if view=="halo" else .29)
        if family in ("Lepal-B02","Pinna-H01","Maris-G01","Orin-U01","Cove-S02") or view in ("sling","profile","back","fold","stud","lantern","halo","pleat","socket"):
            from math import atan2
            if cove is None:
                cove=seamless_backdrop()
            cove.rotation_euler.z=atan2(look[1]-pos[1],look[0]-pos[0])
        if family=="Orin-U01":
            # Temporary underside view; never change the saved instrument.
            for ob,source in instrument:
                ob.matrix_world=flip@source if view in ("reversebody","gear") else source
        camera.location=pos
        camera.data.lens=lens
        orient(camera,look)
        scene.render.filepath=str(target)
        start=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("SAVED",target.name,round(time.perf_counter()-start,2),flush=True)


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
