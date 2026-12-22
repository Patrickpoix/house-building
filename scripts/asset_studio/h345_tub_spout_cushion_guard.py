"""H345 removable bathroom tub-spout cushion cover, original digital prop.

Product-type reference photographs: Skip Hop Moby soft spout cover (distinct
upper access and bottom opening) and Munchkin Soft Spot. Original muted tea
and brick finishes, rounded pebble nose, internal matching shoes. The demo
spout and tile are rendering context, not outputs. No burn, impact, real-life
retention, child safety, temperature, hot flow or universal compatibility claim.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H345"
N=128
M={}
OUTER=(-.087,.089)
METAL=(-.110,.070)
GP=((- .044,.066,96,22,"water"),(.017,.064,32,11,"lever"))
MP=((.012,.059,96,15,"demo outlet"),(.028,.052,32,6,"demo diverter"))
PIN=.040
RIB_Y=(-.075,-.060,-.045,-.029,-.013,.006,.022,.035)

def cycle(n,closed=True):
    return [(j,(j+1)%n) for j in range(n if closed else n-1)]

def ease(x):
    t=max(0.,min(1.,float(x)));return t*t*(3.-2.*t)

def signed(v,p):
    return np.sign(v)*abs(v)**p

def fitted_scale(y,z0,z1,metal):
    if metal:
        t=ease((y-z0)/.030);q=max(0.,(y-.051)/(z1-.051))
        p=sqrt(max(.54,1.-.45*q*q))
        return p*(.92+.08*t),p*(.94+.06*t)
    t=ease((y-z0)/.046);q=max(0.,(y-.054)/(z1-.054))
    p=sqrt(max(.088,1.-.91*q*q))
    g=.97+.045*ease((y+.025)/.063)
    return p*((.85+.177*t)*g),p*(.94+.06*t)

def section(y,a,inside,metal=False):
    y0,y1=METAL if metal else OUTER
    s,t=fitted_scale(y,y0,y1,metal)
    ax=cos(a);az=sin(a)
    if metal:
        rx,zt,zb=(.02075,.0148,.01295) if inside else (.02410,.01872,.0170)
        aft=.00248
        exp=.82
    else:
        rx,zt,zb=(.03288,.02945,.02530) if inside else (.04105,.03892,.0353)
        aft=.00637
        exp=.86
    cy=y-(aft*ease((y-(.055 if not metal else .043))/(y1-(.055 if not metal else .043))) if inside else 0.)
    z=(zt if az>=0. else zb)*signed(az,exp)
    # Small integral fingertip scallops along the front flanks taper out
    # well ahead of both functional apertures.
    flank=0.
    if not inside and not metal:
        h=taper_axial(y,.039,.077)
        flank=.00057*h*cos(2*pi*(y-.039)/.0086)*(abs(ax)**13)
    x=(rx*s+flank)*signed(ax,exp)
    return float(x),float(cy),float(z*t-.00145*ease((y+.014)/.078))

def taper_axial(y,a,b):
    return ease((y-a)/.008)*ease((b-y)/.008)

def profile_y(limits,slots):
    y0,y1=limits
    a=np.linspace(y0,y1,126)
    b=[float(q) for A,B,*_ in slots for q in (A,B)]
    b+=list(np.linspace(y0,y0+.005,5))+list(np.linspace(y1-.004,y1,6))
    a=sorted(round(float(p),9) for p in list(a)+b)
    clean=[]
    for y in a:
        if not clean or y-clean[-1]>.000075:clean.append(y)
    for y in b:
        j=min(range(len(clean)),key=lambda i:abs(clean[i]-y))
        if abs(clean[j]-y)<.000079:clean[j]=y
    return clean

def hollow(metal=False):
    limits,slots=(METAL,MP) if metal else (OUTER,GP)
    yy=profile_y(limits,slots)
    n=len(yy);k=n*N;A=[]
    for a,b,c,d,name in slots:
        f,g=[min(range(n),key=lambda i:abs(yy[i]-x)) for x in (a,b)]
        assert abs(yy[f]-a)<1e-8 and abs(yy[g]-b)<1e-8
        A.append((f,g,c-d,c+d,(a+b)*.5,(b-a)*.5,c,d))
    def location(y,i,y0,dy,c,h):
        u=(y-y0)/dy;v=(i-c)/h
        d=max(abs(u),abs(v))/max(1.e-10,(abs(u)**4.25+abs(v)**4.25)**(1/4.25))
        return float(y0+u*d*dy), float((c+v*d*h)*2*pi/N)
    v=[];f=[];UV=[]
    for m in (0,1):
        for j,y in enumerate(yy):
            for i in range(N):
                slot=next((p for p in A if p[0]<=j<=p[1] and p[2]<=i<=p[3]),None)
                if slot is not None:
                    a,b,c,d,e,u,g,h=slot
                    if a<j<b and c<i<d:v.append(None);continue
                    y1,angle=location(y,i,e,u,g,h)
                else:y1,angle=y,i*2*pi/N
                v.append(section(y1,angle,m,metal))
    def face(g,uv=None):
        f.append(tuple(g))
        if uv is None:
            lo,hi=limits
            uv=tuple((min(1.,max(0.,(v[i][1]-lo)/(hi-lo))),.5+v[i][0]/(.095 if not metal else .061)) for i in g)
        UV.append(uv)
    for off in (0,k):
        for j in range(n-1):
            for i,q in cycle(N):
                if any(a<=j<b and c<=i<d for a,b,c,d,*_ in A):continue
                y=(yy[j]-limits[0])/(limits[1]-limits[0]);z=(yy[j+1]-limits[0])/(limits[1]-limits[0])
                face((off+j*N+i,off+j*N+q,off+(j+1)*N+q,off+(j+1)*N+i),((y,i/N),(y,(i+1)/N),(z,(i+1)/N),(z,i/N)))
    for i,q in cycle(N):face((i,q,k+q,k+i))
    for off in (0,k):
        row=off+(n-1)*N
        z=-.00145*ease((limits[1]+.014)/.078)
        end=v[row][1]+(.00054 if off==0 else -.00035)
        # Small dome across the closed nose. Ring indices keep the fan from showing on the soft material.
        a=list(range(row,row+N))
        for fac,y in ((.72,end),(.36,end+(.00105 if off==0 else -.00055))):
            b=list(range(len(v),len(v)+N))
            for j in range(N):
                w=v[row+j];v.append((fac*w[0],y,z+(w[2]-z)*fac))
            for i,q in cycle(N):face((a[i],a[q],b[q],b[i]))
            a=b
        mid=len(v);v.append((0.,v[a[0]][1]+(.00027 if off==0 else -.00021),z))
        for i,q in cycle(N):face((a[i],a[q],mid))
    for a,b,c,d,e,u,g,h in A:
        Q = [(j,c) for j in range(a,b)]+[(b,i) for i in range(c,d)]+[(j,d) for j in range(b,a,-1)]+[(a,i) for i in range(d,c,-1)]
        L=[[j*N+i for j,i in Q]]
        for t in (.24,.76):
            W=[]
            for j,i in Q:
                w=location(yy[j],i,e,u,g,h)
                y=w[0]+(.00111 if not metal else .00049)*signed((w[0]-e)/u,1.)
                a0=w[1]+(.020 if not metal else .013)*signed((w[1]*N/(2*pi)-g)/h,1.)
                p=np.array(section(y,a0,0,metal));q=np.array(section(y,a0,1,metal))
                # Leaving a rounded outside edge, then tightening toward the smallest channel inside.
                W.append(len(v));v.append(tuple(p*(1.-t)+q*t))
            L.append(W)
        L.append([k+j*N+i for j,i in Q])
        for a0,b0 in cycle(len(L),False):
            for i,j in cycle(len(Q)):face((L[a0][i],L[a0][j],L[b0][j],L[b0][i]))
    mp={i:j for j,i in enumerate(q for q,a in enumerate(v) if a is not None)}
    v=[p for p in v if p is not None];f=[tuple(mp[i] for i in g) for g in f]
    return v,f,UV,[0]*len(f)

def adapter():
    p=((- .0790,-.00085),(-.080,-.00016),(-.0800,.00120),(-.0786,.00238),(-.0767,.00276),
       (-.06650,.00291),(-.0598,.00261),(-.0571,.00148),(-.0569,.00025),(-.0591,-.00093),
       (-.0643,-.00128),(-.075,-.00125))
    v=[];f=[];UV=[]
    for y,d in p:
        for j in range(N):
            a=2*pi*j/N
            x,y,z=section(y,a,False)
            w=(.00073*max(0.,cos(16*a))**2*taper_axial(y,-.0799,-.0584)) if d>.001 else 0.
            v.append((x+(d+w)*cos(a),y,z+(d+w)*sin(a)))
    for i,k in cycle(len(p)):
        for j,q in cycle(N):
            f.append((i*N+j,i*N+q,k*N+q,k*N+j))
            UV.append(((j/N,i/len(p)),((j+1)/N,i/len(p)),((j+1)/N,(i+1)/len(p)),(j/N,(i+1)/len(p))))
    return v,f,UV,[0]*len(f)

def shoe(s):
    yy=RIB_Y;v=[];f=[];UV=[];nn=64
    dims=((.00065,.0015),(.00340,.0043),(.00496,.00665),(.00437,.00626),(.00370,.00559),(.00325,.00511),(.00245,.00417),(.00059,.00143))
    for t,y in enumerate(yy):
        wx,rz=dims[t]
        xx,_,_=section(y,0.,True)
        for j in range(nn):
            a=j*2*pi/nn
            v.append((s*(xx-.00255+wx*signed(cos(a),.76)),y,.0011+rz*signed(sin(a),.83)))
    for i,k in cycle(len(yy),False):
        for j,q in cycle(nn):
            f.append((i*nn+j,i*nn+q,k*nn+q,k*nn+j))
            UV.append(((j/nn,i/len(yy)),((j+1)/nn,i/len(yy)),((j+1)/nn,(i+1)/len(yy)),(j/nn,(i+1)/len(yy))))
    for i in (0,len(yy)-1):
        x=section(yy[i],0.,True)[0]
        b=len(v);v.append((s*(x-.00255),yy[i],.0011))
        for j,q in cycle(nn):
            f.append((i*nn+j,i*nn+q,b));UV.append(((.5+.49*cos(2*pi*j/nn),.5+.49*sin(2*pi*j/nn)),(.5+.49*cos(2*pi*q/nn),.5+.49*sin(2*pi*q/nn)),(.5,.5)))
    return v,f,UV,[0]*len(f)

def disc(profile,cy,along="z"):
    nd=96;v=[];f=[];UV=[]
    func=(lambda r,w,a:(r*cos(a),cy+r*sin(a),w)) if along=="z" else (lambda r,w,a:(r*cos(a),w,cy+r*sin(a)))
    for r,z in profile:
        v.extend(func(r,z,2*pi*i/nd) for i in range(nd))
    for i,k in cycle(len(profile),False):
        for j,q in cycle(nd):
            f.append((i*nd+j,i*nd+q,k*nd+q,k*nd+j))
            UV.append(((j/nd,i/len(profile)),((j+1)/nd,i/len(profile)),((j+1)/nd,(i+1)/len(profile)),(j/nd,(i+1)/len(profile))))
    for i in (0,len(profile)-1):
        k=len(v);v.append(func(0.,profile[i][1],0.))
        for j,q in cycle(nd):
            f.append((i*nd+j,i*nd+q,k));UV.append(((.5+.49*cos(2*pi*j/nd),.5+.49*sin(2*pi*j/nd)),(.5+.49*cos(2*pi*q/nd),.5+.49*sin(2*pi*q/nd)),(.5,.5)))
    return v,f,UV,[0]*len(f)

def knob():
    return disc(((.00261,.0126),(.00310,.0142),(.00370,.0155),(.00373,.0375),(.00405,.0447),
         (.00694,.0460),(.00825,.0483),(.00836,.0500),(.00784,.05125),(.00624,.05209)),PIN)

def flange():
    return disc(((.035,.002- .141),(.041,-.139),(.0412,-.1331),(.040,-.1292),
          (.035,-.1256),(.0315,-.1244),(.0223,-.1241),(.0185,-.1237)),0.,"y")

def parts():
    return [(ID+" monolithic cushion hood with two genuine windows",hollow(False),("sage",)),
            (ID+" retained smoked brick cuff",adapter(),("brick",)),
            (ID+" left internal compression shoe",shoe(-1.),("liner",)),
            (ID+" right internal compression shoe",shoe(1.),("liner",))]

def demonstration():
    return [("Staging-only warm nickel placeholder spout",hollow(True),("metal",)),
            ("Staging-only diverter demo pin",knob(),("metal",)),
            ("Staging-only wall collar",flange(),("darkmetal",)),
            ("Staging-only stem behind hood",disc(((.017,-.126),(.0201,-.1255),(.0224,-.113),(.0219,-.106),(.0193,-.101)),0.,"y"),("metal",))]

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.31
    M[k]=t;return t

def materials(out):
    shade("sage","soft dusk cypress mold elastomer",(.173,.229,.133),.61,.0)
    shade("brick","smoked red ochre rear ring",(.332,.125,.072),.61,.0)
    shade("liner","dark tea hidden soft contact shoes",(.089,.108,.065),.70,.0)
    T=out/"textures";T.mkdir()
    U=np.linspace(0,1,1536,dtype=np.float32)[None,:];V=U.T
    a=.605+.045*np.sin(2*pi*(113*U+143*V))*np.cos(2*pi*(199*U-221*V))+.031*np.cos(2*pi*(301*U+371*V))
    b=.681+.052*np.sin(2*pi*(309*U+199*V))*np.cos(2*pi*(224*U-361*V))+.019*np.cos(2*pi*(581*U-281*V))
    pa=image_from_values(ID+" field microsuede mineral roughness",a,T/"warm-sage-soft-roughness.png","Non-Color")
    pb=image_from_values(ID+" rear ring dry elastomer roughness",b,T/"smoked-ring-roughness.png","Non-Color")
    for k in M:
        node=M[k].node_tree;im=node.nodes.new("ShaderNodeTexImage");im.image=pa if k=="sage" else pb
        node.links.new(im.outputs["Color"],node.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,mats):
    v,f,UV,m=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Hydroformed stretch layout")
    for k in mats:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.material_index=m[j];p.use_smooth=len(p.vertices)==4
        for i,u in zip(p.loop_indices,UV[j]):L.data[i].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    w=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([w@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def treeraw(g):
    v,f,uv,mi=g
    return BVHTree.FromPolygons(v,f)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update();sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=4:raise ValueError("an editable part was lost or a fixture prop was exported")
    nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(p.calc_area()<1.e-14 for p in b.faces):
            raise ValueError("invalid original closed product part "+n)
        e=len(b.verts)-len(b.edges)+len(b.faces)
        goal=-2 if "hood" in n else 0 if "cuff" in n else 2
        if e!=goal or not o.data.uv_layers.active:raise ValueError(f"absent genuine rear/vents, closed ring or product UV {n,e,goal}")
        nv+=len(b.verts);b.free()
    xyz=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    d=np.ptp(xyz,axis=0)*1e3
    if not (79.<d[0]<87. and 171.<d[1]<183. and 74.<d[2]<82.):
        raise ValueError(f"unexpected warm cushion dimensions {d}")
    Q=lambda t:next(o for n,o in O.items() if t in n)
    C=tree(Q("cushion hood"));R=tree(Q("brick cuff"))
    L=tree(Q("left internal"));J=tree(Q("right internal"))
    A=[C,R,L,J]
    if not(C.overlap(R) and C.overlap(L) and C.overlap(J)) or R.overlap(L) or R.overlap(J):
        raise ValueError("model does not preserve the actual nested cuff and hidden side shoes")
    fix=[treeraw(g) for n,g,m in demonstration()]
    for o in A:
        if any(o.overlap(F) for F in fix):raise ValueError("digital demonstration nozzle clips cover material")
    for dy in (0.,.004,.011,.019,.028):
        for n,o in O.items():
            B=tree(o,Matrix.Translation((0.,dy,0.))@o.matrix_world)
            if B.overlap(fix[0]):raise ValueError("scoped axial cover preview intersects digital nozzle form")
    rays=0;water=0;top=0;front=0;th=[]
    for x in (-.015,-.010,-.005,0.,.005,.010,.015):
        for z in (-.008,-.004,0.,.004,.008):
            if any(F.ray_cast((x,-.099,z),(0,1,0),.141)[0] is not None for F in A):
                raise ValueError("uninterrupted chamber behind nozzle mouth has been lost")
            f=C.ray_cast((x,.112,z),(0,-1,0),.053)[0]
            if f is None or not .077<f[1]<.092:raise ValueError("missing genuinely blind nose at entry")
            f0=C.ray_cast((x,.071,z),(0,1,0),.045)[0]
            if f0 is None or not .0041<f[1]-f0[1]<.011:raise ValueError(f"collapsed or overly thick front cushion {x,z,f,f0}")
            th.append((f[1]-f0[1])*1000);rays+=1;front+=1
    for x in (-.020,-.014,-.007,0.,.007,.014,.020):
        for y in (-.027,-.009,.006,.023,.042,.052):
            if any(F.ray_cast((x,y,-.059),(0,0,1),.047)[0] is not None for F in A):raise ValueError("actual lower aperture no longer exhibits its clear falling zone")
            water+=1
    for x in (-.011,-.0055,0.,.0055,.011):
        for y in (.025,.033,.040,.047,.054):
            if any(F.ray_cast((x,y,.065),(0.,0.,-1.),.054)[0] is not None for F in A):
                raise ValueError("genuine hand access to the demonstration diverter missing")
            top+=1
    count=0;jog=[]
    for y in (.023,.031,.041,.051):
        for x in (-.008,-.004,0.,.004,.008):
            P=(x,y,-.0021)
            if any(o.ray_cast(P,(0,0,-1),.057)[0] is not None for o in fix[:2]+A):
                raise ValueError(f"temporary nozzle outlet and glove opening do not share a falling projection {x,y}")
            count+=1
    for z in (-.0021,.0008,.0032):
        for y in (-.043,-.020,0.,.018):
            for s,o in ((-1.,L),(1.,J)):
                P=(s*.001,y,z);p=fix[0].ray_cast((s*.043,y,z),(-s,0,0),.030)[0]
                q=o.ray_cast(P,(s,0,0),.05)[0]
                if p is None or q is None or not .00075<abs(q[0])-abs(p[0])<.012:
                    raise ValueError("side shoe needs an actual nozzle-sized clearance")
                jog.append((abs(q[0])-abs(p[0]))*1e3)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,v,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("invalid exact GLB")
            doc=json.loads(f.read(l))
        imgs=doc.get("images",[])
        if len(imgs)!=2 or any("bufferView" not in x for x in imgs):raise ValueError("material finish maps not packed")
    return dict(format=fmt,world_dimensions_mm=d.round(3).tolist(),welded_vertices=nv,closed_components=len(O),
        open_rear_axis_rays=rays,blind_cushion_witnesses=front,enclosed_face_nose_wall_mm=[round(min(th),3),round(max(th),3)],
        overhead_real_diverter_window_rays=top,clear_water_aperture_rays=water,demo_falling_path_without_real_water=count,
        virtual_insert_preview_poses=5,nozzle_to_hidden_shoe_sample_count=len(jog),
        demo_nozzle_to_shoe_gap_mm=[round(min(jog),3),round(max(jog),3)],thermal_or_bathroom_safety_not_tested=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original digital cushion guard for a generic bathtub spout. Demonstration only; no verified burn, impact, hot water, retention, child safety or universal fit claims."
    O[0]["references"]="Skip Hop Moby and Munchkin Soft Spot product photographs for typology; original clean geometry, internal open channel, double window and finish."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(d),flush=True)

def box(n,p,d,m,b=0.):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=p);o=bpy.context.object;o.name="Staging-only "+n;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);o.hide_select=True
    if b:
        w=o.modifiers.new("soft glazed edge","BEVEL");w.width=b;w.segments=3
    return o

def stage():
    shade("metal","staging-only faded bronze spout",(.375,.286,.185),.34,.70)
    shade("darkmetal","staging-only cast bronze escutcheon",(.205,.139,.076),.44,.78)
    for i in demonstration():mesh(*i)
    dark=shade("mortar","staging-only warm copper mortar",(.153,.125,.101),.91,.0)
    box("backplane matte clay",(0.,-.150,.043),(.730,.022,.478),dark)
    # Faded in receding focus below the mock spout, no invented fluid.
    tones=((.245,.202,.158),(.231,.177,.137),(.277,.226,.184),(.239,.220,.184))
    t=[shade("tile"+str(i),"staging-only soft zellige",c,.69+.016*i,.012) for i,c in enumerate(tones)]
    for j in range(-3,4):
        for i in range(-4,5):
            x=i*.083+.032*(j%2)+.011;z=j*.080+.064
            box("soft glazed field",(x,-.141,z),(.081,.0108,.0785),t[(3*j+i+2*i*j)%4],.0011)
    q=shade("ledge","staging-only oat ceramic rim",(.28,.239,.197),.55,.0)
    box("low bath wall edge",(0.,-.083,-.088),(.57,.16,.040),q,.013)

def render(out,fmt,view,px,spp):
    f=out/f"{fmt}-{view}-{px}.png"
    if f.exists():raise FileExistsError(f)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.096,.076,.057,1.);m.inputs["Roughness"].default_value=.914
    m.inputs["Specular IOR Level"].default_value=.218
    if view=="underside":
        W=Matrix.Rotation(pi,4,"Y")
        for o in O.values():o.matrix_world=W@o.matrix_world
    if view=="fitted":
        floor.location.z=-.122;stage()
    else:
        bottom=min((o.matrix_world@v.co).z for o in O.values() for v in o.data.vertices)
        floor.location.z=bottom-.00021
    views={"hero":((.150,.259,.207),(0.,.003,.003),.221,.77),
           "underside":((-.131,-.145,.232),(0.,-.006,.004),.218,.82),
           "fitted":((.227,.251,.133),(0.,-.034,-.006),.266,.79)}
    P,A,S,R=views[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.53,"underside":-1.53,"fitted":-1.48}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.17
    w.inputs["Color"].default_value=(.25,.224,.190,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.174,.183,.211);o.data.energy=15.9
            o.data.size=.178;o.data.size_y=.087;o.data.color=(1.,.902,.798)
        elif o.location.y>0:
            o.location=(.154,-.057,.183);o.data.energy=10.4
            o.data.size=.155;o.data.size_y=.076;o.data.color=(.887,.946,1.)
        else:
            o.location=(.172,.140,.098);o.data.energy=5.1
            o.data.size=.163;o.data.size_y=.102
        orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","underside","fitted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
