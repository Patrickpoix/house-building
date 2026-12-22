"""H340 additional unobstructed photograph in the actual H336 bath.

Use the already-audited H340 native or GLB and existing H336 geometry. This
script only creates a new PNG: no redraw of either asset, mesh hiding in the
fixture, fit edits, overwrite, fluid or sealing claim.
"""
from pathlib import Path
import argparse,json,re,sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h340_soft_bath_drain_stopper import load,seated,tree,DX,DY
from lookdev import orient,studio

def pose(x,y,h):
    return (x+.220,y+.298,h+.650),(x+.040,y+.015,h+.022),.286,.86

def check_frame(cam,aim,s,r,H,obs,fixture):
    d=(Vector(aim)-Vector(cam.location)).normalized()
    R=d.cross(Vector((0.,0.,1.))).normalized();U=R.cross(d)
    center=Vector(aim)
    allpts=[o.matrix_world@v.co for o in obs.values() for v in o.data.vertices]
    fx=[.5+(v-center).dot(R)/s for v in allpts]
    fy=[.5+(v-center).dot(U)/(s*r) for v in allpts]
    skirt=next(o for n,o in obs.items() if "shaped contact" in n)
    skirt_u=[.5+(skirt.matrix_world@v.co-center).dot(R)/s for v in skirt.data.vertices]
    if not (.25<max(skirt_u)-min(skirt_u)<.35 and min(fx)>.065 and max(fx)<.94 and min(fy)>.065 and max(fy)<.94):
        raise ValueError("installed stopper occupies too little frame or its rim falls outside safe framing")
    K=[tree(o) for o in fixture]
    # Compare the rays above the complete plug footprint against the real
    # apron's/rim's triangles, not just a screenshot or a box around it.
    tests=0
    for x in (-.034,-.017,0.,.017,.034):
        for y in (-.034,-.017,0.,.017,.034):
            p=Vector((DX+x,DY+y,H+.018))
            origin=p-.864*d
            if any(k.ray_cast(origin,d,.8635)[0] is not None for k in K):
                raise ValueError("an existing bath surface blocks the installed stopper")
            tests+=1
    return dict(clear_bath_sightlines=tests,visual_width_fraction=round(max(skirt_u)-min(skirt_u),5),
         frame_x_range=[round(min(fx),5),round(max(fx),5)],frame_y_range=[round(min(fy),5),round(max(fy),5)])

def render(out,fmt,px,spp):
    png=out/f"{fmt}-installed-clear-overhead-{px}.png"
    if png.exists():raise FileExistsError(png)
    sc,obs=load(out,fmt);cam=studio(sc)
    for o in tuple(sc.objects):
        if o.type=="MESH" and o not in obs.values():bpy.data.objects.remove(o,do_unlink=True)
    q=seated(out,sc,obs,True)
    H=q["display_vertical_location_mm"]*.001
    bpy.context.view_layer.update()
    fixture=[o for o in sc.objects if o.name.startswith("Temporary ") and o.type=="MESH"]
    if len(fixture)!=7:raise ValueError("existing bath components missing from presentation")
    pos,aim,s,r=pose(DX,DY,H)
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    cam.data.clip_start=.015;cam.data.clip_end=5.
    proof=check_frame(cam,aim,s,r,H,obs,fixture)
    print("H340 optical-only presentation "+json.dumps(dict(proof,**q)),flush=True)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.68
    bg=sc.world.node_tree.nodes["Background"]
    bg.inputs["Strength"].default_value=.19;bg.inputs["Color"].default_value=(.225,.201,.176,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            rel=(-.229,-.235,.461);o.data.energy=35.5
            o.data.size=.293;o.data.size_y=.154;o.data.color=(1.,.925,.837)
        elif o.location.y>0:
            rel=(.249,.156,.365);o.data.energy=21.2
            o.data.size=.286;o.data.size_y=.094;o.data.color=(.862,.931,1.)
        else:
            rel=(.122,-.280,.276);o.data.energy=7.1
            o.data.size=.162;o.data.size_y=.121;o.data.color=(1.,.983,.942)
        o.location=(DX+rel[0],DY+rel[1],H+rel[2]);orient(o,(DX,DY,H+.024))
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(png);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project",type=Path,required=True)
    p.add_argument("--format",choices=("blend","glb"),default="glb")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 480<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("point at the actual local project")
    out=project/"assets"/"Studio"/"H340"/a.revision
    if not all((out/f"audit-{fmt}.json").is_file() for fmt in ("blend","glb")):
        p.error("both local model audits must already exist. No building or revisions here.")
    render(out,a.format,a.size,a.samples)

if __name__=="__main__":main()
