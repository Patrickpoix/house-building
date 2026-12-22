"""H114 - "Sorrel Curve": hand-blown-style 750 mL wine decanter.
One continuous optical shell combining a broad low aeration bowl, a thick
recessed punt, shallow optical flutes, a hand sweep to the slender neck
and a softened, directionally lowered pour rim. No liquid, branding or props
in the deliverable. Liquid at the measured 750 mL level is a detail-shot prop.
Scale/use references:
https://stoelzle-lausitz.com/en/products/decanter-professional
https://www.lsa-international.com/products/wine-culture-wine-carafe
Original shape, not a reproduction of either product.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H114"
N=288
# z, x radius, y radius, offset x, glass flute lift, mouth pitch, lip sweep
OUT=[
 (7.5,0,0,0,0,0,0),(7.46,12,10.9,0,0,0,0),(7.0,25,23,0,0,0,0),
 (5.3,41,37.2,0,0,0,0),(3.6,54,48.85,0,0,0,0),
 (2.11,61,55.2,0,0,0,0),(.78,65.4,59.2,0,0,0,0),
 (0,67.2,61.1,0,0,0,0),(0,71.7,65.4,0,0,0,0),
 (.41,74.2,67.25,0,0,0,0),(1.36,77,69.5,0,0,0,0),
 (3.1,80.1,72,0,0,0,0),(5.7,83.98,75.90,0,.09,0,0),
 (9,89.3,81.05,0,.20,0,0),(13,94.2,85.2,0,.42,0,0),
 (18,98.2,88.5,0,.84,0,0),(25,101.25,91.4,0,1.12,0,0),
 (34,103.7,93.2,0,1.34,0,0),(44,104.3,93.8,0,1.44,0,0),
 (54,103.82,93.33,0,1.22,0,0),(63,101.6,91.6,.01,.95,0,0),
 (72,97.5,87.8,.07,.64,0,0),(82,90.1,80.76,.22,.24,0,0),
 (94,77,68.2,.94,.05,0,0),(105,60,53,2.6,0,0,0),
 (115,45.3,41,4.5,0,0,0),(125,33.7,30.8,7,0,0,0),
 (138,26,24.3,10.3,0,0,0),(151,22,21.3,14.5,0,0,0),
 (165,20,19.4,18.2,0,0,0),(180,20.1,19.2,20.3,0,.15,.02),
 (191,21.7,20.9,21.5,0,.46,.20),(202,24.6,23.4,22.1,0,1.12,.61),
 (211,27.7,26,22.7,0,2.00,1.01),(218,30.1,27.8,23.2,0,3.01,1.51),
 (221.38,31.1,28.6,23.38,0,3.43,1.77),(222.58,31.22,28.67,23.43,0,3.50,1.81),
 (223.26,30.85,28.36,23.45,0,3.50,1.81),(223.54,30.22,27.73,23.45,0,3.50,1.81),
]
INSIDE=[
 (223.44,29.22,26.68,23.45,0,3.50,1.79),(223.07,28.63,26.11,23.45,0,3.50,1.78),
 (222.41,28.47,25.94,23.44,0,3.49,1.76),(221.23,28.30,25.76,23.38,0,3.43,1.73),
 (218,27.4,25.15,23.2,0,3.01,1.49),(211,24.88,23.37,22.7,0,2.00,.99),
 (202,21.72,20.55,22.1,0,1.12,.60),(191,18.85,18.06,21.5,0,.46,.19),
 (180,17.3,16.37,20.3,0,.15,.02),(165,17.11,16.44,18.2,0,0,0),
 (151,19.13,18.36,14.5,0,0,0),(138,22.95,21.19,10.3,0,0,0),
 (125,29.55,27.09,7,0,0,0),(115,40.50,36.61,4.5,0,0,0),
 (105,53.5,47.30,2.6,0,0,0),(94,69.6,61.36,.94,0,0,0),
 (82,83.40,74.46,.22,0,0,0),(72,91.63,82.45,.07,0,0,0),
 (63,96.74,87.12,.01,0,0,0),(54,99.12,88.66,0,0,0,0),
 (44,99.71,89.27,0,0,0,0),(34,99.1,88.74,0,0,0,0),(25,96.19,86.37,0,0,0,0),
 (20,93.20,83.15,0,0,0,0),(16.7,88.59,78.64,0,0,0,0),
 (14.44,82.1,72.78,0,0,0,0),(12.58,70.8,62.82,0,0,0,0),
 (11.48,56.2,49.57,0,0,0,0),(11.18,44.2,38.61,0,0,0,0),
 (11.43,36.0,31.68,0,0,0,0),(12.53,26.3,23.14,0,0,0,0),
 (13.79,17.7,15.61,0,0,0,0),(14.67,9.1,8.0,0,0,0,0),(14.88,0,0,0,0,0,0)]
GLASS_IOR=1.507
GLASS_TINT=(.966,.883,.759)
GLASS_DIST=.116
WINE_TINT=(.88,.149,.249)

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    s=m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value=(*rgb,1)
    s.inputs["Roughness"].default_value=rough
    return m

def optical(name,ior,tint,distance,thickness,rough):
    mat=plain(name,(1,1,1),rough)
    tr=mat.node_tree
    shader=tr.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value=1.
    shader.inputs["IOR"].default_value=ior
    medium=tr.nodes.new("ShaderNodeVolumeAbsorption")
    medium.inputs["Color"].default_value=(*tint,1)
    medium.inputs["Density"].default_value=1./distance
    medium.location=(-300,-540)
    tr.links.new(medium.outputs[0],tr.nodes["Material Output"].inputs["Volume"])
    key="glTF Material Output"
    group=bpy.data.node_groups.get(key)
    if not group:
        group=bpy.data.node_groups.new(key,"ShaderNodeTree")
        group.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
        group.interface.new_socket(name="Thickness",in_out="INPUT",socket_type="NodeSocketFloat")
    target=tr.nodes.new("ShaderNodeGroup")
    target.node_tree=group
    target.inputs["Thickness"].default_value=thickness
    return mat

def refined(p):
    # Shape-preserving Hermite spline parameterized by control profile
    # arc length, so upper rim turns smoothly into the continuous wet wall.
    length=[math.dist(a[:4],b[:4]) for a,b in zip(p,p[1:])]
    slopes=[[(b[i]-a[i])/L for i in range(len(a))] for (a,b),L in zip(zip(p,p[1:]),length)]
    deriv=[slopes[0]]+[
        [0 if a*b<=0 else 2/(1/a+1/b) for a,b in zip(left,right)]
        for left,right in zip(slopes,slopes[1:])]+[slopes[-1]]
    out=[]
    for i,L in enumerate(length):
        n=max(1,math.ceil(L/2.25))
        y,z=p[i:i+2]
        r,s=deriv[i:i+2]
        for j in range(n):
            u=j/n
            o=2*u**3-3*u**2
            out.append(tuple((o+1)*a-o*b+(u**3-2*u**2+u)*L*k+(u**3-u**2)*L*l
                             for a,b,k,l in zip(y,z,r,s)))
    return out+p[-1:]

def bowl_rows():
    rows=[]
    for z,x,y,c,fl,tilt,reach in refined(OUT+INSIDE):
        if x==0:
            rows.append([(c,0,z)])
            continue
        row=[]
        for i in range(N):
            a=i*math.tau/N
            cp,sp=math.cos(a),math.sin(a)
            ripple=fl*((.5+.5*math.cos(16*a+.026*z+.22*math.sin(2*a)))**1.50-.32)
            asym=reach*.5*(1+cp)
            row.append((c+(x+ripple+asym)*cp,(y+ripple)*sp,
                        z-tilt*cp+.085*tilt*math.cos(2*a)))
        rows.append(row)
    return rows

def shell(name,rows,mat):
    vs,F,UV=[],[],[]
    rings=[]
    for row in rows:
        off=len(vs)
        vs.extend(tuple(c*.001 for c in p) for p in row)
        rings.append(list(range(off,len(vs))))
    n=max(map(len,rings))
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        z=rows[j][0][2]/242
        z1=rows[j+1][0][2]/242
        for k in range(n):
            g=(k+1)%n
            u,v=k/n,(k+1)/n
            if len(a)==1:
                f=(a[0],b[g],b[k]); uv=((.5*(u+v),z),(v,z1),(u,z1))
            elif len(b)==1:
                f=(a[k],a[g],b[0]); uv=((u,z),(v,z),(.5*(u+v),z1))
            else:
                f=(a[k],a[g],b[g],b[k]); uv=((u,z),(v,z),(v,z1),(u,z1))
            F.append(f); UV.append(uv)
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],F)
    check(not me.validate(),name+" mesh indices")
    me.update()
    me.materials.append(mat)
    L=me.uv_layers.new(name="Continuous blown section chart")
    for p,row in zip(me.polygons,UV):
        p.use_smooth=True
        for i,coords in zip(p.loop_indices,row):
            L.data[i].uv=coords
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    ignore=out.parent/".gitignore"
    if not ignore.exists():
        write_new(ignore,"*\n")
    check(ignore.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    mat=optical("H114 champagne tea optical glass",GLASS_IOR,GLASS_TINT,GLASS_DIST,.0034,.027)
    ob=shell("H114 - Sorrel Curve blown decanter",bowl_rows(),mat)
    ob["Working fill ML"]=750.
    ob["Pour direction"]="Lowest lip in +X. Broad bottom intended for aeration; +Z up in rest pose."
    ob["Reference"]="LSA Wine Culture and Stölzle Lausitz Professional, use and proportion only."
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H114 built; reopen native and GLB",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    opt=None
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        m=[v for v in bpy.data.materials if v.name.startswith("H114 champagne")]
        check(len(m)==1 and m[0].use_nodes,"Optical material must stay editable")
        nt=m[0].node_tree
        bs=nt.nodes["Principled BSDF"]
        va=[n for n in nt.nodes if n.type=="VOLUME_ABSORPTION"]
        check(len(va)==1 and any(l.from_node==va[0] and l.to_socket.name=="Volume" for l in nt.links),
              "Real glass absorption node with a closed optical solid")
        opt=dict(ior=bs.inputs["IOR"].default_value,
                 transmission=bs.inputs["Transmission Weight"].default_value,
                 absorption_distance_m=1/va[0].inputs["Density"].default_value,
                 tint_rgb=list(va[0].inputs["Color"].default_value[:3]))
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==1 and len(doc["meshes"])==1,"GLB with only the decanter glass")
        ex=doc["materials"][0].get("extensions",{})
        keys={"KHR_materials_transmission","KHR_materials_ior","KHR_materials_volume"}
        check(keys<=set(ex),"Transmission, IOR and volume must actually be exported")
        ve=ex["KHR_materials_volume"]
        opt=dict(ior=ex["KHR_materials_ior"]["ior"],transmission=ex["KHR_materials_transmission"]["transmissionFactor"],
                 absorption_distance_m=ve["attenuationDistance"],tint_rgb=ve["attenuationColor"],
                 thickness_factor_m=ve["thicknessFactor"])
        check(.00335<opt["thickness_factor_m"]<.00345,"GLB optical medium thickness")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    check(abs(opt["ior"]-GLASS_IOR)<.001 and opt["transmission"]>.995 and
          abs(opt["absorption_distance_m"]-GLASS_DIST)<.002 and len(opt["tint_rgb"])==3,
          "Equivalent optical settings across both formats")
    sc=bpy.context.scene
    check(len(sc.objects)==1 and sc.objects[0].type=="MESH","Only editable optical shell")
    return sc,opt

def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        bm.normal_update()
        check(all(e.is_manifold for e in bm.edges),ob.name+" must be manifold")
        check(all(f.calc_area()>1.e-13 for f in bm.faces),ob.name+" degeneracy")
        check(bm.calc_volume(signed=True)>0 and bool(ob.data.uv_layers),ob.name+" positive closed UV solid")
        unseen=set(bm.verts)
        chunks=[]
        while unseen:
            seed=unseen.pop()
            todo=[seed]
            size=0
            while todo:
                v=todo.pop()
                size+=1
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in unseen:
                        unseen.remove(w)
                        todo.append(w)
            chunks.append(size)
        coords=[v.co for v in bm.verts]
        stats=dict(faces=len(bm.faces),uv_seam_edges_before_weld=raw,bodies=len(chunks),
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),
                   lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        return BVHTree.FromBMesh(bm),stats
    finally:
        bm.free()

def hit(tree,x,y,z,direction):
    _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,z*.001)),Vector(direction),1.)
    check(d is not None,f"Missing glass surface at {x:.3f},{y:.3f},{z:.3f}, dir={direction}")
    return d*1000

def samples(n,phase=0.):
    return [(math.cos(phase+k*math.tau/n),math.sin(phase+k*math.tau/n)) for k in range(n)]

def axis_x(z):
    for a,b in zip(OUT,OUT[1:]):
        if a[0]<=z<=b[0] and b[0]>=20. and b[0]-a[0]>0:
            f=(z-a[0])/(b[0]-a[0])
            return (1-f)*a[3]+f*b[3]
    return 0. if z<20. else 23.45

def depth_radius(tree,z,t):
    u,v=t
    return hit(tree,axis_x(z),0,z,(u,v,0))

def bounds_area(tree,z,A):
    R=[depth_radius(tree,z,t) for t in A]
    return .5*math.sin(math.tau/len(A))*sum(a*b for a,b in zip(R,R[1:]+R[:1])),R

def fill(tree):
    # Signed liquid depth from the actual uneven punt, then integrate
    # actual cavity section areas in 1 mm slices. Report sampling scale.
    A=samples(120)
    level=16.2
    _,radii=bounds_area(tree,level,A)
    n=1.9
    volume=0.
    accepted=0
    for i in range(-46,47):
        for j in range(-42,43):
            x,y=i*n,j*n
            a=(math.atan2(y,x)%math.tau)*len(A)/math.tau
            idx=int(a)
            f=a-idx
            bound=radii[idx]*(1-f)+f*radii[(idx+1)%len(A)]
            if math.hypot(x,y) < bound-.07:
                depth=hit(tree,x,y,level,(0,0,-1))
                volume+=depth*n*n
                accepted+=1
    start=volume/1000.
    for j in range(59):
        z=level+j
        area,R=bounds_area(tree,z+.5,A)
        dh=area/1000.
        if volume/1000.+dh>=750:
            final_z=z+(750-volume/1000.)/dh
            return final_z,area/100.,start,len(A),accepted
        volume+=dh*1000.
    raise RuntimeError("750 mL level must fit well below the neck")

def fit(sc):
    ob=sc.objects[0]
    tree,m=surface(ob)
    dim=[b-a for a,b in zip(m["lo_mm"],m["hi_mm"])]
    check(208.<dim[0]<212. and 187.<dim[1]<191. and 227.<dim[2]<228.,
          f"Decanter silhouette dimensions: {dim}")
    check(m["bodies"]==1,"Continuous hollow closed optical body")
    gr=[-4+hit(tree,69.4*x,63.2*y,-4,(0,0,1)) for x,y in samples(96)]
    check(max(map(abs,gr))<.018,"A level glass support annulus")
    ctr=20.5
    bore=[]
    for rr in (0,3,7,9):
        for a,b in samples(12):
            bore.append(232-hit(tree,ctr+rr*a,rr*b,232,(0,0,-1)))
    check(11.13<min(bore) and max(bore)<15.0,"Open swept neck must reach an actual interior punt")
    centre_floor=20-hit(tree,0,0,20,(0,0,-1))
    center_outer=-4+hit(tree,0,0,-4,(0,0,1))
    check(7.30<centre_floor-center_outer<7.45,"Recessed solid punt, not a planar bottle floor")
    tms=[]
    sliceA=samples(48,.05)
    for z in (20.,28.,38.,48.,56.,66.,75.,85.,95.,104.,113.,122.,132.,144.,156.,168.,182.,196.,207.,214.):
        cx=axis_x(z)
        for u,v in sliceA:
            x=hit(tree,cx,0,z,(u,v,0))
            y=hit(tree,cx+(x+.025)*u,(x+.025)*v,z,(u,v,0))
            tms.append((z,y+.025))
    check(min(w for _,w in tms)>2.47 and max(w for _,w in tms)<12.,
          f"Actual glass wall gauge out of bounds {min(tms,key=lambda a:a[1])}, {max(tms,key=lambda a:a[1])}")
    throat=[depth_radius(tree,168,t) for t in sliceA]
    check(31.9<2*min(throat)<34.2,"Visible and physically clear throat")
    carrier_z,harea,stock,n,np=fill(tree)
    check(39.5<carrier_z<46.5 and 265<harea<287,f"Broad, shallow 750 mL service plane: {carrier_z}, {harea}")
    plus=232-hit(tree,54.5,0,232,(0,0,-1))
    minus=232-hit(tree,-7,0,232,(0,0,-1))
    check(minus-plus>6.0,"Directionally lowered pour side on the fire-polished rim")
    return tree,dict(dimensions_mm=[round(x,3) for x in dim],mesh=m,
                     centre_punt_glass_mm=round(centre_floor-center_outer,3),
                     down_bore_rays=len(bore),ground_rays=len(gr),
                     wall_gauge_samples=len(tms),wall_minmax_mm=[round(min(w for _,w in tms),3),
                     round(max(w for _,w in tms),3)],min_swept_throat_diameter_mm=round(2*min(throat),3),
                     lowest_directional_lip_delta_mm=round(minus-plus,3),
                     volume_fill_mL=750,fill_z_mm=round(carrier_z,4),fill_surface_area_cm2=round(harea,3),
                     basal_liquid_mL=round(stock,3),basal_grid_pitch_mm=1.9,basal_cells_sampled=np,
                     cross_angles_at_fill=n,limitations="Geometric capacity and glass fit only, not fluid flow, breakage or a food-contact certification.")

def audit(out,mode,record=True):
    sc,optic=load(out,mode)
    tree,fit_report=fit(sc)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit_report,"optical_material":optic}
    if record:
        write_new(out/f"h114-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H114 QA",json.dumps(qa),flush=True)
    return sc,tree,qa

def witness(tree,h):
    # Fit render liquid close to the actual glass, never export it. Tiny
    # positive interior clearance avoids overlapping dielectric surfaces.
    A=samples(N)
    mat=optical("Temporary clear garnet fill witness",1.348,WINE_TINT,.058,.045,.024)
    start=16.2
    P=[depth_radius(tree,start,t)-.16 for t in A]
    rows=[[(0,0,20-hit(tree,0,0,20,(0,0,-1))+.12)]]
    for f in (.17,.32,.46,.61,.77,.90,1.0):
        row=[]
        for (u,v),r in zip(A,P):
            x,y=f*r*u,f*r*v
            z=19-hit(tree,x,y,19,(0,0,-1))+.12
            row.append((x,y,z))
        rows.append(row)
    for z in [17.5+i*1.45 for i in range(max(1,math.ceil((h-18)/1.45))) if 17.5+i*1.45<h-.4]+[h-.26,h]:
        r=[depth_radius(tree,z,t)-(.12 if z<h-.2 else .26) for t in A]
        rows.append([(axis_x(z)+v*u,v*w,z) for (u,w),v in zip(A,r)])
    rows.append([(axis_x(h),0.,h)])
    return shell("Temporary measured wine-colour witness",rows,mat)

def render(out,mode,view,dev,size,samples_n):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,tree,result=audit(out,mode,record=False)
    if view=="detail":
        witness(tree,result["actual_fit"]["fill_z_mm"])
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00011))
    bpy.context.object.data.materials.append(plain("Temporary muted cream limestone stage",(.291,.252,.206),.69))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.45,.47,.52,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.22
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.30,-.12,.32),70,.17,.52,(1,.957,.885)),
        ((.30,.24,.25),78,.13,.45,(.91,.951,1)),
        ((-.11,.19,.41),65,.37,.19,(1,.96,.92)),
        ((.14,-.32,.18),20,.20,.29,(.91,.959,1))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.113))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.009,0,.115),(.236,-.494,.201),.361),
        "detail": ((.008,0,.103),(-.209,-.511,.185),.348),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples_n
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=15
    scene.cycles.transmission_bounces=10
    scene.cycles.volume_bounces=3
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.22
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h114-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H114 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()
