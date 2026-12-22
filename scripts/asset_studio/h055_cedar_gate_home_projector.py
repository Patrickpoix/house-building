"""H055 • Cedar Gate original tabletop front-projection home cinema projector.
Function references only — distinct industrial design, not reverse-engineered:
https://www.benq.com/en-us/projector/cinema/ht2060.html
https://files.support.epson.com/docid/cpd6/cpd62284/helpcontents.html
This is an unpowered visualization. Lens elements, ports and feet are actual shapes;
aspect-ratio demonstration is photo-only, not an optical, electrical or cooling model.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle
from h038_loam_room_thermostat import skin

ID="H055"
REFS=("https://www.benq.com/en-us/projector/cinema/ht2060.html",
      "https://files.support.epson.com/docid/cpd6/cpd62284/helpcontents.html")
CX=-89.
CZ=52.75
FAS="Recessed_copper_lens_fascia_with_true_pierced_barrel_opening"
EX="Twelve_independent_through_exhaust_passages_in_front_face"
IN="Separate_side_inlet_with_eight_through_passages"
REAR="Rear_panel_with_five_independent_recessed_connector_passages"
TOP="Tawny_olive_cover_with_real_separate_zoom_and_focus_slots"
FRONTGLASS="Front_green_blue_coated_convex_projection_element"
MIDGLASS="Middle_separate_positive_curvature_element"
REARGLASS="Rear_separate_negative_center_projection_element"
FOCUS="Physically_open_true_knurled_focus_ring"
ZOOM="Physically_open_bronze_zoom_drum_and_separate_thumb_index"
EXCELLS=tuple(-15.2+i*14.13 for i in range(13))
EXHOLES=tuple(((EXCELLS[i]+EXCELLS[i+1])*.5,58.2,3.48,18.87,2.66) for i in range(12))
INCELLS=tuple(-98.18+i*24.32 for i in range(9))
INHOLES=tuple(((INCELLS[i]+INCELLS[i+1])*.5,48.5,5.55,15.83,3.21) for i in range(8))
PORTBOUNDS=(-160.,-94.,-52.,-17.6,14.2,160.)
PORTS=((-123.,49.,12.63,8.92,2.82),(-72.,49.,9.48,3.83,1.59),
       (-35.,49.,9.48,3.83,1.59),(-1.7,49.,7.92,4.43,1.1),(56.,49.,3.95,3.95,3.95))
SLOTS=((-108.,54.1,7.98,22.35,5.21),(-68.6,54.1,7.95,22.35,5.23))
FEET=((-115.,65.,"L"),(115.,65.,"R"),(0.,-78.,"Rear"))
EXPECTED=52

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","lens","rear","base","screen","focus"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a


def xz(x,z,d):return x,d,z
def yz(y,z,d):return d,y,z

def geom(c,n,v,f,uv,m,frame=None):
    if frame is not None:v=[frame(*p) for p in v]
    return solid(n,v,f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def apertures(c,n,limits,holes,lo,hi,vert,m,fn=None,steps=20):
    return geom(c,n,*skin(limits,holes,lo,hi,vert,steps=steps),m,fn)

def turned(c,n,pr,m,xy=(0.,0.),frame=None,loop=False,seg=84,knurl=None,freq=54):
    if knurl is None:knurl={}
    v=[];f=[];u=[]
    for j,(r,z) in enumerate(pr):
        for i in range(seg):
            t=i*math.tau/seg
            a=r+knurl.get(j,0.)*(.5+.5*math.cos(freq*t))
            v.append((xy[0]+a*math.cos(t),xy[1]+a*math.sin(t),z))
    for j in range(len(pr) if loop else len(pr)-1):
        a=j*seg;b=(j+1)%len(pr)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i))
            u.append(((i/seg,j/len(pr)),((i+1)/seg,j/len(pr)),((i+1)/seg,(j+1)/len(pr)),(i/seg,(j+1)/len(pr))))
    q=len(f)
    if not loop:
        for face in (tuple(range(seg-1,-1,-1)),tuple(range((len(pr)-1)*seg,len(pr)*seg))):
            f.append(face);u.append([(.5+(v[i][0]-xy[0])/141.,.5+(v[i][1]-xy[1])/141.) for i in face])
    o=geom(c,n,v,f,u,m,frame)
    for p in o.data.polygons:p.use_smooth=p.index<q
    return o

def contour(c,n,rows,m):
    v=[];f=[];uv=[]
    for w,h,r,z in rows:v.extend((x,y,z) for x,y in rounded(-w,w,-h,h,r))
    k=len(v)//len(rows)
    for i in range(len(rows)-1):
        a=i*k;b=a+k
        for j in range(k):
            q=(j+1)%k
            f.append((a+j,a+q,b+q,b+j));uv.append(((j/k,i/8.),((j+1)/k,i/8.),
                                                  ((j+1)/k,(i+1)/8.),(j/k,(i+1)/8.)))
    for a in (tuple(range(k-1,-1,-1)),tuple(range((len(rows)-1)*k,len(rows)*k))):
        f.append(a);uv.append([(.5+v[j][0]/354.,.5+v[j][1]/251.) for j in a])
    o=geom(c,n,v,f,uv,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def multiple(c,n,contours,m,frame=None):
    v=[];f=[];uv=[]
    for p,a,b in contours:
        vv,ff,uu=blank(p,flat(a),flat(b));k=len(v)
        v.extend(vv);f.extend(tuple(k+j for j in face) for face in ff);uv.extend(uu)
    return geom(c,n,v,f,uv,m,frame)

def materials():
    housing=mat("H055 muted olive flax textured shell",.555,(.292,.291,.215),.13)[0]
    copper=mat("H055 dark tan bronze lens surround",.402,(.348,.204,.120),.68)[0]
    dark=mat("H055 graphite green cooler and optics black",.572,(.075,.092,.073),.31)[0]
    steel=mat("H055 naturally dulled copper-gray shield metal",.419,(.347,.313,.241),.73)[0]
    grip=mat("H055 quiet black silicone table interfaces",.792,(.054,.058,.049))[0]
    glass=[]
    for n,col,ior,tf,rough in (("front pale jade anti-glare glass",(.729,.843,.810),1.487,.97,.05),
         ("middle amber shift lens",(.934,.832,.699),1.517,.98,.042),("rear calm blue optics",(.776,.841,.927),1.514,.98,.054)):
        m,b=mat("H055 "+n,rough,col);b.inputs["Transmission Weight"].default_value=tf;b.inputs["IOR"].default_value=ior
        glass.append(m)
    return housing,copper,dark,steel,grip,*glass

def case(c,m):
    housing,copper,dark,steel,grip,*_=m
    contour(c,"Raised_olive_warm_cast_base",
            ((154.3,104.11,13.83,10.79),(158.3,108.2,14.72,11.83),
             (162.21,111.14,13.97,14.32),(165.12,113.8,15.62,18.48),
             (165.52,113.1,15.32,22.9)),housing)
    contour(c,"Thin_lap_join_and_underside_dark_structural_tub",((154.36,100.3,13.0,18.24),
            (161.44,108.65,14.01,21.93),(164.3,111.34,13.02,25.1)),dark)
    apertures(c,TOP,(-165.7,-89.3,165.7),SLOTS,88.71,95.31,(-113.76,113.76),housing,steps=25)
    rr(c,"A_subflush_two_slider_track_well", -88.3,53.25,37.9,25.97,7.,83.92,86.63,dark)
    for i,(x,y,w,h,r) in enumerate(SLOTS):
        n="Focus" if i==0 else "Zoom"
        rr(c,n+"_actual_recentering_long_track_support",x,y,6.89,21.86,3.81,85.81,88.31,steel)
        rr(c,n+"_recessed_active_slide_control",x,y+(-6.4 if i==0 else 6.18),5.71,6.87,2.66,88.14,96.12,dark)
        p=[]
        sy=y+(-6.4 if i==0 else 6.18)
        for j in range(3):
            p.append((rounded(x-2.93,x+2.93,sy-2.33+j*2.31,sy-1.19+j*2.31,.48),96.08,96.54))
        multiple(c,n+"_real_three_tactile_slider_ridges",p,steel)
    rr(c,"Discrete_oval_mode_and_power_buttons_module",48.,-36.,37.33,17.81,10.37,94.93,96.62,dark)
    for i,x in enumerate((26.8,48.,69.2)):
        turned(c,"Top_actual_secondary_press_control_"+str(i+1),((4.87,96.07),(5.54,96.72),
               (5.52,97.51),(4.81,98.03)),steel,(x,-36.),seg=56)
    # Large opposite-side dark inlet is an actual pierced wall, not a textured imitation.
    apertures(c,IN,INCELLS,INHOLES,-165.18,-160.84,(21.91,89.14),dark,yz,steps=15)
    rr(c,"Positive_side_independent_soft_case_panel",0.,55.,109.,34.,8.95,160.13,165.31,housing,yz)
    rr(c,"Matte_internal_inlet_filter_plane",-.13,48.51,100.44,21.18,4.17,-151.91,-149.08,grip,yz)

def fascia(c,m):
    housing,copper,dark,steel,grip,g1,g2,g3=m
    apertures(c,FAS,(-160.08,-15.26),((CX,CZ,35.98,35.98,35.98),),109.23,116.12,(16.31,89.12),copper,xz,steps=30)
    apertures(c,EX,EXCELLS,EXHOLES,107.9,114.94,(20.52,89.44),dark,xz,steps=14)
    rr(c,"Warm_olive_separate_wrapping_front_end_rail",159.77,55.2,5.89,34.52,
       2.63,106.66,114.82,housing,xz)
    parts=[]
    for x,z,w,h,r in EXHOLES:
        parts.append((rounded(x-3.88,x+3.88,z-19.35,z+19.35,2.3),99.64,101.13))
    multiple(c,"Twelve_actual_internal_angled_dark_cooling_vanes",parts,steel,
             lambda x,z,d:(x+.062*(z-58.2),d-.083*(z-58.2),z))
    rr(c,"Copper_front_darkened_IR_receiver",126.28,28.69,9.8,3.34,2.6,114.36,115.23,grip,xz)
    xy=(CX,CZ)
    turned(c,"Fixed_recessed_anodized_optical_barrel",((33.75,96.52),(35.83,99.25),(35.85,109.52),
           (36.03,114.26),(34.95,117.19),(33.67,117.67),(29.31,117.67),(28.58,116.17),
           (28.54,105.71),(28.25,101.36),(26.65,99.77),(26.65,96.71)),dark,xy,xz,True)
    turned(c,FOCUS,((30.53,113.44),(32.43,113.71),(32.76,114.33),(32.77,121.38),
           (32.19,122.06),(28.93,122.06),(28.32,121.31),(28.31,114.51),(29.32,113.56)),
           copper,xy,xz,True,seg=216,knurl={1:.14,2:.51,3:.51,4:.12},freq=54)
    turned(c,ZOOM,((29.99,105.),(31.95,106.31),(31.95,111.85),(30.93,112.47),
          (29.05,112.49),(28.64,111.75),(28.63,105.56)),steel,xy,xz,True)
    turned(c,FRONTGLASS,((2.12,111.15),(9.96,110.98),(18.86,110.34),(25.6,109.8),(28.3,109.58),
           (29.05,110.47),(29.04,112.51),(27.62,113.46),(24.89,114.04),(16.36,115.29),
           (8.87,115.95),(3.07,116.29)),g1,xy,xz,seg=132)
    turned(c,MIDGLASS,((4.31,104.65),(13.09,104.77),(22.6,105.09),(27.01,105.89),
           (28.29,106.17),(28.24,107.6),(26.68,108.27),(19.0,109.35),(10.5,109.78),
           (3.34,109.91)),g2,xy,xz,seg=104)
    turned(c,REARGLASS,((3.31,98.77),(13.19,99.06),(20.39,99.51),(25.49,100.46),
           (27.35,101.46),(27.61,103.57),(26.04,104.31),(17.1,103.82),(10.1,103.38),
           (3.06,103.19)),g3,xy,xz,seg=96)
    turned(c,"Physical_mid_optics_thin_compression_seat",((27.34,105.83),(28.6,105.83),
           (28.67,106.54),(28.56,107.22),(27.82,107.22),(27.34,106.71)),dark,xy,xz,True,seg=84)
    turned(c,"Physical_rear_optics_internal_stepped_seat",((26.49,101.89),(28.42,101.89),
           (28.42,102.86),(28.26,103.39),(27.01,103.39),(26.49,102.71)),dark,xy,xz,True,seg=84)
    flatpart(c,"Central_deep_optical_well_occlusion_panel",circle(*xy,28.71,72),94.33,96.25,dark,xz)

def ports(c,m):
    housing,copper,dark,steel,grip,*_=m
    apertures(c,REAR,PORTBOUNDS,PORTS,-115.22,-109.2,(20.91,90.41),dark,xz,steps=19)
    for x,z,w,h,r in PORTS:
        suffix=f"{x:+.1f}".replace("+","P").replace("-","M").replace(".","_")
        if x==56.:
            turned(c,"Separate_ring_for_recessed_audio_Jack",
                   ((3.11,-114.02),(3.61,-113.43),(3.61,-106.06),(3.09,-105.72),
                    (2.22,-105.72),(2.17,-106.08),(2.17,-113.43),(2.43,-114.02)),steel,(x,z),xz,True,seg=64)
            flatpart(c,"Audio_well_closed_at_actual_depth",circle(x,z,2.7,36),-102.13,-100.84,grip,xz)
            continue
        k=((-w-1.,-h-.79),(-w-1.,-.1),(-w+.62,h+.88),(w-.62,h+.88),(w+1.,-.1),
           (w+1.,-h-.79))
        # Deep metal cheeks and inset body leave an actual backward-facing port opening.
        parts=(
            (rounded(x-w-.23,x+w+.23,z-h-.66,z-h+.18,.31),-112.81,-104.61),
            (rounded(x-w-.23,x+w+.23,z+h-.18,z+h+.66,.31),-112.81,-104.61),
            (rounded(x-w-.31,x-w+.87,z-h+.16,z+h-.16,.36),-112.81,-104.61),
            (rounded(x+w-.87,x+w+.31,z-h+.16,z+h-.16,.36),-112.81,-104.61))
        multiple(c,"Four_physical_recessed_shield_rails_"+suffix,parts,steel,xz)
        rr(c,"Closed_port_well_inner_seat_"+suffix,x,z,w-.2,h-.25,min(2.75,h-.5),
           -103.07,-100.45,grip,xz)
        pegs=[]
        if x==-123.:
            for xx,zz in ((x-5.72,z-.83),(x+5.72,z-.83),(x,z+4.7)):
                pegs.append((rounded(xx-1.13,xx+1.13,zz-.79,zz+.79,.57),-109.91,-102.18))
        else:
            nx=5 if x!=-1.7 else 4
            for j in range(nx):
                xx=x+(j-(nx-1)*.5)*2.13;zz=z-.92
                pegs.append((rounded(xx-.44,xx+.44,zz-.25,zz+.25,.19),-110.49,-102.73))
        multiple(c,"Independent_illustrative_recessed_contact_tongues_"+suffix,pegs,copper,xz)

def support(c,m):
    housing,copper,dark,steel,grip,*_=m
    for x,y,n in FEET:
        turned(c,n+"_isolating_foot_pad",((13.31,0.),(14.19,.5),(14.68,1.4),(14.67,3.38),
             (13.61,4.78),(12.49,5.01)),grip,(x,y),seg=96)
        turned(c,n+"_individual_level_adjustment_spindle",((7.18,3.81),(8.48,4.38),(8.93,5.31),
             (8.63,6.04),(8.63,7.21),(8.92,7.62),(8.55,8.29),(8.55,9.42),(8.9,9.91),
             (8.5,10.49),(8.5,11.49),(8.83,11.92),(8.47,12.7),(8.47,13.97),
             (8.21,14.67),(7.82,15.01)),steel,(x,y),seg=84)

def product(c,m):
    case(collection("01 • Table case, two controls and real side inlet",c),m)
    fascia(collection("02 • Optical train, offset lens and true exhaust",c),m)
    ports(collection("03 • Rear media and power connector wells",c),m)
    support(collection("04 • Three individually editable tabletop levelers",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H055 Cedar Gate • original home movie projector",sc.collection)
    c["references"]=list(REFS);c["scope"]="Unpowered visualization, rear port types illustrative. Optical path and cooling geometry are not simulations."
    product(c,materials());bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None


def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} mismatch against {EXPECTED}; no photo props belong to asset")
    rows=[];topos={FAS:0,EX:-22,IN:-14,REAR:-8,TOP:-2,FOCUS:0,ZOOM:0}
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            pmin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or vol<=0. or not o.data.uv_layers or pmin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={pmin}, UV={len(o.data.uv_layers)}")
            if n in topos and len(bm.verts)-len(bm.edges)+len(bm.faces)!=topos[n]:
                raise ValueError(n+": wrong actual passage count")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    mouths=[]
    for n,positions,fn,dr,lim in (
        (EX,EXHOLES,lambda p:(p[0]+.11,123.,p[1]+.21),(0.,-1.,0.),18.),
        (IN,INHOLES,lambda p:(-173.,p[0]+.15,p[1]+.14),(1.,0.,0.),16.),
        (REAR,PORTS,lambda p:(p[0]+.15,-122.,p[1]+.24),(0.,1.,0.),16.),
        (TOP,SLOTS,lambda p:(p[0]+.23,p[1]+.18,100.),(0.,0.,-1.),16.)):
        for p in positions:
            if cast(obs[n],fn(p),dr,lim) is not None:raise ValueError(n+": opening blocked")
        mouths.append(len(positions))
    for n,y0 in ((FRONTGLASS,116.29),(MIDGLASS,109.91),(REARGLASS,103.19)):
        q=cast(obs[n],(CX+.24,128.,CZ+.19),(0.,-1.,0.),36.)
        if q is None:raise ValueError("missing coaxial projection element")
        close(q[1],y0,.07,n+" real lens apex")
    if cast(obs[FAS],(CX+.17,128.,CZ+.16),(0.,-1.,0.),24.) is not None:
        raise ValueError("front optical axis is not actually open")
    for x,y,n in FEET:
        q=cast(obs[n+"_isolating_foot_pad"],(x+.22,y+.13,-6.),(0.,0.,1.),10.)
        if q is None:raise ValueError("actual leveling foot must carry footprint")
        close(q[2],0.,.045,"physical table datum for leveling pad")
    return {"format":label,"passed":True,"parts":rows,"actual_exhaust_intake_port_and_top_openings":mouths,
            "coaxial_lens_elements":3,"three_actual_feet_at_table":True,"visual_model_only":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in mats]
        if sum(x>.94 for x in trs)!=3 or len(q.get("meshes",[]))!=EXPECTED:
            raise ValueError("GLB lens properties or part count")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        if "KHR_lights_punctual" in q.get("extensionsUsed",[]):raise ValueError("demo light must not ship")
        d["glb_independent_three_optical_materials"]=True
    print("H055 QA "+json.dumps(d),flush=True)

def movie(c):
    # An original scenographic 16:9 projected-frame witness, not optically generated
    # by the asset. The stylized scene uses native geometry and lighting materials.
    x0=CX;z0=505.;base=1475.;w=768.;h=432.
    def p(n,points,d,m):
        return flatpart(c,"Photo only "+n,[(x+x0,z+z0) for x,z in points],d,d+.44,m,xz)
    def ink(n,colour,power):
        m,b=mat("Photo only "+n,.83,colour)
        b.inputs["Emission Color"].default_value=(*colour,1.)
        b.inputs["Emission Strength"].default_value=power
        return m
    rim,_=mat("Photo only matte charcoal masking",.84,(.049,.061,.064))
    sky=ink("hand-designed still sky",(.19,.279,.316),.80)
    sun=ink("soft tangerine moon",(.85,.432,.249),.97)
    mountain=ink("matte distant cinematic mountain",(.128,.192,.227),.73)
    mid=ink("darker foliage mountain",(.067,.129,.151),.63)
    lake=ink("sapphire river",(.119,.213,.257),.73)
    near=ink("blue-black vignette shore",(.051,.102,.125),.68)
    cloud=ink("soft lights over water",(.406,.318,.264),.78)
    rr(c,"Photo only dark border 16 by 9",
       x0,z0,w+12.,h+12.,5.,base-1.3,base+5.42,rim,xz)
    rr(c,"Photo only original widescreen film sky",
       x0,z0,w,h,3.,base-2.11,base-1.3,sky,xz)
    p("cinematic moon",circle(436.,213.,121.3,112),base-2.85,sun)
    p("long high sunset ribbon",rounded(-657.,-29.,132.,145.,4.89),base-2.74,cloud)
    p("mountain backdrop incline",
      ((-767.,-353.),(-767.,-9.1),(-645.,125.),(-523.,179.),(-439.,109.),(-297.,28.),
       (-187.,65.),(-6.,209.),(101.,232.),(207.,124.),(336.,42.),(517.,84.),(619.,125.),(767.,33.),(767.,-352.)),
       base-3.44,mountain)
    p("wooded side ridge",
      ((-767.,-377.),(-767.,-69.),(-645.,-15.),(-573.,24.),(-492.,46.),(-394.,8.),
       (-218.,-22.),(-50.,-140.),(46.,-158.),(183.,-95.),(358.,2.),(506.,25.),
       (678.,-32.),(767.,-9.),(767.,-378.)),base-4.21,mid)
    p("still lake cinematic foreground",
      ((-767.,-431.),(-767.,-200.),(-634.,-201.),(-495.,-220.),(-284.,-186.),(-54.,-179.),
       (163.,-166.),(373.,-165.),(525.,-189.),(658.,-228.),(767.,-206.),(767.,-431.)),base-4.79,lake)
    p("closer silhouette of the shore",
      ((-767.,-431.),(-767.,-335.),(-632.,-333.),(-521.,-319.),(-409.,-295.),(-311.,-327.),
       (-214.,-359.),(-31.,-380.),(157.,-362.),(300.,-333.),(478.,-313.),(601.,-322.),
       (767.,-384.),(767.,-431.)),base-5.11,near)
    for i,(xl,xr,z) in enumerate(((258.,649.,-282.),(318.,604.,-253.),(282.,663.,-293.),(344.,627.,-230.))):
        p("warm moon reflection trace "+str(i),rounded(xl,xr,z,z+1.67,.43),base-5.16,cloud)

def stage(sc,view):
    c=collection("Photo only • table room and original widescreen demonstration",sc.collection)
    desk,_=mat("Photo only • walnut-brown reflection counter",.759,(.188,.145,.109))
    wall,_=mat("Photo only • muted blue-green wall mineral",.846,(.098,.139,.155))
    coat_rect(c,"Photo only table surface",-968.,968.,-687.,611.,-28.,-.14,desk,r=11.39,ed=0.)
    if view=="screen":
        coat_rect(c,"Photo only theater wall",-1870.,1870.,1479.,1502.,-520.,1470.,wall,r=10.96,ed=0.)
        movie(c)
    else:
        a,b=(417.,439.) if view in ("rear","base") else (-462.,-441.)
        coat_rect(c,"Photo only shadowed slate wall",-1200.,1200.,a,b,-32.,860.,wall,r=11.5,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="base":
        q=[o for o in sc.objects if o.type=="MESH"]
        m=Matrix.Rotation(math.radians(-127.),4,"X")
        low=min((m@o.matrix_world@v.co).z for o in q for v in o.data.vertices)
        m=Matrix.Translation(Vector((0.,-.018,.00058-low)))@m
        for o in q:o.matrix_world=m@o.matrix_world
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=13;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.895 if a.view=="screen" else .77))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.17
    sc.world=bpy.data.worlds.new("Photo only • dim movie room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.451,.524,.563,1.)
    bg.inputs["Strength"].default_value=.135 if a.view=="screen" else .36
    measure=.52 if a.view=="screen" else 1.
    if a.view=="rear":measure=.91
    for label,p,w,ws,hs,col,look in (
        ("Warm raked housing key",(-.198,.218,.284),12.46,.163,.205,(1.,.866,.726),(-.036,.02,.066)),
        ("Narrow cool triplet lens reflection",(.115,.216,.123),4.4,.069,.094,(.785,.927,1.),(-.089,.113,.054)),
        ("Soft key for true rear ports",(.108,-.232,.263),10.13,.193,.167,(.976,.901,.808),(.016,-.092,.07)),
        ("Soft feet fill",(-.253,-.13,.117),4.68,.114,.162,(.905,.916,.986),(.012,-.01,.05))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*measure;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="lens":pos,look,zoom=(-.224,.285,.122),(-.081,.108,.056),.222
    elif a.view=="rear":pos,look,zoom=(-.054,-.361,.146),(.0,-.103,.059),.412
    elif a.view=="base":pos,look,zoom=(.086,-.312,.358),(0.,-.012,.088),.436
    elif a.view=="focus":pos,look,zoom=(-.137,.22,.336),(-.066,.053,.09),.234
    elif a.view=="screen":
        pos,look,zoom=(-.692,-.765,.557),(-.055,.56,.371),1.374
    else:pos,look,zoom=(-.264,.385,.245),(.0,.012,.049),.476
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    if a.view=="screen":
        cam.data.type="PERSP";cam.data.lens=32.;cam.data.sensor_width=36.
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
