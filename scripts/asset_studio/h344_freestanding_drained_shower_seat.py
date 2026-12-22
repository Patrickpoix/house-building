"""H344 drained freestanding shower seat, original digital prop, fixed height.

Product-type photographs: Etac Swift (separate leg ferrules and apertured seat);
Moen DN7060 (molded shower seat and floor caps). No copied vendor geometry,
dimensions, branding or mesh. These details are visual and numerical geometry
only: not a load, wet-foot grip, water-flow, fitting or medical-device claim.
"""
from pathlib import Path
from math import sin,cos,pi,atan2,sqrt
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H344"
X=.2235
Y=.1855
Z=.4447
N=88
M={}
HD=.012
DRAIN=[(x,y,.0181-(.0024 if abs(x)>.1 else 0.),.00625,.021,.0104,"drain")
       for x in (-.105,-.0525,0.,.0525,.105) for y in (-.082,0.,.084)]
HAND=[(x,.016,.0115,.0365,.018,.047,"transfer relief") for x in (-.172,.172)]
BORES=DRAIN+HAND
FEET=[(sx,sy) for sx in (-1,1) for sy in (-1,1)]

def around(n,closed=True):
    return [(q,(q+1)%n) for q in range(n if closed else n-1)]

def taper(p):
    s=max(0.,min(1.,float(p)));return s*s*(3.-2.*s)

def outline(x,y):
    u,v=x/X,y/Y
    m=max(abs(u),abs(v))
    n=(abs(u)**5.0+abs(v)**5.0)**.2
    r=1.-(1.-m/max(1.e-12,n))*taper((m-.67)/.33) if m else 1.
    return float(x*r),float(y*r)

def height(x,y):
    u,v=x/X,y/Y
    val=Z+.0147*u*u+.0068*v*v+.0024*v
    for a,b,rx,ry,_,_0,_1 in BORES:
        p=sqrt(((x-a)/rx)**2+((y-b)/ry)**2)
        val-=.00168*(1.-taper((p-1.02)/.60))
    return val

def axgrid(r,part):
    wide=20 if part==0 else 22
    qs=[float(t) for t in np.linspace(-r,r,wide+1)]
    for b in BORES:
        cy,ry=b[part],b[4+part]
        qs.extend(round(float(q),9) for q in np.linspace(cy-ry,cy+ry,9))
    qs=[q for q in qs if -r-1e-9<q<r+1e-9]
    p=[]
    for q in sorted(qs):
        if not p or abs(q-p[-1])>1e-7:p.append(q)
    return p

def aperture(b,a,offset,after_map=True):
    x,y,u,v,_,_0,name=b
    if name=="drain":
        dx=x+(u+offset)*cos(a)*(.925+.075*cos(a)**2)
        dy=y+(v+offset)*sin(a)
    else:
        dx=x+(u+offset)*cos(a)
        dy=y+(v+offset)*sin(a)*(.962+.038*sin(a)**2)
    return outline(dx,dy) if after_map else (dx,dy)

def seat():
    A,B=axgrid(X,0),axgrid(Y,1);n=len(A);m=len(B);total=n*m
    T=[]
    for bo in BORES:
        x,y,u,v,r,s,name=bo
        ij=[min(range(len(P)),key=lambda i:abs(P[i]-p)) for P,p in ((A,x-r),(A,x+r),(B,y-s),(B,y+s))]
        T.append((bo,*ij))
    v=[];f=[];uv=[]
    def sh(i,j):return i*m+j
    for shell in (0,1):
        for i,x in enumerate(A):
            for j,y in enumerate(B):
                H=next((p for p in T if p[1]<=i<=p[2] and p[3]<=j<=p[4]),None)
                if H:
                    b,l,r,d,w=H
                    if l<i<r and d<j<w: v.append(None);continue
                    a=atan2((y-b[1])/b[5],(x-b[0])/b[4])
                    q,s=aperture(b,a,.00122 if shell==0 else .00080)
                else:q,s=outline(x,y)
                z=height(q,s)
                if shell==0 and (i in (0,n-1) or j in (0,m-1)):
                    # The shell's broad flat top terminates at the inner tangent of the rounded outside bead.
                    q*=.987;s*=.984
                if shell==1:
                    z-=HD+.0037*(max(abs(x/X),abs(y/Y))**4)
                    if i in (0,n-1) or j in (0,m-1):q*=.987;s*=.984
                v.append((q,s,z))
    for q in (0,total):
        for i in range(n-1):
            for j in range(m-1):
                if any(l<=i<r and d<=j<w for b,l,r,d,w in T):continue
                f.append(tuple(sh(u,w)+q for u,w in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))))
    for b,l,r,d,w in T:
        ids=[(i,d) for i in range(l,r)]+[(r,j) for j in range(d,w)]+[(i,w) for i in range(r,l,-1)]+[(l,j) for j in range(w,d,-1)]
        L=[[sh(i,j) for i,j in ids]]
        for offset,dep in ((.00030,.0019),(.0,.0038),(.0,.0089),(.00039,.0118)):
            Q=[]
            for i,j in ids:
                a=atan2((B[j]-b[1])/b[5],(A[i]-b[0])/b[4])
                x,y=aperture(b,a,offset);z=height(x,y)-dep
                Q.append(len(v));v.append((x,y,z))
            L.append(Q)
        L.append([sh(i,j)+total for i,j in ids])
        for s,t in around(len(L),False):
            for i,j in around(len(ids)):f.append((L[s][i],L[s][j],L[t][j],L[t][i]))
    ids=[(i,0) for i in range(n-1)]+[(n-1,j) for j in range(m-1)]+[(i,m-1) for i in range(n-1,0,-1)]+[(0,j) for j in range(m-1,0,-1)]
    L=[[sh(i,j) for i,j in ids]]
    for sx,sy,dep in ((.997,.996,.00094),(1.,1.,.0028),(1.,1.,.0069),(.997,.996,.0115),(.993,.992,.0140)):
        Q=[]
        for i,j in ids:
            x,y=outline(A[i],B[j]);Q.append(len(v));v.append((sx*x,sy*y,height(x,y)-dep))
        L.append(Q)
    L.append([sh(i,j)+total for i,j in ids])
    for s,t in around(len(L),False):
        for i,j in around(len(ids)):f.append((L[s][i],L[s][j],L[t][j],L[t][i]))
    mp={i:j for j,i in enumerate(p for p,q in enumerate(v) if q is not None)}
    v=[q for q in v if q is not None];f=[tuple(mp[i] for i in a) for a in f]
    for a in f:uv.append(tuple((.5+v[i][0]/.451,.5+v[i][1]/.376) for i in a))
    return v,f,uv,[0]*len(f)

def spline(coords,n):
    q=np.asarray(coords,dtype=float)
    for t in np.linspace(0,1,n+1):
        a=(1.-t)
        v=a*a*a*q[0]+3.*a*a*t*q[1]+3.*a*t*t*q[2]+t*t*t*q[3]
        T=3.*a*a*(q[1]-q[0])+6.*a*t*(q[2]-q[1])+3.*t*t*(q[3]-q[2])
        yield v,T/np.linalg.norm(T)

def plan9(s):
    return [
       (((s*.188,-.152,.0139),(s*.182,-.147,.091),(s*.156,-.134,.282),(s*.145,-.123,.359)),19),
       (((s*.145,-.123,.359),(s*.141,-.119,.3895),(s*.137,-.104,.4142),(s*.137,-.071,.415)),21),
       (((s*.137,-.071,.415),(s*.137,-.039,.4158),(s*.137,.011,.4158),(s*.137,.061,.415)),19),
       (((s*.137,.061,.415),(s*.137,.096,.4144),(s*.141,.111,.395),(s*.146,.118,.358)),21),
       (((s*.146,.118,.358),(s*.157,.125,.283),(s*.181,.144,.091),(s*.188,.149,.0139)),19)]

def rail(s):
    seq=[]
    for q,n in plan9(s):
        seq.extend(list(spline(q,n))[0 if not seq else 1:])
    n=len(seq);v=[];f=[];uv=[]
    for inner in (False,True):
        for i,(c,T) in enumerate(seq):
            W=np.array((1.,0.,0.));W-=T*np.dot(W,T);W/=np.linalg.norm(W);B=np.cross(T,W)
            b=.00038 if i in (0,n-1) else .00012 if i in (1,n-2) else 0.
            r=(.0141 if not inner else .0118)-b*(-.4 if inner else 1.)
            l=(.0128 if not inner else .01045)-b*(-.4 if inner else 1.)
            for j in range(N):
                a=2.*pi*j/N;x,y=cos(a),sin(a)
                v.append(tuple(c+W*(r*np.sign(x)*abs(x)**.86)+B*(l*np.sign(y)*abs(y)**.88)))
    for sh in (0,n*N):
        for i in range(n-1):
            for j,k in around(N):
                a=i*N;f.append((sh+a+j,sh+a+k,sh+a+k+N,sh+a+j+N))
                uv.append(((i/(n-1),j/N),(i/(n-1),(j+1)/N),((i+1)/(n-1),(j+1)/N),((i+1)/(n-1),j/N)))
    for i in (0,n-1):
        for j,k in around(N):
            a=i*N;f.append((a+j,a+k,n*N+a+k,n*N+a+j))
            uv.append(((.0,j/N),(.0,(j+1)/N),(.033,(j+1)/N),(.033,j/N)))
    return v,f,uv,[0]*len(f)

def roundpiece(profile,calc,n=N):
    v=[calc(a,b,2*pi*j/n) for a,b in profile for j in range(n)]
    nr=len(profile);f=[];uv=[]
    for q,w in around(nr,False):
        for i,j in around(n):
            f.append((q*n+i,q*n+j,w*n+j,w*n+i))
            uv.append(((i/n,q/nr),((i+1)/n,q/nr),((i+1)/n,w/nr),(i/n,w/nr)))
    for q in (0,nr-1):
        C=len(v);v.append(tuple(sum(v[q*n+j][k] for j in range(n))/n for k in range(3)))
        for i,j in around(n):
            f.append((C,q*n+i,q*n+j))
            u=lambda i:(.5+.49*cos(2*pi*i/n),.5+.49*sin(2*pi*i/n))
            uv.append(((.5,.5),u(i),u(j)))
    return v,f,uv,[0]*len(f)

def foot(side,front):
    ox=side*.188;oy=-.152 if front<0 else .149
    PF=((.008,.011),(.0115,.0102),(.01369,.0117),(.01412,.015),(.01431,.0289),(.01445,.03234),
        (.01565,.03410),(.01740,.03410),(.01876,.03296),(.01925,.0254),(.02010,.0187),
        (.0221,.0143),(.02445,.01032),(.02535,.00731),(.02528,.00422),(.02436,.0023),
        (.02350,.0003),(.0219,.0),(.01970,.0),(.01920,.0010),(.01875,.00120),(.01825,.0007),
        (.01780,.0),(.01590,.0),(.0153,.00115),(.01478,.00128),(.01430,.0007),(.01373,.0),(.01158,.0),
        (.01106,.00122),(.01059,.00130),(.01005,.00065),(.00950,.0),(.0060,.0))
    def calc(r,z,a):
        t=(z-.012)*taper((z-.013)/.022)
        x=ox-side*.090*t;y=oy-front*.062*t
        p=taper((r-.016)/.004)*taper((.035-z)/.009)*taper((z-.0024)/.0040)
        rr=r*(1.+p*.041*cos(18*a+.3));d=.0000
        return x+rr*cos(a),y+rr*sin(a)*.96,z+d
    return roundpiece(PF,calc,108)

def saddle(side,front):
    x=side*.137;y=-.054 if front<0 else .053
    def calc(r,z,a):
        xx=x+r*cos(a);yy=y+1.13*r*sin(a)
        return xx,yy,z+.0019*cos(2*a)*(z-.421)*31.
    P=((.009,.4160),(.021,.4151),(.0286,.4162),(.0302,.4188),(.0314,.4233),(.0304,.4299),(.0287,.43235),
       (.0269,.4351),(.0212,.4388),(.0102,.4402))
    return roundpiece(P,calc)

def parts():
    p=[(ID+" warm cast shell with fifteen water slots and two lifting openings",seat(),("body",))]
    for i,x in (("left",-1),("right",1)):
        p.append((ID+" "+i+" hollow softened rectangular bridge frame",rail(x),("rail",)))
        for j,y in (("near",-1),("far",1)):
            p.append((ID+" "+i+" "+j+" treaded socket ferrule",foot(x,y),("sole",)))
            p.append((ID+" "+i+" "+j+" under seat saddle",saddle(x,y),("saddle",)))
    return p

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.33
    M[k]=t;return t

def materials(out):
    shade("body","biscuit mineral grain homogeneous through molded shell",(.365,.250,.169),.57,.015)
    shade("rail","deep dried thyme green powdercoat",(.126,.179,.111),.50,.28)
    shade("sole","burnt umber rubber with integrated grip rings",(.105,.057,.035),.735,.01)
    shade("saddle","light bronze sanded saddle pads",(.213,.138,.086),.57,.15)
    T=out/"textures";T.mkdir()
    U=np.linspace(0,1,1536,dtype=np.float32)[None,:];V=U.T
    p=np.sin(2*pi*(149*U+157*V))*np.cos(2*pi*(163*U-109*V))*.5+.5
    q=np.cos(2*pi*(389*U-523*V))*np.sin(2*pi*(431*U+321*V))*.5+.5
    m=np.sin(2*pi*(27*U-32*V))*np.cos(2*pi*(31*U+21*V))
    a=np.clip((p*.67+q*.33-.76)*2.1,0.,1.)
    v=np.dstack((.629-.129*a+.024*m,.534-.104*a+.017*m,.445-.078*a+.014*m))
    ci=image_from_values(ID+" decorative sandgrain base color",v,T/"seat-sandgrain-color.png","sRGB")
    rr=.589+.071*p+.038*q-.022*m
    ri=image_from_values(ID+" micro powder and shell tactile matte profile",rr,T/"matte-roughness.png","Non-Color")
    for k in M:
        w=M[k].node_tree
        im=w.nodes.new("ShaderNodeTexImage");im.image=ri
        w.links.new(im.outputs["Color"],w.nodes["Principled BSDF"].inputs["Roughness"])
        if k=="body":
            im=w.nodes.new("ShaderNodeTexImage");im.image=ci;im.image.colorspace_settings.name="sRGB"
            w.links.new(im.outputs["Color"],w.nodes["Principled BSDF"].inputs["Base Color"])

def mesh(n,g,keys):
    v,f,uv,slots=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Face and axial material placement")
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.material_index=slots[j];p.use_smooth=len(p.vertices)==4
        for i,u in zip(p.loop_indices,uv[j]):L.data[i].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=11:raise ValueError("drained seat requires shell, paired rails, four pads and four treaded sockets")
    nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(p.calc_area()<1.e-14 for p in b.faces):
            raise ValueError("invalid closed part "+n)
        e=len(b.verts)-len(b.edges)+len(b.faces)
        goal=-32 if "warm cast shell" in n else 0 if "bridge frame" in n else 2
        if e!=goal or not o.data.uv_layers.active:raise ValueError(f"missing true aperture, hollow extrusion or UV {n,e,goal}")
        nv+=len(b.verts);b.free()
    xyz=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(xyz,axis=0)*1e3
    if not (442.<dm[0]<450. and 366.<dm[1]<375. and 456.<dm[2]<470. and abs(xyz[:,2].min())<.000006):
        raise ValueError(f"unexpected stool fixture dimensions or floor plane {dm}")
    Q=lambda t:next(o for n,o in O.items() if t in n)
    S=tree(Q("warm cast shell"));T=[tree(o) for n,o in O.items() if "warm cast shell" not in n]
    rays=0;proper_rims=0;floor=0;curl=0;pairs=0;thickness=[];tread=[]
    for h in BORES:
        x,y,w,r,_,_0,n=h
        # x/y in fixture coordinates are known before the outline remapping.
        for u,v in ((-.60,0.),(-.30,-.25),(-.25,.26),(0.,0.),(.26,-.25),(.32,.27),(.62,0.),(0.,.55),(0.,-.55)):
            a,b=outline(x+w*u,y+r*v)
            o=(a,b,.476)
            if S.ray_cast(o,(0.,0.,-1.),.115)[0] is not None:
                raise ValueError(f"{n} mold aperture blocked {x,y,u,v}")
            if n=="drain" and any(K.ray_cast(o,(0.,0.,-1.),.094)[0] is not None for K in T):
                raise ValueError("drain slot vents straight onto seat support")
            rays+=1
        for a in np.linspace(0,2*pi,8,endpoint=False):
            x,y=aperture(h,a,.0033)
            o=(x,y,.476);k=S.ray_cast(o,(0,0,-1),.090)[0]
            if k is None:raise ValueError("drain hole is an edge loss, not a closed through border")
            ll=S.ray_cast((x,y,.394),(0,0,1),.082)[0]
            if ll is None or not .0098<k[2]-ll[2]<.0185:raise ValueError("true seat wall thickness missing")
            proper_rims+=1;thickness.append((k[2]-ll[2])*1e3)
    for side,x in (("left",-1.),("right",1.)):
        B=tree(Q(side+" hollow"))
        if B.overlap(S):raise ValueError("bridge should connect through pads, not penetrate seat shell")
        for front,y in (("near",-1.),("far",1.)):
            saddle=tree(Q(side+" "+front+" under"));F=tree(Q(side+" "+front+" treaded"))
            if not(S.overlap(saddle) and B.overlap(saddle) and B.overlap(F)):
                raise ValueError("expected shell-pad, bridge-pad or rubber socket interface missing")
            pairs+=3
            cx=x*.188;cy=-.152 if y<0 else .149
            for rad in (.0076,.0121,.0168,.0207):
                for a in np.linspace(0,2*pi,12,endpoint=False):
                    loc=(cx+rad*cos(a),cy+.96*rad*sin(a),-.003)
                    hit=F.ray_cast(loc,(0,0,1),.008)[0]
                    if hit is None or abs(hit[2])>.000064:raise ValueError("a tread land does not seat at floor plane")
                    floor+=1
            for rad in (.01082,.01504,.01895):
                for a in np.linspace(0,2*pi,8,endpoint=False):
                    loc=(cx+rad*cos(a),cy+.96*rad*sin(a),-.003)
                    hit=F.ray_cast(loc,(0,0,1),.008)[0]
                    if hit is None or not .00078<hit[2]<.00139:raise ValueError("rubber concentric groove is a color line, not cut topology")
                    curl+=1;tread.append(hit[2]*1e3)
            # Actual core of each extruded metal leg does not have a solid end-cap.
            o=(cx,cy,.012)
            if B.ray_cast(o,(0,0,1),.016)[0] is not None:raise ValueError("hollow frame tube lumen lost")
    valley=S.ray_cast((.020,.022,.490),(0,0,-1),.09)[0]
    flank=S.ray_cast((.139,-.010,.49),(0,0,-1),.09)[0]
    if valley is None or flank is None or not .0045<flank[2]-valley[2]<.011:
        raise ValueError("center seat dish construction missing")
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("GLB corrupt")
            d=json.loads(f.read(l))
        imgs=d.get("images",[])
        if len(imgs)!=2 or any("bufferView" not in q for q in imgs):raise ValueError("missing portable seat texture data")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),welded_vertices=nv,closed_parts=len(O),
        openings_total=17,clear_drain_or_pickup_rays=rays,closed_solid_rim_witnesses=proper_rims,
        shell_wall_thickness_range_mm=[round(min(thickness),4),round(max(thickness),4)],
        distinct_landing_samples=floor,real_tread_groove_samples=curl,
        true_groove_depth_mm=[round(min(tread),4),round(max(tread),4)],correct_interface_pairs=pairs,
        center_to_wing_difference_mm=round((flank[2]-valley[2])*1e3,4),seated_load_slip_and_flow_not_tested=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*r) for r in parts()]
    O[0]["scope"]="Original non-certified fixed-height shower seat digital prop. True through slots, side holes, socket ferrules and hollow paired bridges. No loads, slip, drainage performance or setup guidance."
    O[0]["references"]="Etac Swift and Moen DN7060 public product photography for type context only; original seat form, aperture layout, color and framing."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(d),flush=True)

def box(name,loc,dim,mat,bevel):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=loc)
    o=bpy.context.object;o.name="Temporary backdrop "+name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat);o.hide_select=True
    if bevel:
        b=o.modifiers.new("Quiet glaze edges","BEVEL");b.width=bevel;b.segments=3
        w=o.modifiers.new("Continuous lighting normal","WEIGHTED_NORMAL");w.keep_sharp=True
    return o

def context():
    ws=shade("scene clay mortar","render-only backsplash clay",(.147,.112,.085),.86,0)
    wall=[shade("wall"+str(i),"render-only warm stone tile",c,.66+.025*i,.0)
          for i,c in enumerate(((.220,.186,.145),(.241,.201,.160),(.262,.210,.163),(.209,.174,.130)))]
    fs=[shade("floor"+str(i),"render-only warm moss limestone",c,.82,.0)
          for i,c in enumerate(((.167,.158,.132),(.156,.147,.123),(.172,.158,.129),(.184,.176,.152)))]
    box("stagger wall",(0.,.542,.554),(2.6,.025,1.2),ws,0.)
    for i in range(7):
        for j in range(-4,5):
            box("subway tile",(j*.266+.133*(i%2),.526,i*.148+.074),(.2624,.021,.1445),wall[(5*i+2*j+i*j)%4],.0013)
    for i in range(-4,2):
        for j in range(-4,5):
            box("floor stone",(j*.303,i*.304+.181,-.012),(.300,.301,.024),fs[(6*j+i*j+3*i)%4],.00145)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.090,.072,.057,1.)
    m.inputs["Roughness"].default_value=.925;m.inputs["Specular IOR Level"].default_value=.26
    floor.location.z=-.00015
    if view=="bath":floor.location.z=-.028;context()
    views={"hero":((.640,-.916,.656),(0.,0.,.229),.776,.88),
           "seat":((.287,-.477,.916),(0.,-.004,.426),.562,.85),
           "bath":((-.782,-1.090,.512),(0.,.004,.225),.780,.84)}
    pos,aim,s,r=views[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.40,"seat":-1.51,"bath":-1.50}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.19
    w.inputs["Color"].default_value=(.248,.220,.187,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.520,-.594,.844);o.data.energy=137.
            o.data.size=.678;o.data.size_y=.324;o.data.color=(1.,.908,.798)
        elif o.location.y>0:
            o.location=(.473,.294,.751);o.data.energy=109.
            o.data.size=.492;o.data.size_y=.176;o.data.color=(.889,.946,1.)
        else:
            o.location=(.543,-.590,.515);o.data.energy=44.
            o.data.size=.465;o.data.size_y=.263
        orient(o,aim)
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","seat","bath"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
