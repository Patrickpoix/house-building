"""H401: original warm brass single-hole pencil sharpener, with three separate mesh parts.

Refs, dimensions and assembly inspiration (no source logos/models/materials reused):
  https://www.moebius-ruppert.com/produkt/logos/
  https://www.staedtler.com/intl/en/products/pencils-and-accessories/sharpeners/staedtler-510-10-metal-sharpener-510-10-pr2/
This is a visual/geometry asset only. No actual sharpening performance, fatigue,
alloy or manufacture certification. Materials use explicit constant PBR, not external maps.
CLI: -- r02 build | r02 audit blend|glb | r02 render blend|glb hero|detail|rear [1920] [64]
"""
import json
import math
import re
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lookdev import load, orient, studio

ASSET = "H401"
BODY = "01 Rill cambered satin brass body"
INSERT = "02 Replaceable steel sharpening insert"
SCREW = "03 Captive-look slotted steel fastener"
EXPECTED_MATERIALS = {
    BODY: "Warm honey satin brass",
    INSERT: "Satin stainless insert",
    SCREW: "Cool nickel fastener",
}
AXIS = .00490
X0, X1 = -.0170, .0170
R0, R1 = .00439, .00061
SX, SY = .0045, .0044


def rad(x):
    return R0 + (x-X0)*(R1-R0)/(X1-X0)


def roof(x):
    return AXIS + rad(x) + .00140


def seat(x):
    return roof(x) - .00151


def make_mesh(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    b.to_mesh(mesh)
    b.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def rings(name, rows):
    n = len(rows[0])
    pts = [p for row in rows for p in row]
    f = [tuple(reversed(range(n)))]
    for j in range(len(rows)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            f.append((a,b,b+n,a+n))
    f.append(tuple((len(rows)-1)*n+i for i in range(n)))
    return make_mesh(name, pts, f)


def slab(name, xa, xb, yz):
    return rings(name, [[(x,y,z(x)) for y,z in yz] for x in (xa,xb)])


def z_rings(name, points, center=(SX, SY), n=72):
    return rings(name,[[(center[0]+r*math.cos(i*math.tau/n),center[1]+r*math.sin(i*math.tau/n),z)
                        for i in range(n)] for z,r in points])


def select(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def apply(ob, modifier):
    select(ob)
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def bevel(ob, width, angle=.24, segments=3):
    m = ob.modifiers.new("Machined edge wash", "BEVEL")
    m.width, m.segments = width, segments
    m.limit_method, m.angle_limit = "ANGLE", angle
    apply(ob, m)


def subtract(ob, cutter):
    m = ob.modifiers.new("Solid clearance", "BOOLEAN")
    m.object, m.operation, m.solver = cutter, "DIFFERENCE", "EXACT"
    apply(ob,m)
    mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    if not mesh.users:
        bpy.data.meshes.remove(mesh)


def material(name, rgb, rough, metal):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb,1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb,1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def set_uv(ob, material):
    select(ob)
    # Boolean apply can leave an empty slot at index zero; appending a material
    # alone does not rebind faces assigned to that slot. Bind the only desired
    # material to every final face after all cutters and before export.
    ob.data.materials.clear()
    ob.data.materials.append(material)
    for poly in ob.data.polygons:
        poly.material_index = 0
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(67), island_margin=.009)
    bpy.ops.object.mode_set(mode="OBJECT")


def model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    # Waisted where held, with integrated shoulders and rounded transitions.
    sections=[(-.016,.00860),(-.0135,.00918),(-.008,.00903),(-.002,.00860),
              (.004,.00872),(.010,.00918),(.0141,.00885),(.016,.00792)]
    cs=[]
    for x,w in sections:
        h=roof(x)
        cs.append([(x,-w+.0012,0),(x,w-.0012,0),(x,w,.0012),
                   (x,w,h-.00135),(x,w-.00130,h),
                   (x,-w+.00130,h),(x,-w,h-.00135),(x,-w,.0012)])
    body = rings(BODY, cs)
    bevel(body,.00043, .16, 4)
    bore = rings("tool - tapered feed bore", [[(x,r*math.cos(i*math.tau/96),AXIS+r*math.sin(i*math.tau/96))
                                                    for i in range(96)] for x,r in
                           [(X0,R0),(-.01615,rad(-.01615)+.00023),(-.01545,rad(-.01545)),
                            (.01540,rad(.01540)),(.01620,rad(.01620)+.00012),(X1,R1+.00012)]])
    subtract(body,bore)
    pocket = slab("tool - insert seat",-.0114,.0115,[(-.00056,seat),(.00729,seat),(.00729,lambda x:.016),(-.00056,lambda x:.016)])
    subtract(body,pocket)
    mouth = slab("tool - open shavings throat",-.0108,.01075,[(-.00308,lambda x:seat(x)-.00148),
              (.00041,lambda x:seat(x)-.00148),(.00041,lambda x:.016),(-.00308,lambda x:.016)])
    subtract(body,mouth)
    floor=seat(SX)
    subtract(body,z_rings("tool - tapped recess",[(floor-.00290,.00078),(floor+.0012,.00078)]))
    z=lambda x:seat(x)+.000095
    insert = slab(INSERT,-.0111,.01116,[(.00013,lambda x:z(x)+.00022),(.00130,z),(.00695,z),
               (.00695,lambda x:z(x)+.00100),(.00127,lambda x:z(x)+.00100)])
    bevel(insert,.00006, .20, 3)
    # Machined clearance hole and countersink are one watertight cutter.
    base=z(SX)
    subtract(insert,z_rings("tool - countersunk plate hole",[(base-.00055,.00090),(base+.00024,.00090),
                                (base+.00103,.00159),(base+.00151,.00168)]))
    screw = z_rings(SCREW,[(floor-.00250,.00062),(floor-.00241,.00070),
               (base+.00023,.00070),(base+.00024,.00087),(base+.00089,.00144),
               (base+.00093,.00140)])
    # Short, real top recess with closed side crescents.
    slot=slab("tool - screw drive",SX-.00168,SX+.00168,[(SY-.00021,lambda x:base+.00063),
               (SY+.00021,lambda x:base+.00063),(SY+.00021,lambda x:base+.00135),(SY-.00021,lambda x:base+.00135)])
    subtract(screw,slot)
    set_uv(body,material(EXPECTED_MATERIALS[BODY],(.60,.364,.176),.33,.90))
    set_uv(insert,material(EXPECTED_MATERIALS[INSERT],(.42,.423,.40),.28,.93))
    set_uv(screw,material(EXPECTED_MATERIALS[SCREW],(.32,.321,.31),.31,.94))
    for obj in (body,insert,screw):
        verify_face_material(obj)


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="utf-8")
    model()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                             export_texcoords=True, export_normals=True, export_apply=True)
    for ext in ("blend","glb"):
        if (out/(ASSET+"."+ext)).stat().st_size < 1024:
            raise ValueError(ext + " export missing or incomplete")


def verify_face_material(ob):
    slots = [slot.material for slot in ob.material_slots]
    expected = EXPECTED_MATERIALS[ob.name]
    used = {poly.material_index for poly in ob.data.polygons}
    if (len(slots) != 1 or slots[0] is None or slots[0].name != expected or used != {0}):
        raise ValueError("Bad face material assignment for %s: slots=%r used=%r expected=%s"
                         % (ob.name, [m.name if m else None for m in slots], used, expected))
    return slots[0].name, len(ob.data.polygons)


def inspect_mesh(ob, mode):
    face_material,material_faces=verify_face_material(ob)
    geom=bmesh.new()
    geom.from_mesh(ob.data)
    geom.transform(ob.matrix_world)
    raw=len([e for e in geom.edges if not e.is_manifold])
    # glTF may split at UV / normal boundaries. Weld only check-copy positions.
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(geom,verts=list(geom.verts),dist=8e-9)
    geom.faces.ensure_lookup_table()
    loose=sum(not v.link_edges for v in geom.verts)
    non=sum(not e.is_manifold for e in geom.edges)
    tiny=sum(f.calc_area()<1e-14 for f in geom.faces)
    signed=geom.calc_volume(signed=True)
    seen=set()
    parts=0
    for f in geom.faces:
        if f in seen:
            continue
        parts+=1
        todo=[f]
        seen.add(f)
        while todo:
            u=todo.pop()
            for e in u.edges:
                for v in e.link_faces:
                    if v not in seen:
                        seen.add(v)
                        todo.append(v)
    dims=[round((max(v.co[j] for v in geom.verts)-min(v.co[j] for v in geom.verts))*1000,4)
          for j in range(3)]
    row=dict(mesh=ob.name,faces=len(geom.faces),raw_open=raw,non_manifold=non,zero_area=tiny,
             dimension_mm=dims,volume_m3=signed,parts=parts,uv=bool(ob.data.uv_layers),
             material=face_material,material_faces=material_faces)
    tree=BVHTree.FromBMesh(geom)
    geom.free()
    if non or tiny or loose or signed<=0 or parts!=1 or not (row["uv"] and row["material"]):
        raise ValueError("Invalid mesh geometry or PBR: "+str(row))
    return row,tree


def hit(tree, origin, direction, length):
    return tree.ray_cast(Vector(origin),Vector(direction),length)[0]


def audit(out,mode):
    scene=load(out,ASSET,mode)
    bpy.context.view_layer.update()
    ms={o.name:o for o in scene.objects if o.type=="MESH"}
    if set(ms)!={BODY,INSERT,SCREW}:
        raise ValueError("Expected exactly three exported mesh parts: "+str(set(ms)))
    parts=dict((name,inspect_mesh(ms[name],mode)) for name in (BODY,INSERT,SCREW))
    body,plate,screw = [parts[n][1] for n in (BODY,INSERT,SCREW)]
    axial=[(0,0)]+[(.00040*math.cos(i*math.tau/16),.00040*math.sin(i*math.tau/16)) for i in range(16)]
    clear=[]
    for y,z in axial:
        for sign in (1,-1):
            # Also check the separately editable insert and fastener cannot occlude these paths.
            clear.append(all(hit(t,(-sign*.019,y,AXIS+z),(sign,0,0),.038) is None
                             for t in (body,plate,screw)))
    if not all(clear):
        raise ValueError("Rear relief or bore not through: "+str(sum(clear)))
    entry=[]
    for i in range(24):
        d=(0,math.cos(i*math.tau/24),math.sin(i*math.tau/24))
        p=hit(body,(-.01525,0,AXIS),d,.007)
        if p is None:
            raise ValueError("Missing wall at intact entry ring")
        entry.append(math.hypot(p.y,p.z-AXIS)*1000)
    if not 4.10<=min(entry)<=max(entry)<=4.34:
        raise ValueError("Unexpected entry diameter: "+str(entry))
    seat_checks=[]
    for x in (-.00875,-.005,0,.00875,.0100):
        for y in (.00595,.00615,.00635):
            underside=hit(plate,(x,y,seat(x)+.000026),(0,0,1),.0013)
            seat_point=hit(body,(x,y,seat(x)+.000026),(0,0,-1),.003)
            if underside is None or seat_point is None:
                raise ValueError("Plate/seat probe lost")
            seat_checks.append((underside.z-seat_point.z)*1000)
    if not .065<min(seat_checks)<=max(seat_checks)<.13:
        raise ValueError("Unexpected seat clearances: "+str(seat_checks))
    openings=[]
    for x in (-.007,-.004,.0,.004,.008):
        p=hit(body,(x,-.00070,AXIS),(0,0,1),.012)
        openings.append(p is None and hit(plate,(x,-.00070,AXIS),(0,0,1),.012) is None)
    if not all(openings):
        raise ValueError("Chip mouth is blocked")
    p=hit(screw,(SX,SY,.014),(0,0,-1),.015)
    sh=hit(screw,(SX,SY+.00062,.014),(0,0,-1),.015)
    if p is None or sh is None or not .21<(sh.z-p.z)*1000<.38:
        raise ValueError("Screw slot depth failed")
    under=[]
    for i in range(16):
        th=i*math.tau/16
        y,z=SY+math.sin(th)*.000735, seat(SX)-.00120
        x=SX+math.cos(th)*.000735
        a=hit(body,(x,y,z),(math.cos(th),math.sin(th),0),.0003)
        b=hit(screw,(x,y,z),(-math.cos(th),-math.sin(th),0),.0003)
        if a is None or b is None:
            raise ValueError("Screw shank centering probe failed")
        under.append((a-b).length*1000)
    if not .05<min(under)<=max(under)<.11:
        raise ValueError("Screw root clearance failed")
    result=dict(status="passed",mode=mode,parts=[r for r,t in parts.values()],
                axial_paths_clear=sum(clear),entry_bore_dia_mm=[round(2*min(entry),4),round(2*max(entry),4)],
                seat_gap_mm=[round(min(seat_checks),4),round(max(seat_checks),4)],
                shank_radial_gap_mm=[round(min(under),4),round(max(under),4)],
                shavings_open_rays=sum(openings),screw_slot_depth_mm=round((sh.z-p.z)*1000,4),
                functional_claim="Geometry only: no real cutting tested")
    path=out/("h401-audit-"+mode+".json")
    with path.open("x", encoding="utf-8") as fp:
        json.dump(result,fp,indent=2)
    print(json.dumps(result),flush=True)


def render(out,mode,view,w="1920",spp="64"):
    sc=load(out,ASSET,mode)
    if view not in ("hero","detail","rear"):
        raise ValueError(view)
    data={"hero":((-.052,-.058,.045),(-.0007,0,.0048),.046),
          "detail":((-.022,-.052,.072),(-.001,.0012,.0062),.026),
          "rear":((.059,.027,.022),(.004,0,.0046),.037)}
    p,t,s=data[view]
    dest=out/(mode+"-"+view+"-"+w+".png")
    if dest.exists():
        raise FileExistsError(dest)
    cam=studio(sc)
    cam.location=p
    orient(cam,t)
    cam.data.type="ORTHO"
    cam.data.ortho_scale=s
    cam.data.clip_start=.0007
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.render.resolution_x=int(w)
    sc.render.resolution_y=3*int(w)//4
    sc.cycles.samples=int(spp)
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)


def main(rev,op,*args):
    if not re.fullmatch(r"r[0-9]{2}",rev) or int(rev[1:]) < 2:
        raise ValueError("Use r02 or later; historical r01 stays untouched")
    root=Path.cwd()
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets"/"Studio").is_dir():
        raise ValueError("Run with house-building main directory as cwd")
    out=root/"assets"/"Studio"/ASSET/rev
    if op=="build" and not args:
        build(out)
    elif op=="audit" and len(args)==1 and args[0] in ("blend","glb"):
        audit(out,args[0])
    elif op=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):
        render(out,*args)
    else:
        raise ValueError("Expected build, audit blend|glb, or render blend|glb hero|detail|rear [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
