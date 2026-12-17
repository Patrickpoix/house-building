"""Solarium I04 | read the real dial and illuminate the exported mesh in cycles."""
from pathlib import Path
from math import cos,sin,radians
import sys
import bpy
import numpy as np
from mathutils import Vector,Matrix
from mathutils.geometry import barycentric_transform

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import load,studio

C=Vector((0.,0.,.187))
NORTH=Vector((0.,cos(radians(30)),.5))
LAT=radians(30.)


def sun(hour,declination):
    # East, north, zenith. Local apparent solar time (not civil time).
    h=radians((hour-12.)*15.)
    d=radians(declination)
    return Vector((-cos(d)*sin(h),cos(LAT)*sin(d)-sin(LAT)*cos(d)*cos(h),
                   sin(LAT)*sin(d)+cos(LAT)*cos(d)*cos(h)))


def read_dial(scene,mode):
    band=scene.objects["Hours"]
    mesh=band.data
    tex=mesh.uv_layers.active.data
    shader=mesh.materials[0].node_tree.nodes.get("Principled BSDF")
    image=shader.inputs["Base Color"].links[0].from_node.image
    w,h=image.size
    pixels=np.empty((h,w,4),np.float32)
    image.pixels.foreach_get(pixels.ravel())
    triangles={}
    mesh.calc_loop_triangles()
    for tr in mesh.loop_triangles:
        triangles.setdefault(tr.polygon_index,[]).append(tuple(tr.loops))
    inv=band.matrix_world.inverted()
    origin=C+.01099*NORTH
    def sample(hour):
        normal=-sun(hour,0.)
        present,point,_,index=band.ray_cast(inv@(origin+.075*normal),inv.to_3x3()@normal)
        if not present:
            raise ValueError("Open hour band")
        for tri in triangles[index]:
            vertices=[mesh.vertices[mesh.loops[i].vertex_index].co for i in tri]
            weights=barycentric_transform(point,*vertices,*Matrix.Identity(3))
            if min(weights)>-.0005:
                uv=sum((tex[i].uv*j for i,j in zip(tri,weights)),Vector((0.,0.)))
                return pixels[int(uv.y*h),int(uv.x*w),0],band.matrix_world@point
        raise ValueError("Outside UV")
    dg=bpy.context.evaluated_depsgraph_get()
    deviations=[]
    hits=contrast=0
    for moment in range(420,1021,5):
        delta=np.arange(-78,79,2,dtype=float)
        values=[sample(moment/60.+v/3600.)[0] for v in delta]
        mask=np.asarray(values)<.21
        if not mask.any() or mask[0] or mask[-1]:
            raise ValueError(("Tick unreadable",moment))
        offset=delta[mask].mean()
        deviations.append(offset)
        _,point=sample(moment/60.+offset/3600.)
        for dec in (-23.44,0.,23.44):
            for diff in [-4.,0.,4.]:
                ray=sun((moment+diff)/60.,dec)
                obj=scene.ray_cast(dg,point+.00003*ray,ray,distance=.4)[4]
                if diff==0.:
                    hits+=int(obj is not None and obj.name=="Polar axis")
                else:
                    contrast+=int(obj is None)
    worst=np.max(np.abs(deviations))
    print("CHECK solar",mode,len(deviations),worst,hits,contrast,flush=True)
    if worst>8. or hits!=363 or contrast!=726:
        raise ValueError("Dial registration or sight line changed")


def inspect(tag,mode,width=None,spp=None):
    assert tag.startswith("r") and tag[1:].isdigit() and mode in ("blend","glb")
    out=Path.cwd()/"assets"/"Studio"/"Solarium-I04"/tag
    scene=load(out,"Solarium-I04",mode)
    bpy.context.view_layer.update()
    read_dial(scene,mode)
    if not width:
        return
    camera=studio(scene)
    scene.render.resolution_x=int(width)
    scene.render.resolution_y=int(width)*3//4
    scene.cycles.samples=int(spp)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.82
    for obj in scene.objects:
        if obj.type=="LIGHT":
            obj.data.energy*=.156
    bpy.ops.object.light_add(type="SUN")
    daylight=bpy.context.object
    daylight.data.energy=4.
    daylight.data.angle=radians(.53)
    for minutes,declination in [(560,-19.),(720,0.),(880,19.)]:
        path=out/f"{mode}-sun{minutes//60:02d}{minutes%60:02d}-{width}.png"
        if path.exists():
            raise FileExistsError(path)
        toward=sun(minutes/60.,declination)
        daylight.rotation_euler=(-toward).to_track_quat("-Z","Y").to_euler()
        normal=sun(minutes/60.,0.)
        side=NORTH.cross(normal)
        focus=C-.115*normal
        camera.location=C+.079*normal+.059*side+.026*NORTH
        back=(camera.location-focus).normalized()
        right=NORTH.cross(back).normalized()
        camera.rotation_euler=Matrix([right,back.cross(right),back]).transposed().to_euler()
        camera.data.lens=79.
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        print("SAVED",path.name,flush=True)


if __name__=="__main__":
    inspect(*sys.argv[sys.argv.index("--")+1:])
