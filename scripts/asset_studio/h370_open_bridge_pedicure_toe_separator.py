"""H370 'Shoal', a one-piece open-lane pedicure toe separator.

Four swept flexible-looking interdigital fins over a low continuously
molded bridge, five open-ended lanes, and a distinct textured pickup area.
Inert rounded geometry gauges can be shown for understanding only and
are not asset parts. No medical, orthotic, wear, pressure, safety or fit
claims; no modeled human feet or points of application.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H370"
P0="one piece swept four-fin five-open-lane flexible separator"
X0=-.0523
X1=.0526
FINS=((- .0326,.00448,.0328,.0119),(-.0125,.00451,.0315,.0112),
      (.0075,.00438,.0299,.01036),(.0265,.00419,.0281,.00964))
XC=(-.0433,-.02255,-.00255,.01703,.03625)
AM=(.00705,.00500,.00487,.00448,.00416)
BM=(.00500,.0048,.00456,.00446,.00432)
ZM=(.01250,.01227,.01202,.01179,.01172)
END_SHIFT=(-.0032,-.0008,.0010,.0027,.0049)
O={}
REFS="https://pinkgellac.com/products/toe-separators ; https://www.muji.us/products/toe-separator-f7s8"

def loops(P,fn,n=192,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U

def front(x):
    u=(2*x-X0-X1)/(X1-X0)
    sh=exp(-((x-X0)/.0065)**2)+exp(-((x-X1)/.0071)**2)
    return .0024+.0022*u+.0063*sh-sum(L*exp(-((x-a)/b)**4) for a,b,L,H in FINS)

def back(x):
    u=(2*x-X0-X1)/(X1-X0)
    sh=exp(-((x-X0)/.0071)**2)+exp(-((x-X1)/.0078)**2)
    return .0212-.00625*u*u+.0028*sin(2.2*u-.28)-.0040*sh

def depth(x,y):
    yF=front(x);yB=back(x);q=max(0.,min(1.,(y-yF)/(yB-yF)))
    u=(2*x-X0-X1)/(X1-X0);b=exp(-((x+.006)/.053)**4)
    Z=.00216+.00049*u*u+.00032*(q-.48)**2+.000145*sin(6.1*u+.3)
    # Molded underslope under the pickup zone; low lanes elsewhere.
    upper=.00552+.00052*b+.00037*cos(pi*(q-.47))+.00039*u*u
    for i,(a,w,L,H) in enumerate(FINS):
        cx=a+.00054*sin(1.1+i*.8)*max(0.,min(1.,(.010-y)/.040))
        t=exp(-((x-cx)/(w*.90))**4)
        d=exp(-((y-(-.01195+i*.00112))/.0177)**4)
        upper+=H*t*d*(.66+.34*sin(pi*min(.99,.31+.61*q))**.72)
    # Minute molded rear pickup ridges, not anti-slip certification.
    extra=.000301*(.5+.5*cos(2*pi*(x+.003)/.00370))**7
    upper+=extra*exp(-((y-.01455)/.00325)**4)*b
    return Z,upper

def molded():
    nx,ny=333,49;F=[];U=[];V=[];J=nx*ny
    def pt(i,j,inset):
        u=i/(nx-1);v=j/(ny-1)
        x=X0+inset+(X1-X0-2*inset)*u
        y=(front(x)+inset)*(1.-v)+(back(x)-inset)*v
        return x,y
    for face in (0,1):
        for j in range(ny):
            for i in range(nx):
                x,y=pt(i,j,.00116)
                V.append((x,y,depth(x,y)[face]))
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i;b=a+1;c=a+nx+1;d=a+nx
            F.extend(((a,d,c,b),(a+J,b+J,c+J,d+J)))
            u0=i/(nx-1);u1=(i+1)/(nx-1);v0=j/(ny-1);v1=(j+1)/(ny-1)
            U.append(((u0,.02+.38*v0),(u0,.02+.38*v1),(u1,.02+.38*v1),(u1,.02+.38*v0)))
            U.append(((u0,.57+.40*v0),(u1,.57+.40*v0),(u1,.57+.40*v1),(u0,.57+.40*v1)))
    B=[(i,0) for i in range(nx)]+[(nx-1,j) for j in range(1,ny)]+[(i,ny-1) for i in range(nx-2,-1,-1)]+[(0,j) for j in range(ny-2,0,-1)]
    A=[j*nx+i for i,j in B];P=len(A)
    prev=A
    for z0 in (.11,.205,.309,.414,.50,.586,.691,.795,.890,1.):
        if z0==1.:nxt=[u+J for u in A]
        else:
            nxt=[]
            for i,j in B:
                x,y=pt(i,j,.00116*(1.-sin(pi*z0)))
                H,L=depth(x,y)
                e=(1.-cos(pi*z0))*.5
                k=(1-e)*H+e*L
                nxt.append(len(V));V.append((x,y,k))
        for i in range(P):
            k=(i+1)%P
            F.append((prev[i],prev[k],nxt[k],nxt[i]))
            U.append(((i/P,.412+.149*max(0.,z0-.1)),((i+1)/P,.412+.149*max(0.,z0-.1)),
                      ((i+1)/P,.412+.149*z0),(i/P,.412+.149*z0)))
        prev=nxt
    return V,F,U

def body_parts():
    yield ID+" "+P0,molded(),"sage",2

def gauge(i,dx=0.,dy=0.):
    # Precisely shaped inert tester, not an anatomical cast. The shorter
    # outer shapes simply model five separate occupied channels.
    length=1.-.082*i
    G=((- .0324,.32),(-.0318,.56),(-.0306,.75),(-.0281,.904),(-.0247,.98),
       (-.0216,1.),(-.0103,1.),(.0008,1.),(.0124,.973),(.0217,.921),
       (.0286,.809),(.0327,.503),(.0334,.255))
    return loops(G,lambda y,r,a:(XC[i]+dx+r*AM[i]*cos(a),dy+y*length+END_SHIFT[i],
                  ZM[i]+r*BM[i]*sin(a)),112,False)

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1422,dtype=np.float32)[None,:];v=np.linspace(0.,1.,672,dtype=np.float32)[:,None]
    w=.56+.11*np.sin(2*pi*(99*u+86*v))+.072*np.cos(2*pi*(194*u-61*v))+.047*np.sin(2*pi*(153*u+141*v))
    zone=.10+.12*np.cos(2*pi*(v+.10))+.059*np.sin(2*pi*(3*v+.08*u))+.048*(.5+.5*np.cos(2*pi*u))
    c=np.stack((.190+.087*w+zone,.319+.093*w+zone,.257+.075*w+zone),axis=-1)
    a=.682+.090*w-.015*np.cos(2*pi*(247*u-87*v))
    p,q=np.gradient(w);l=np.sqrt(1+1.7*(p*p+q*q))
    d=np.stack((.5-.650*q/l,.5-.650*p/l,.5+.5/l),axis=-1)
    A=image_from_values(ID+" softly tinted thyme silicone surface",c,T/"thyme-color.png","sRGB")
    B=image_from_values(ID+" pressed reusable gel texture roughness",a,T/"micrograin-rough.png","Non-Color")
    C=image_from_values(ID+" subtle neutral mold fine-grain",d,T/"micrograin-normal.png","Non-Color")
    f=bpy.data.materials.new(ID+" muted warm thyme elastomer appearance");f.use_nodes=True;f.diffuse_color=(.162,.286,.210,1.)
    w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
    p.inputs["Roughness"].default_value=.71;p.inputs["Specular IOR Level"].default_value=.23
    for m,i in ((A,"Base Color"),(B,"Roughness")):
        j=w.nodes.new("ShaderNodeTexImage");j.image=m;w.links.new(j.outputs["Color"],p.inputs[i])
    j=w.nodes.new("ShaderNodeTexImage");j.image=C
    g=w.nodes.new("ShaderNodeNormalMap");g.inputs["Strength"].default_value=.41
    w.links.new(j.outputs["Color"],g.inputs["Color"]);w.links.new(g.outputs["Normal"],p.inputs["Normal"])
    O["sage"]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H370 continuous mold return and anatomically unreferenced shape UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def witness_tree(i,dx=0.,dy=0.):
    V,F,U=gauge(i,dx,dy)
    return BVHTree.FromPolygons(V,F)

def assess(B,G):
    dry=[];positions=[]
    for i,x in enumerate(XC):
        for y in (-.055,-.043,-.032,-.025,-.018,-.011,-.005,0.,.004,.010):
            if B.overlap(G(i,0.,y)):raise ValueError(f"nominal inert lane gauge collides during axial placement {i,y}")
        for xx in np.linspace(x-.00165,x+.00165,7):
            for z in np.linspace(.00885,.01435,7):
                if B.ray_cast((xx,-.046,z),(0.,1.,0.),.057)[0] is not None:raise ValueError(f"closed cavity falsely presented as open workspace lane {i,xx,z}")
        gg=G(i);K=[]
        for xx in np.linspace(x-.0012,x+.0012,5):
            for y in np.linspace(.0053,.0105,5):
                q=B.ray_cast((xx,y,.024),(0.,0.,-1.),.023)[0]
                p=gg.ray_cast((xx,y,.001),(0.,0.,1.),.023)[0]
                if q is None or p is None or not .00076<p[2]-q[2]<.00171:raise ValueError(f"actual dry lane floor/head gap outside receipt {i,xx,y,q,p}")
                K.append((p[2]-q[2])*1e3)
        dry.extend(K)
        positions.append([i+1,AM[i]*2e3,BM[i]*2e3,10,[min(K),max(K)]])
    reject=0;high=[]
    for i,(a,w,l,h) in enumerate(FINS):
        for q in (i,i+1):
            for y in (-.002,+.001,.005):
                if not B.overlap(G(q,a-XC[q],y)):raise ValueError(f"adjacent physical fin not able to separate dry guides {i,q,y}")
                reject+=1
        qq=[]
        for x in np.linspace(a-.00085,a+.00085,7):
            for y in np.linspace(-.0155,-.0056,7):
                p=B.ray_cast((x,y,.028),(0.,0.,-1.),.027)[0]
                if p is None or not .0141<p[2]<.0198:raise ValueError(f"false raised fin shape {i,x,y,p}")
                qq.append(p[2]*1e3)
        high.append([min(qq),max(qq)])
    return {"five_open_lane_shaping_rays":245,"fin_surface_peak_rays":196,"fin_peak_height_above_datum_mm":high,
            "nominal_inert_oval_lane_gauge_checks_no_anatomical_scope":positions,
            "lower_lane_real_surface_clearance_probes":len(dry),"lower_lane_gauge_clearance_range_mm":[min(dry),max(dry)],
            "adjacent_fin_demonstrated_interference_if_moving_gauge_crosswise":reject}

def audit(out,fmt):
    sc,OB=load(out,fmt)
    if len(OB)!=1 or any(P0 not in name for name in OB):raise ValueError("one molded separator only; no gauges in exports")
    o=get(OB,P0);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
    chi=len(b.verts)-len(b.edges)+len(b.faces)
    if chi!=2 or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
        raise ValueError("molded closed volume topology or UV invalid")
    N0=len(b.verts);b.free()
    V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);dm=np.ptp(V,axis=0)*1e3
    if not (103.<dm[0]<107. and 47.5<dm[1]<57.5 and 13.5<dm[2]<17.8):
        raise ValueError(f"unexpected molded separator envelope {dm}")
    result=assess(tree(o),witness_tree)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=1 or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent molded body or portable finish textures missing")
    return {"format":fmt,"molded_asset_meshes":1,"welded_vertices":N0,"open_lane_separator_bounds_mm":np.round(dm,6).tolist(),
            **result,"scope":"rigid dry geometric witnesses, not drawn from toes or proof of fit, pressure, wearing, or therapy"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in body_parts()]
    P[0]["scope"]="One seamless open-lane manicure/pedicure separator; dummies shown only as inert geometric witnesses, no human application or safety claims."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def scene_gauges():
    for i in range(5):
        f=bpy.data.materials.new(f"H370 inert inspection shape material {i+1}");f.use_nodes=True
        p=f.node_tree.nodes["Principled BSDF"]
        f.diffuse_color=(.244+.018*i,.114+.013*i,.064+.009*i,1.)
        p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=.739
        p.inputs["Specular IOR Level"].default_value=.19
        O["dry witness"]=f
        model(f"H370 stage only rigid oval gauge {i+1}",gauge(i),"dry witness",2)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    if view=="gauges":scene_gauges()
    z=min(float((o.matrix_world@v.co)[2]) for o in OB.values() for v in o.data.vertices)
    floor.location.z=z-.00022
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.101,.062,.043,1.);p.inputs["Roughness"].default_value=.892
    p.inputs["Specular IOR Level"].default_value=.165
    V={"hero":((.064,-.120,.106),(.000,-.002,.007),.132,.77,-1.67,.086),
       "fins":((-.032,-.100,.034),(-.008,-.012,.010),.091,.77,-1.57,.061),
       "gauges":((.030,-.097,.142),(.000,-.001,.009),.135,.83,-1.64,.080),
       "back":((-.047,.105,.086),(.000,.001,.007),.128,.77,-1.67,.078)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.166;k.inputs["Color"].default_value=(.255,.207,.177,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.06,-.62,.82) if view!="fins" else (-1.14,-.59,.43)
            l.data.energy=1190*side;l.data.size=.92*s0;l.data.size_y=.43*s0;l.data.color=(1.,.891,.799)
        elif l.location.y>0:
            o=(.73,.91,.98);l.data.energy=1010*side;l.data.size=.86*s0;l.data.size_y=.41*s0;l.data.color=(.890,.936,1.)
        else:
            o=(1.09,-.89,.39);l.data.energy=348*side;l.data.size=.94*s0;l.data.size_y=.35*s0;l.data.color=(1.,.934,.858)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","fins","gauges","back"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
