"""Lune: original gathered wool ottoman. Run with Blender in a fresh background process."""
from pathlib import Path
import sys
import numpy as np
import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from worsted import plain, herringbone, TILE

ASSET = "Lune-P01"
ROOT = HERE.parents[1] / "assets" / "Studio" / ASSET
PANELS, STEPS = 16, 48
N = PANELS*STEPS
TAU = np.pi*2


def profile():
    """Arc correspondence on a mildly squared oval. Keep gore widths equal at the belly."""
    t = np.linspace(0, TAU, N*20+1)
    x, y = np.cos(t), np.sin(t)
    radius = (abs(x)**2.38 + abs(y)**2.38)**(-1/2.38)
    border = np.column_stack((.324*x*radius, .249*y*radius))
    arc = np.r_[0, np.linalg.norm(np.diff(border, axis=0), axis=1).cumsum()]
    points = np.column_stack([np.interp(np.arange(N)*arc[-1]/N, arc, c) for c in border.T])
    tangent = np.roll(points, -1, 0) - np.roll(points, 1, 0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    return points, tangent[:, ::-1]*[1, -1], arc[-1]


BORDER, OUT, LENGTH = profile()


def surface(name, verts, faces, uv, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    if mesh.validate():
        raise ValueError("Invalid faces: "+name)
    mesh.materials.append(mat)
    layer = mesh.uv_layers.new(name="Cut")
    coords = np.asarray(uv, np.float32)
    assert coords.size == 2*len(mesh.loops) and np.isfinite(coords).all()
    layer.data.foreach_set("uv", coords.ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def skin(name, rings, material, *, top_start=1, unfold_to=None, side_tile=TILE):
    """Bottom-up watertight profiles. Separate UV islands for cover, boxing and underside."""
    verts = np.vstack(rings).tolist()
    faces, uv = [], []
    n = len(rings[0])
    # Unroll overhangs along profile distance rather than projecting the steep shoulder.
    # Lock the inner field to warp/weft axes so the top does not shrink into the pulls.
    flat = np.stack(rings)[:, :, :2].copy()
    if unfold_to:
        for k in range(unfold_to-1, top_start-1, -1):
            diff = np.roll(flat[unfold_to],-1,axis=0) - np.roll(flat[unfold_to],1,axis=0)
            normal = diff[:, ::-1]*[1,-1] / np.linalg.norm(diff, axis=1)[:,None]
            flat[k] = flat[k+1] + normal*np.linalg.norm(rings[k+1]-rings[k],axis=1)[:,None]
    v = 0
    perimeter = np.linalg.norm(rings[1]-np.roll(rings[1],1,axis=0),axis=1).sum()
    if n == N:
        perimeter = LENGTH
    for k, (lo, hi) in enumerate(zip(rings, rings[1:])):
        dv = np.linalg.norm(hi-lo, axis=1).mean()/side_tile
        for i in range(n):
            j = (i+1) % n
            q = k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i
            faces.append(q)
            if k >= top_start or k == 0:
                for a in q:
                    uv.append((flat[a//n,a%n,0]/side_tile,flat[a//n,a%n,1]/side_tile))
            else:
                u = perimeter/n/side_tile
                uv.extend(((i*u,v), ((i+1)*u,v), ((i+1)*u,v+dv), (i*u,v+dv)))
        v += dv
    for top, row in ((False, 0), (True, len(rings)-1)):
        c = len(verts)
        verts.append(rings[row].mean(axis=0).tolist())
        for i in range(n):
            q = (c, row*n+i, row*n+(i+1) % n)
            if not top:
                q = q[::-1]
            faces.append(q)
            uv.extend((verts[j][0]/side_tile, verts[j][1]/side_tile) for j in q)
    return surface(name, verts, faces, uv, material)


def ring(xy, z):
    return np.column_stack((xy, np.broadcast_to(z, len(xy))))


def upholstery(wool):
    # Each seam draws the cover inward. The tension is released into the foam between seams.
    phase = (np.arange(N)/STEPS+.5) % 1 - .5
    groove = np.exp(-(phase/.046)**2)
    gather = .5 + .5*np.cos(TAU*phase)
    rings = [ring(BORDER*.73, .021)]
    for inset,z,tension in [(46,21,0),(35,21.7,.08),(26,24,.24),(18,28,.4),
                           (11,34,.58),(6,42,.78),(3,52,.93),(1.5,65,1)]:
        pull = inset*.001 + tension*(.0042*groove+.0085*gather)
        rings.append(ring(BORDER-OUT*pull[:,None], z*.001))
    for t in np.linspace(0,1,47)[1:]:
        pull = (.0015*(1-t)+.003*t + .0042*groove + (.0085+.004*np.sin(np.pi*t))*gather)
        rings.append(ring(BORDER-OUT*pull[:,None], .065+.241*t))
    for inset,z,tension in [(3.7,315,.98),(4.6,322,.9),(6,329,.76),(8.2,335,.62),
                            (11,340,.47),(14,344,.32),(17,346,.16),(18,347,0)]:
        pull = inset*.001 + tension*(.0042*groove+.0085*gather)
        rings.append(ring(BORDER-OUT*pull[:,None], z*.001))
    top_start = len(rings)-1
    for inset,z in [(17,349),(16.6,351),(17,354),(18.5,357),(21,360),
                    (24,363),(28,366),(33,369),(39,372),(46,375),(54,378),(63,381)]:
        rings.append(ring(BORDER-OUT*inset*.001, z*.001))
    for r in np.linspace(1,0,105)[1:-1]:
        xy = (BORDER-OUT*.063)*r
        z = .3955-.0145*r**4
        for x0 in (-.109,.109):
            x,y = xy[:,0]-x0, xy[:,1]
            d = np.hypot(x,y)
            a = np.arctan2(y,x)
            # Two textile-covered pulls, short radial compression folds only near each tie.
            z -= .018*np.exp(-(d/.035)**2) + .0022*np.exp(-(d/.019)**2)
            z -= .0018*np.exp(-((d-.023)/.018)**2)*(.5+.5*np.cos(7*a+.6*np.sin(3*a)))**4
        rings.append(ring(xy,z))
    return skin("01 / Tensioned cover - sixteen gores",rings,wool,top_start=top_start,unfold_to=top_start+8)


def welt(material):
    angles = np.arange(16)*TAU/16
    # A fabric cord following the boxing/top seam with both ends of its UV strip split.
    rings = [ring(BORDER+OUT*(-.0161+.00245*np.cos(a)), .3479+.00245*np.sin(a))
             for a in angles]
    verts = np.vstack(rings).tolist()
    faces,uv = [],[]
    for k in range(16):
        h = (k+1)%16
        for i in range(N):
            j = (i+1)%N
            faces.append((k*N+i,k*N+j,h*N+j,h*N+i))
            u = (LENGTH-.0161*TAU)/(N*TILE)
            v = .00245*TAU/(16*TILE)
            uv.extend(((i*u,k*v),((i+1)*u,k*v),((i+1)*u,(k+1)*v),(i*u,(k+1)*v)))
    return surface("02 / Inset piping",verts,faces,uv,material)


def stitch(material):
    # A continuous lockstitch run. Thread dives under and emerges from the shoulder.
    verts,faces,uv = [],[],[]
    for i in range(0,N,2):
        o = len(verts)
        normal = np.r_[OUT[i]*.79,.6131]
        tangent = np.array([-OUT[i,1], OUT[i,0], 0])
        width = np.cross(normal,tangent)
        center = np.r_[BORDER[i]-OUT[i]*.0185, .357]
        for h in range(7):
            f = h/6-.5
            p = center + tangent*f*.00368 + normal*(.00022-.00053*(2*f)**6)
            radius = .000225*(1-.62*abs(2*f)**5)
            for a in np.arange(6)*TAU/6:
                verts.append(tuple(p + radius*(width*np.cos(a)+normal*np.sin(a))))
        for k in range(6):
            for j in range(6):
                b = o+6*k
                q = (j+1)%6
                faces.append((b+j,b+q,b+q+6,b+j+6))
                uv.extend(((k/6,j/6),(k/6,(j+1)/6),((k+1)/6,(j+1)/6),((k+1)/6,j/6)))
        for k in (0,6):
            face = tuple(o+k*6+j for j in range(6))
            if k == 0:
                face = face[::-1]
            for j in range(1,5):
                triangle = face[0],face[j],face[j+1]
                faces.append(triangle)
                uv.extend((np.cos(v*TAU/6),np.sin(v*TAU/6)) for v in triangle)
    return surface("03 / Shoulder backstitch",verts,faces,uv,material)


def turned(name, center, sections, material):
    a = np.arange(64)*TAU/64
    unit = np.column_stack((np.cos(a),np.sin(a)))
    return skin(name, [ring(unit*r+center,z) for r,z in sections],material,top_start=2,unfold_to=len(sections)-2)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    wool = herringbone(out)
    # Matching wool sheath; retain the material relief in the piping.
    trim = wool.copy()
    trim.name = "02 / Nutmeg - woven piping"
    shader = trim.node_tree.nodes["Principled BSDF"]
    dye = shader.inputs["Base Color"].links[0].from_node
    trim.node_tree.nodes.remove(dye)
    shader.inputs["Base Color"].default_value = (.156,.081,.044,1)
    thread = plain("03 / Flax - fine thread",(.551,.414,.265),.72,.12)
    base = plain("04 / Charcoal - inset plinth",(.034,.026,.02),.45)
    felt = plain("05 / Anthracite - felt discs",(.042,.041,.041),.94,.24)
    upholstery(wool)
    welt(trim)
    stitch(thread)
    for sign in (-1,1):
        turned("04 / Cloth pull "+str(sign),(sign*.109,0),[
            (.004,.374),(.0085,.376),(.010,.3778),(.0102,.379),
            (.0097,.3802),(.008,.381),(.006,.38135),(.002,.3816)],wool)
    skin("05 / Recessed frame", [ring(BORDER[::6]*r,z) for r,z in
         [(.65,.004),(.787,.004),(.802,.005),(.807,.007),(.807,.019),(.799,.022),(.70,.022)]],
         base,top_start=5)
    for i,(x,y) in enumerate(((1,1),(-1,1),(1,-1),(-1,-1))):
        turned("06 / Felt "+str(i),(.153*x,.105*y),
               [(.013,0),(.017,0),(.018,.0007),(.018,.0037),(.017,.004)],felt)
    outblend = out/(ASSET+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(outblend),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT", out, flush=True)


if __name__ == "__main__":
    tag = sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdecimal()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker = ROOT / ".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip() != "*":
        raise ValueError("Expected local-only asset namespace")
    output = ROOT / tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
