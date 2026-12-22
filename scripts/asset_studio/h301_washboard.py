"""H301 | original hand-laundry board, with milled ripples and removable soft feet.

Run from the clean script checkout or anywhere with --project pointing at the
actual local project. Only build writes asset or audit data; only render opens
the GPU. Existing revisions and pictures are never replaced.
"""
import argparse
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import re
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ID = "H301"
SLOT_Y = 0.109
SLOT_R = 0.0085
SLOT_RUN = 0.028  # horizontal straight portion's half-length
BOARD_Z = 0.003
LENGTH = 0.284

def smooth(x):
    u = max(0.0, min(1.0, x))
    return u*u*(3.0-2.0*u)

def width(y):
    # A case-like silhouette with gentle waist below the hand-piece and
    # rounded shoulders above. The end corners curve into straight end rails.
    corner = 0.010
    q = max(0.0, abs(y) - (LENGTH/2 - corner))
    end = 0.061 - corner + sqrt(max(0.0, corner*corner-q*q))
    return end + 0.005*cos((y+0.085)*11.0) - 0.0045*smooth((y-0.070)/0.028)

def cap(y):
    return SLOT_RUN + sqrt(max(0., SLOT_R*SLOT_R-(y-SLOT_Y)**2))

def surface(x, y):
    # Smooth asymmetric wave profile rather than individually stacked strips.
    # Groove fades into uncut side cheeks and upper/lower handrails.
    longitudinal = smooth((y+0.124)/0.012)*smooth((0.076-y)/0.015)
    lateral = smooth((width(y)-abs(x)-0.005)/0.009)
    t = (y+0.111)*2*pi/0.0143 + 0.13*cos(x*25.0)
    elevation = (0.00225*cos(t)+0.00047*sin(2*t-0.6))*longitudinal*lateral
    return BOARD_Z + 0.017 + 0.0017*(1.0-longitudinal) + elevation

def material(name, tint, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*tint, 1.0)
    mat.use_nodes = True
    principled = mat.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (*tint, 1.0)
    principled.inputs["Roughness"].default_value = roughness
    return mat, principled

def image_from_values(name, rgb_or_g, path, colorspace):
    v = np.asarray(rgb_or_g, dtype=np.float32)
    h,w = v.shape[:2]
    rgba = np.ones((h,w,4), dtype=np.float32)
    rgba[:,:,:3] = v if v.ndim == 3 else v[:,:,None]
    im = bpy.data.images.new(name, width=w, height=h, alpha=False)
    im.colorspace_settings.name = colorspace
    im.pixels.foreach_set(rgba.reshape(-1))
    im.update()
    im.filepath_raw, im.file_format = str(path), "PNG"
    im.save()
    im.pack()
    return im

def wood(out):
    mat,p = material("Pale cherry | fine long-grain", (0.64,0.43,0.26), 0.46)
    # Uniform longitudinal UV projection passes coherently across milled
    # relief. Broad growth rings and fine fibers use the same bent field.
    n = 2048
    u = np.linspace(0,1,n,dtype=np.float32)[None,:]
    v = np.linspace(0,1,n,dtype=np.float32)[:,None]
    bend = u + 0.027*np.sin(v*5.8+u*2.1) + 0.009*np.sin(v*15.2-u*3.8)
    arc = 2*pi*(bend*6.2 + 0.15*np.sin(v*8.1+u*3.))
    ring = (0.5+0.5*np.cos(arc))**5
    grain = np.cos(2*pi*(bend*76.0+0.16*np.sin(v*20+u*11))) * 0.015
    grain += np.sin(2*pi*(bend*152.-v*2.0)) * 0.009
    shade = (0.041*np.cos(arc)-0.061*ring+grain
             +0.012*np.sin(u*19.-v*10.)+0.010*np.cos(v*28.+u*15.))
    rgb = np.clip(np.array([0.64,0.442,0.277],dtype=np.float32)[None,None,:]
                  + shade[:,:,None]*np.array([0.90,0.73,0.55],dtype=np.float32),0,1)
    textures = out/"textures"
    textures.mkdir()
    im = image_from_values("H301 wood color",rgb,textures/"H301_wood_color.png","sRGB")
    rr = np.clip(0.46 + 0.07*ring + 0.38*grain,0.38,0.57)
    rough = image_from_values("H301 wood roughness",rr,textures/"H301_wood_roughness.png","Non-Color")
    nt = mat.node_tree
    for tex, socket in ((im,"Base Color"),(rough,"Roughness")):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = tex
        nt.links.new(node.outputs["Color"],p.inputs[socket])
    # Mill marks are modelled on the board; no bump overlay makes the
    # flats look worn. Wood is a dielectric with constant metallic=0.
    return mat

def add_mesh(name, vertices, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vertices, [], faces)
    me.validate(verbose=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    return ob

def make_board(mat):
    ys = sorted(set(np.linspace(-LENGTH/2,LENGTH/2,180).tolist()
                    +np.linspace(SLOT_Y-SLOT_R,SLOT_Y+SLOT_R,28).tolist()))
    z_top = {}
    z_bot = {}
    mesh_verts, faces = [], []
    for idx,y in enumerate(ys):
        w = width(y)
        c = cap(y) if abs(y-SLOT_Y)<=SLOT_R+1e-9 else SLOT_RUN
        # Three equal-topology bands let the center band become a true hole.
        xs = np.r_[np.linspace(-w,-c,12,endpoint=False),
                   np.linspace(-c,c,20,endpoint=False),
                   np.linspace(c,w,13)]
        for j,x in enumerate(xs):
            z_top[idx,j]=len(mesh_verts)
            mesh_verts.append((x,y,surface(x,y)))
            z_bot[idx,j]=len(mesh_verts)
            mesh_verts.append((x,y,BOARD_Z))
    nx = len(xs)
    boundary = {}
    for i,(y,y_next) in enumerate(zip(ys,ys[1:])):
        slot_section = (SLOT_Y-SLOT_R < (y+y_next)*0.5 < SLOT_Y+SLOT_R)
        for j in range(nx-1):
            if slot_section and 12<=j<32:
                continue
            ring = ((i,j),(i,j+1),(i+1,j+1),(i+1,j))
            faces += [tuple(z_top[k] for k in ring),tuple(z_bot[k] for k in ring[::-1])]
            pairs = zip(ring,ring[1:]+ring[:1])
            for a,b in pairs:
                edge = tuple(sorted((a,b)))
                if edge in boundary:
                    del boundary[edge]
                else:
                    boundary[edge] = (a,b)
    # A geometric roundover on the complete silhouette AND hand aperture.
    # Boundary loops are oriented with the wood on the left, so the same
    # inward-offset construction works along the outside and around the slot.
    prev={b:a for a,b in boundary.values()}
    nxt={a:b for a,b in boundary.values()}
    rad=.0009
    strips={}
    for k in nxt:
        it, ib = z_top[k], z_bot[k]
        x,y,z=mesh_verts[it]
        px,py,_=mesh_verts[z_top[prev[k]]]
        qx,qy,_=mesh_verts[z_top[nxt[k]]]
        d0=sqrt((x-px)**2+(y-py)**2)
        d1=sqrt((qx-x)**2+(qy-y)**2)
        ax,ay=-(y-py)/d0,(x-px)/d0
        bx,by=-(qy-y)/d1,(qx-x)/d1
        miter=max(.7,1.0+ax*bx+ay*by)
        dx,dy=(ax+bx)/miter,(ay+by)/miter
        mesh_verts[it]=(x+rad*dx,y+rad*dy,z)
        mesh_verts[ib]=(x+rad*dx,y+rad*dy,BOARD_Z)
        row=[it]
        for m in range(1,5):
            a=pi*m/8
            inset=rad*(1.0-sin(a))
            row.append(len(mesh_verts))
            mesh_verts.append((x+inset*dx,y+inset*dy,z-rad*(1.0-cos(a))))
        for m in range(4,0,-1):
            a=pi*m/8
            inset=rad*(1.0-sin(a))
            row.append(len(mesh_verts))
            mesh_verts.append((x+inset*dx,y+inset*dy,BOARD_Z+rad*(1.0-cos(a))))
        row.append(ib)
        strips[k]=row
    for a,b in boundary.values():
        A,B=strips[a],strips[b]
        for j in range(len(A)-1):
            faces.append((B[j],A[j],A[j+1],B[j+1]))
    used = sorted({i for face in faces for i in face})
    remap = {old:new for new,old in enumerate(used)}
    ob = add_mesh("H301 milled hardwood body", [mesh_verts[i] for i in used],
                  [tuple(remap[i] for i in f) for f in faces], mat)
    uvs = ob.data.uv_layers.new(name="Longitudinal wood mapping")
    for poly in ob.data.polygons:
        # Long side faces use thickness as cross-grain; board front and
        # bottom share the same longitudinal pattern. Short end faces use
        # height in the V direction, no zero-area UVs.
        wall = abs(poly.normal.z) < .25
        for li in poly.loop_indices:
            x,y,z = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv = (0.5+x/.145, 0.5+y/.305)
            if wall and abs(poly.normal.y) > abs(poly.normal.x):
                uv = (uv[0], uv[1] + .81*(z-BOARD_Z))
            elif wall:
                uv = (uv[0]+2.0*(z-BOARD_Z), uv[1])
            uvs.data[li].uv = uv
        # High-density relief already smooth tangencies, no heavy effect
        # or smoothed drift across flat reference surfaces.
        poly.use_smooth = poly.normal.z > -0.999
    return ob

def pad(name, y, mat):
    # Elongated soft contact rail under the board. True rounded plan and
    # profile; top face mates the board bottom, footprint is flat at floor.
    rings=[]
    for z, halfx, halfy, r in [(0.,.047,.0054,.004),
                              (.00045,.049,.006,.0046),
                              (.0024,.049,.006,.0046),
                              (BOARD_Z,.047,.0054,.004)]:
        ring=[]
        for k,(cx,cy) in enumerate(((halfx-r,halfy-r),(-halfx+r,halfy-r),
                                      (-halfx+r,-halfy+r),(halfx-r,-halfy+r))):
            for j in range(7):
                a=(k+j/6.0)*pi/2
                ring.append((cx+r*cos(a),y+cy+r*sin(a),z))
        rings.append(ring)
    n=len(rings[0]); vv=[v for ring in rings for v in ring]
    ff=[tuple(reversed(range(n))),tuple(range(3*n,4*n))]
    for r in range(3):
        for i in range(n):
            j=(i+1)%n
            ff.append((r*n+i,r*n+j,(r+1)*n+j,(r+1)*n+i))
    ob=add_mesh(name,vv,ff,mat)
    uv=ob.data.uv_layers.new(name="Pad UV")
    for f in ob.data.polygons:
        for li in f.loop_indices:
            x,yy,z=ob.data.vertices[ob.data.loops[li].vertex_index].co
            t=(.5+x/.10,.5+(yy-y)/.014)
            if abs(f.normal.z)<.5:
                t=(t[0]+.02*(z/BOARD_Z)*f.normal.x,t[1]+.02*(z/BOARD_Z)*f.normal.y)
            uv.data[li].uv=t
        f.use_smooth=abs(f.normal.z)<.9
    return ob

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

def build(out):
    # No unwritten partial candidate is mistaken for a finalized revision.
    out.mkdir(parents=True, exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    clear()
    body=make_board(wood(out))
    rubber,_=material("Fog-sage matte non-slip silicone",(0.29,0.36,0.30),.63)
    feet=(pad("H301 upper silicone bearing rail",.075,rubber),
          pad("H301 lower silicone bearing rail",-.107,rubber))
    body["references"]=("Tosaryu cherry washboard for hand-wash scale and milled relief; "
                         "Columbus plain washboard for frame/relief separation.")
    body["design_note"]=("Original one-piece pale-cherry wash surface, varying-width cheeks, "
                         "open palm slot and two sage-silicone bearing rails. Not a fabrication recipe.")
    for ob in (body,)+feet:
        ob.select_set(True)
    bpy.context.view_layer.objects.active=body
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_image_format="AUTO",export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print("H301 "+fmt+" "+json.dumps(report))

def load(out,fmt):
    clear()
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")))
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")))
    return [ob for ob in bpy.context.scene.objects if ob.type=="MESH"]

def worldbvh(ob):
    me=ob.data
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices],
                               [tuple(p.vertices) for p in me.polygons])

def audit(out,fmt):
    obs=load(out,fmt)
    if len(obs)!=3:
        raise ValueError(f"{fmt}: expected three geometry parts, got {len(obs)}")
    parts={}
    bounds=np.array([tuple(ob.matrix_world @ v.co) for ob in obs for v in ob.data.vertices])
    lo,hi=bounds.min(axis=0),bounds.max(axis=0)
    if abs(lo[2])>2e-5 or not 0.118 < hi[0]-lo[0] < 0.139 or abs(hi[1]-lo[1]-LENGTH)>2e-4:
        raise ValueError(f"{fmt}: dimensions or ground schema drift: {(lo,hi)}")
    for ob in obs:
        me=ob.data
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if any(not e.is_manifold for e in bm.edges):
            raise ValueError(f"{fmt}: open or nonmanifold edges in {ob.name}")
        if any(f.calc_area()<1e-13 for f in bm.faces) or bm.calc_volume(signed=True)<=0.0:
            raise ValueError(f"{fmt}: degenerate face or reversed orientation in {ob.name}")
        uv=me.uv_layers.active
        if uv is None or any(not np.isfinite(tuple(x.uv)).all() for x in uv.data):
            raise ValueError(f"{fmt}: absent or invalid UV: {ob.name}")
        parts[ob.name]={"verts":len(bm.verts),"faces":len(bm.faces),
                        "volume_mm3":round(bm.calc_volume()*1e9,3)}
        bm.free()
    board=next(ob for ob in obs if "hardwood" in ob.name)
    nt=board.data.materials[0].node_tree
    packed=[n.image for n in nt.nodes if n.type=="TEX_IMAGE" and n.image and n.image.packed_file]
    if len({i.name for i in packed})<2 or any(tuple(i.size)!=(2048,2048) for i in packed):
        raise ValueError(f"{fmt}: wood PBR map packing/color or roughness lost")
    bv=worldbvh(board)
    def down(v,x,y):
        return v.ray_cast((x,y,.055),(0.,0.,-1.))[0]
    # Verify actual aperture over representative interior and verify both
    # rounded tips remain surrounded by material.
    for a in np.linspace(-.027,.027,9):
        for b in np.linspace(-.006,.006,5):
            if down(bv,float(a),SLOT_Y+float(b)) is not None:
                raise ValueError(f"{fmt}: hand aperture occluded")
    for x,y in [(-.041,SLOT_Y),(.041,SLOT_Y),(0,SLOT_Y-.011),(0,SLOT_Y+.011)]:
        if down(bv,x,y) is None:
            raise ValueError(f"{fmt}: open sides around hand aperture")
    lifts=[down(bv,0.0,float(y)).z for y in np.linspace(-.095,.053,95)]
    if not .0039 < max(lifts)-min(lifts) < .0065:
        raise ValueError(f"{fmt}: real relief depth lost")
    worst=0.0
    ground_error=0.0
    for ob,y in [(o,.075 if "upper" in o.name else -.107) for o in obs if o!=board]:
        foot=worldbvh(ob)
        for x in np.linspace(-.039,.039,9):
            x=float(x)
            pad_face=down(foot,x,y)
            lower=bv.ray_cast((x,y,0.001),(0.,0.,1.))[0]
            floor=foot.ray_cast((x,y,-.001),(0.,0.,1.))[0]
            if lower is None or pad_face is None or floor is None:
                raise ValueError(f"{fmt}: bearing rail missing under board")
            worst=max(worst,abs(lower.z-pad_face.z))
            ground_error=max(ground_error,abs(floor.z))
    if worst > .000015 or ground_error > .000015:
        raise ValueError(f"{fmt}: bearing rail air gap or ground drift")
    return dict(asset=ID,format=fmt,parts=parts,dimensions_mm=((hi-lo)*1000).round(3).tolist(),
                aperture_sample_rays=45,ripple_relief_mm=round((max(lifts)-min(lifts))*1000,3),
                bearing_samples=18,seat_gap_mm=round(worst*1000,4),
                ground_error_mm=round(ground_error*1000,4),wood_embedded_maps=len(packed))

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def render(out,fmt,view,size,samples):
    pic=out/(f"{fmt}-{view}-{size}.png")
    if pic.exists():
        raise FileExistsError(str(pic))
    obs=load(out,fmt)
    sc=bpy.context.scene
    if view=="back":
        from mathutils import Matrix
        turn=Matrix.Rotation(pi,4,"Y")
        lift=Matrix.Translation((0,0,.024))
        for ob in obs:
            ob.matrix_world=lift @ turn @ ob.matrix_world
    sc.render.engine="CYCLES"
    sc.cycles.samples=samples
    sc.cycles.use_denoising=True
    if sc.world is None:
        sc.world=bpy.data.worlds.new("Warm studio environment")
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.50,.48,.44,1)
    bg.inputs[1].default_value=.25
    # Discrete fallback only if present. No Blender preferences are saved.
    cyc=bpy.context.preferences.addons.get("cycles")
    if cyc:
        pr=cyc.preferences
        try:
            pr.compute_device_type="OPTIX"
            pr.refresh_devices()
            for d in pr.devices:
                d.use = d.type=="OPTIX"
            if any(d.use for d in pr.devices):
                sc.cycles.device="GPU"
        except (RuntimeError,TypeError):
            pass
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0005))
    base=bpy.context.object
    plaster,_=material("Warm off-white seamless studio",(.55,.53,.49),.81)
    base.data.materials.append(plaster)
    for name,loc,energy,diam,color in [
        ("warm soft key",(-.33,-.23,.46),25,.32,(1.,.92,.83)),
        ("neutral side fill",(.32,.04,.37),7,.28,(.89,.94,1.)),
        ("groove edge strip",(.06,.42,.27),11,.23,(1.,.97,.91))]:
        la=bpy.data.lights.new(name,"AREA")
        la.energy=energy;la.size=diam;la.color=color
        lob=bpy.data.objects.new(name,la);sc.collection.objects.link(lob)
        lob.location=loc;aim(lob,(0,0,.01))
    cam_data=bpy.data.cameras.new("Product camera")
    cam=bpy.data.objects.new("Product camera",cam_data)
    sc.collection.objects.link(cam);sc.camera=cam
    if view=="hero":
        pose=(.28,-.33,.43);look=(0,.001,.012);scale=.335
    elif view=="detail":
        pose=(.16,-.004,.25);look=(.012,.061,.014);scale=.153
    else:
        pose=(.23,-.30,.39);look=(0,0,.012);scale=.331
    cam.location=pose;aim(cam,look)
    cam_data.type="ORTHO";cam_data.ortho_scale=scale
    sc.render.resolution_x=size
    sc.render.resolution_y=round(size*.80)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    sc.render.filepath=str(pic)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"))
    ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","detail","back"),default="hero")
    ap.add_argument("--size",type=int,default=1280)
    ap.add_argument("--samples",type=int,default=52)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):
        raise ValueError("expected exclusive revision rNN")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file() or not (project/"assets"/"Studio").is_dir():
        raise ValueError("pass the actual local house-building project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.action=="build":
        build(out)
    elif a.action=="audit":
        print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not(256<=a.size<=4096 and 1<=a.samples<=256):
            raise ValueError("image size or sample count out of supported range")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
