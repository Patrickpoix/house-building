"""H337 long-handled bath-water dipper, original Japanese bathing-room category.
Primary form references: Bartok Design Ladle with Handle, Harvia Wooden Ladle
36 cm. Deep fixed cup, real directed pour lip, cypress grip and blind ferrule.
Not a saucepan/bail bucket. Scene only; not capacity, food/water safety, water
temperature, watertightness, material or standing-load advice or certification.
"""
from math import cos,pi,sin,sqrt
from pathlib import Path
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H337"
N=172
HY=-.333
HE=2
ZH=.063
WL=.0504
M={}
# Inner floor, continuous flared wall, lip rounding, seamless exterior return.
CUP=((.005,.005,.01114,0.,0.),(.022,.021,.01134,0.,0.),
     (.039,.038,.01191,0.,0.),(.047,.046,.01351,0.,0.),
     (.050,.048,.01681,0.,0.),(.052,.050,.0230,0.,0.),
     (.0542,.0514,.03196,0.,0.),(.0562,.0529,.04550,.00010,0.),
     (.0575,.0540,.05608,.00043,.00024),(.05831,.05480,.06550,.00181,.00124),
     (.05926,.05572,.07349,.00565,.00410),(.06015,.05661,.08083,.01282,.00855),
     (.06085,.05732,.08234,.01671,.00988),(.06151,.05819,.08334,.01852,.01022),
     (.06241,.05917,.08406,.01924,.01024),(.06382,.06049,.08418,.01969,.01021),
     (.06506,.06188,.08380,.02043,.01010),(.06612,.06312,.08297,.02055,.00993),
     (.06678,.06371,.08123,.01937,.00958),(.06691,.06383,.07821,.01601,.00885),
     (.06637,.06310,.07242,.01103,.00682),(.06573,.06259,.06573,.00645,.00440),
     (.06477,.06162,.05537,.00198,.00073),(.06317,.06022,.04435,.00032,0.),
     (.06087,.05861,.03305,0.,0.),(.05824,.05662,.02286,0.,0.),
     (.05464,.05338,.01363,0.,0.),(.05051,.04944,.00828,0.,0.),
     (.04371,.04278,.00570,0.,0.),(.03201,.03180,.00498,0.,0.),
     (.01801,.01710,.00467,0.,0.),(.005,.005,.00460,0.,0.))
# y, width, z center, depth, subtle hand sweep. The last entries are the insertable key.
HANDLE=np.array((
   (-.3554,.0080,.06890,.0043,.00120),(-.349,.0108,.0689,.0059,.00110),
   (-.341,.01245,.0693,.00720,.00113),(-.325,.01365,.0699,.00755,.00110),
   (-.311,.01495,.0703,.00787,.00121),(-.295,.01542,.07022,.00807,.00140),
   (-.277,.0161,.0698,.00834,.00173),(-.259,.0162,.06920,.00832,.00190),
   (-.239,.0153,.0686,.0078,.00176),(-.219,.0143,.06785,.00723,.00148),
   (-.199,.0134,.06680,.00682,.00113),(-.179,.0128,.0660,.00662,.00077),
   (-.159,.0122,.06518,.00644,.00052),(-.137,.01174,.06428,.00634,.00022),
   (-.119,.01163,.06372,.00634,.00000),(-.105,.01135,.06312,.00603,.00000),
   (-.1013,.01047,.06305,.00571,.00000),(-.0935,.00937,.06302,.00541,.00000),
   (-.0861,.00916,.06300,.00532,.00000),(-.0787,.00904,.06300,.00530,.00000),
   (-.0753,.00872,.06300,.0050,.00000)))

def sp(x,p):
    return np.sign(x)*abs(x)**p

def loft(R,closed=False):
    k=len(R[0]);n=len(R);v=[tuple(p) for r in R for p in r]
    f=[(i*k+j,i*k+(j+1)%k,((i+1)%n)*k+(j+1)%k,((i+1)%n)*k+j)
          for i in range(n if closed else n-1) for j in range(k)]
    if not closed:f.extend((tuple(reversed(range(k))),tuple(range((n-1)*k,n*k))))
    return v,f

def cuppt(t,a,b,z,nose,down):
    ab=min(abs(t),abs(2*pi-t))
    grain=.00020*cos(3*t+.31)+.00014*sin(7*t+.14)
    x=a*sp(sin(t),.88)*(1.+.023*cos(t)-.072*sin(t)**2)
    y=b*sp(cos(t),.93)*(.995+.051*sin(t)**2)+nose*np.exp(-(ab/.316)**2.43)
    h=z-down*np.exp(-(ab/.263)**2.5)+grain*min(1.,a*26)
    return x,y,h

def cup():
    R=[[cuppt(j*2*pi/N,*s) for j in range(N)] for s in CUP]
    v,f=loft(R)
    C=[0 if j//N<15 else 1 for j in range(len(f)-2)]+[0,1]
    return v,f,C

def wood_at(y,u):
    P=HANDLE
    w,z,h,d=(np.interp(y,P[:,0],P[:,k]) for k in (1,2,3,4))
    return (d+w*u,z,h*(.58+.42*sqrt(max(0.,1-u*u))))

def handle():
    V=[];F=[];D={}
    Y=np.array(sorted(set(HANDLE[:,0]).union(set(np.linspace(-.320,-.106,58)))))
    jHole=list(Y).index(HANDLE[HE,0])
    def p(u,y,g):
        x,z,h=wood_at(y,u)
        z+=g*h
        k=(round(x,10),round(y,10),round(z,10))
        if k not in D:D[k]=len(V);V.append((x,y,z))
        return D[k]
    def raw(x,y,z):
        q=(round(x,10),round(y,10),round(z,10))
        if q not in D:D[q]=len(V);V.append((x,y,z))
        return D[q]
    for j,(a,b) in enumerate(zip(Y,Y[1:])):
        Q=((-1.,a),(1.,a),(1.,b),(-1.,b))
        B=[(ui+t*(uj-ui),yi+t*(yj-yi)) for (ui,yi),(uj,yj) in zip(Q,Q[1:]+Q[:1])
             for t in np.arange(6)/6]
        U=[p(u,y,1.) for u,y in B];L=[p(u,y,-1.) for u,y in B]
        if j==jHole:
            x0,z0,h0=wood_at(HY,0.);F0=[]
            for a,b,sg in ((.00553,.00664,-1.),(.00486,.00597,-.78),(.00486,.00597,.78),(.00556,.00667,1.)):
                R=[]
                for u,y in B:
                    x,_,_=wood_at(y,u)
                    X=(x-x0)/.0131;Y0=(y-HY)/.008
                    d=sqrt(X*X+Y0*Y0)
                    xx=x0+a*X/d;yy=HY+b*Y0/d
                    w,zz,hh=wood_at(yy,0.)
                    R.append(raw(xx,yy,zz+sg*hh*.989))
                F0.append(R)
        else:
            u=p(0.,(a+b)/2,1.);l=p(0.,(a+b)/2,-1.)
        for k in range(24):
            s=(k+1)%24
            if j==jHole:
                F.extend(((U[k],U[s],F0[-1][s],F0[-1][k]),(L[s],L[k],F0[0][k],F0[0][s])))
                for A,B1 in zip(F0,F0[1:]):F.append((A[s],A[k],B1[k],B1[s]))
            else:
                F.extend(((U[k],U[s],u),(L[s],L[k],l)))
            outer=(k in range(6,12) or k in range(18,24)
                   or (j==0 and k in range(0,6)) or (j==len(Y)-2 and k in range(12,18)))
            if outer:
                # Narrow continuous rounded vertical edge between the broad faces.
                uk,yk=B[k];ul,yl=B[s]
                def side(a,b,sg):
                    x,z,h=wood_at(b,a);w=z
                    bend=.00088*sg*abs(a)**6
                    return raw(x+bend,b,w)
                A0=side(uk,yk,np.sign(uk));B0=side(ul,yl,np.sign(ul))
                F.extend(((U[k],A0,B0,U[s]),(A0,L[k],L[s],B0)))
    return V,F

def socket(P,close=False):
    return loft([[(rx*cos(t),y,ZH+rz*sin(t)) for j in range(108) for t in (j*2*pi/108,)]
                  for y,rx,rz in P],close)

def ferrule():
    return socket((
       (-.06391,.0024,.0017),(-.06413,.00757,.00538),(-.06471,.01076,.00675),
       (-.07221,.01126,.00731),(-.08631,.01137,.00743),(-.0974,.01173,.00787),
       (-.10170,.01254,.00808),(-.10312,.01286,.00839),(-.10306,.01326,.00881),
       (-.10230,.01418,.00971),(-.09992,.01479,.01017),(-.08832,.01468,.01011),
       (-.07593,.01361,.00952),(-.06451,.01283,.00894),(-.06055,.01137,.00812),
       (-.05991,.01072,.00760),(-.05973,.00609,.00497)))

def ring():
    return socket(((-.0992,.01426,.00996),(-.09949,.01489,.01018),(-.09888,.01525,.01048),
                   (-.09798,.01531,.01055),(-.09649,.01515,.01036),(-.09655,.01453,.00996)),True)

def saddle():
    P=[]
    for r,h,Y in ((.0090,.0080,-.06706),(.0136,.0105,-.06676),(.01585,.0132,-.0651),
          (.01610,.01385,-.06363),(.01551,.01374,-.0617),(.01384,.01236,-.05876),
          (.00809,.0072,-.05836)):
        P.append([(r*cos(t),Y+.065*r*cos(t)**2,ZH-.0031+h*sin(t))
                    for j in range(96) for t in (j*2*pi/96,)])
    return loft(P)

def base_ring():
    return loft([[cuppt(j*2*pi/N,*s) for j in range(N)] for s in (
         (.0421,.0410,.00433,0.,0.),(.04554,.04481,.00335,0.,0.),(.05033,.04932,.00421,0.,0.),
         (.05173,.05054,.00681,0.,0.),(.05093,.04964,.00844,0.,0.),(.04811,.04723,.00854,0.,0.),
         (.04300,.04206,.00692,0.,0.))],True)

def parts():
    v,f,r=cup()
    return [(ID+" hollow deep hand scoop with molded pour mouth",(v,f),"bowl",r),
       (ID+" long tapered cypress grip with open heel eye",handle(),"wood",None),
       (ID+" cast bronze rear blind shaft ferrule",ferrule(),"metal",None),
       (ID+" graphite rear socket outer thin molded reveal",ring(),"shadow",None),
       (ID+" contoured saddle mounting boss exterior only",saddle(),"forest",None),
       (ID+" low stone sage resting foot below scoop",base_ring(),"shadow",None)]

def materials(out):
    for k,n,c,r,m in (
      ("inside","warm young cream hard enamel cup floor",(.571,.490,.373),.49,.045),
      ("forest","smoked olive soft satin cast scoop",(.202,.286,.218),.54,.13),
      ("wood","warm straight Japanese cypress-like grip",(.522,.363,.198),.51,.0),
      ("metal","quiet aged brass sleeve",(.469,.323,.162),.42,.67),
      ("shadow","dense dark sage rubber seam and foot",(.102,.136,.108),.74,.0)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.32
        M[k]=q
    t=out/"textures";t.mkdir()
    U=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];V=U.T
    x=U+.014*np.sin(2*pi*(1.4*V+.31*U))+.006*np.cos(2*pi*(4.1*V+.53*U))
    tone=.958+.056*np.sin(2*pi*(8.0*x+.33*V))-.115*(.5+.5*np.sin(2*pi*(36*x+.51*V)))**8
    tone+=.058*np.sin(2*pi*(67*x+.73*V))-.064*(.5+.5*np.sin(2*pi*(95*x+29*V)))*(.5+.5*np.sin(2*pi*(131*x+.38*V)))**7
    W=np.stack((.686*tone,.526*tone,.334*tone),-1)
    A=image_from_values(ID+" cypress directional warm grain",W,t/"cypress-grain.png","sRGB")
    B=image_from_values(ID+" cypress oiled roughness",.53+.041*np.sin(2*pi*(48*x+.23*V))+
                      .022*np.cos(2*pi*(177*x+1.3*V)),t/"cypress-rough.png","Non-Color")
    C=image_from_values(ID+" dry satin molded enamel",.53+.038*np.sin(2*pi*(286*U+431*V))*
                      np.cos(2*pi*(339*U-285*V)),t/"enamel-rough.png","Non-Color")
    D=image_from_values(ID+" bronze ferrule brushed finish",.423+.026*np.sin(2*pi*(407*U+1.1*V))+
                      .029*np.sin(2*pi*(513*U+2.8*V)),t/"brushed-bronze-rough.png","Non-Color")
    for k,im,s in (("wood",A,"Base Color"),("wood",B,"Roughness"),("inside",C,"Roughness"),
                      ("forest",C,"Roughness"),("metal",D,"Roughness")):
        nt=M[k].node_tree;x=nt.nodes.new("ShaderNodeTexImage");x.image=im
        nt.links.new(x.outputs["Color"],nt.nodes["Principled BSDF"].inputs[s])

def uvpt(x,y,z,q):
    return (.48+x/.157+1.03*z*q.x,.767+y/.516+.44*z*q.y)

def mesh(n,g,k,U):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    if U is not None:
        d.materials.append(M["inside"]);d.materials.append(M["forest"])
        for p,r in zip(d.polygons,U):p.material_index=r
    else:d.materials.append(M[k])
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
    d.update();uv=d.uv_layers.new(name="Longitudinal grain and mineral projector")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=uvpt(x,y,z,p.normal)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original domestic deep bath scoop with asymmetrical pour edge, captive external blind ferrule, shaped long grip and open hanging eye; never a manufacturer reproduction. Stylized material, no waterproofing, bearing, water handling or manufacturing claims."
    O[0]["references"]="Bartok Design Japanese bath ladle and official Harvia wooden long ladle product images; original olive enamel, cypress grain and matte bronze."
    bpy.context.view_layer.objects.active=O[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    D={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(D)!=6:raise ValueError(f"unexpected bath dipper mesh components {len(D)}")
    return sc,D

def bvh(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if not o.data.uv_layers.active or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces):
            raise ValueError(f"closed bath-vessel or join UV changed {n}")
        if "heel eye" in n and len(b.verts)-len(b.edges)+len(b.faces)!=0:
            raise ValueError("a real through hanging eye must be topologically open")
        if "molded pour mouth" in n and len(o.data.materials)!=2:
            raise ValueError("bath cup enamel faces no longer distinguish interior/exterior")
        nv+=len(b.verts);b.free()
    Dim=np.ptp(np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (118.<Dim[0]<139. and 420.<Dim[1]<448. and 77.<Dim[2]<89.):
        raise ValueError(f"distinct long bath dipper proportions drifted {Dim}")
    O=lambda s:next(o for n,o in obs.items() if s in n)
    C=bvh(O("deep hand scoop"));FR=bvh(O("blind shaft"))
    grip=O("heel eye");G=bvh(grip);P=bvh(O("mounting boss"))
    foot=bvh(O("resting foot"))
    if P.overlap(G) or C.overlap(G) or not FR.overlap(P) or not C.overlap(P) or not C.overlap(foot):
        raise ValueError("bath handle/mechanical landing did not seat or intervenes in cup")
    inside=[]
    for x,y in ((0.,0.),(.019,.019),(-.019,.019),(.020,-.023),(-.021,-.022),(0.,.033),(0.,-.034)):
        D=C.ray_cast((x,y,.114),(0.,0.,-1.),.130)[0]
        F=C.ray_cast((x,y,-.012),(0.,0.,1.),.081)[0]
        if D is None or F is None or not .0106<D.z<.015 or not .00415<D.z-F.z<.010:
            raise ValueError("solid cup floor with usable cavity no longer present")
        inside.append(D.z-F.z)
    lip=[]
    for a in (-.20,-.10,0.,.10,.20):
        x,y,z=cuppt(a,*CUP[15])
        p=C.ray_cast((x,y,.112),(0,0,-1),.078)[0]
        t=.942+abs(a)*.21
        x,y,z=cuppt(t,*CUP[15])
        q=C.ray_cast((x,y,.113),(0,0,-1),.078)[0]
        if p is None or q is None or not .0054<q.z-p.z<.013:
            raise ValueError(f"real narrow open pour lip versus supported side walls missing {a}")
        lip.append(q.z-p.z)
    eyes=0
    cx=wood_at(HY,0.)[0]
    for dx in (-.0021,0,.0021):
        for dy in (-.0032,0.,.0032):
            if G.ray_cast((cx+dx,HY+dy,.099),(0.,0.,-1.),.061)[0] is not None:
                raise ValueError("modeled heel hook is not open through wood stock")
            eyes+=1
    open_ends=0;gaps=[]
    for x,z in ((0,0),(.0018,.0016),(-.0018,.0016),(.0017,-.00148),(-.0020,-.00163)):
        o=(x,-.110,ZH+z)
        q=FR.ray_cast(o,(0.,1.,0.),.083)[0]
        if q is None or not -.067<q.y<-.063:
            raise ValueError("rear ferrule is not a true blind hollow socket")
        open_ends+=1
    for y in (-.101,-.096,-.089,-.082):
        p=FR.ray_cast((0.,y,ZH),(1.,0.,0.),.016)[0]
        q=G.ray_cast((0.,y,ZH),(1.,0.,0.),.016)[0]
        if p is None or q is None or not .00070<p.x-q.x<.0030:raise ValueError("wood tongue does not clear the genuine bronze socket wall")
        gaps.append(p.x-q.x)
    for y in (0.,-.002,-.0055,-.009,-.0145,-.020):
        R=Matrix.Translation((0.,y,0.))
        E=bvh(grip,R@grip.matrix_world)
        if E.overlap(FR) or E.overlap(P) or E.overlap(C):
            raise ValueError(f"actual wood grip intersects solid rear seat while translated {y}")
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,v,n,sz,k=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(sz))
        if len(d.get("images",[]))!=4 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("wood grain and surface textures not embedded")
    return dict(format=fmt,world_dimensions_mm=Dim.round(3).tolist(),actual_editable_meshes=len(obs),
        welded_vertices=nv,actual_cup_floor_probes=len(inside),measured_floor_thickness_minmax_mm=[
        round(min(inside)*1e3,4),round(max(inside)*1e3,4)],
        real_molded_pour_lip_probes=len(lip),minimum_pour_lip_drop_mm=round(min(lip)*1e3,4),
        real_heel_eye_clear_rays=eyes,blind_milled_socket_clear_rays=open_ends,
        minimum_sampled_grip_ferrule_gap_mm=round(min(gaps)*1e3,4),interference_free_join_display_poses=6,
        no_capacity_or_real_fluid_performance_claim=True)

def water():
    N0=54;L=[]
    for j in range(N):
        t=2*pi*j/N
        P=np.array([cuppt(t,*s) for s in CUP[:13]])
        x=np.interp(WL,P[:,2],P[:,0])*.979
        y=np.interp(WL,P[:,2],P[:,1])*.978
        L.append((x,y))
    V=[];F=[]
    for k in range(1,N0+1):
        s=k/N0
        for x,y in L:
            x*=s;y*=s
            z=WL+.00029*cos(172*x+253*y)*cos(194*y-131*x)*(1-s*s)
            V.append((x,y,z))
    V.append((0.,0.,WL+.00023))
    for k in range(N0-1):
        for j in range(N):
            q=(j+1)%N;F.append((k*N+q,(k+1)*N+q,(k+1)*N+j,k*N+j))
    for j in range(N):F.append((len(V)-1,(j+1)%N,j))
    d=bpy.data.meshes.new("Temporary simple water pose surface");d.from_pydata(V,[],F);d.update()
    for p in d.polygons:p.use_smooth=True
    m=bpy.data.materials.new("Temporary clear pale bathwater");m.use_nodes=True
    q=m.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(.865,.945,.910,1.)
    q.inputs["Roughness"].default_value=.089;q.inputs["IOR"].default_value=1.333
    q.inputs["Transmission Weight"].default_value=.993
    d.materials.append(m);o=bpy.data.objects.new("Temporary water posing, not part of object",d)
    bpy.context.scene.collection.objects.link(o)

def render(out,fmt,view,px,spp):
    D=out/f"{fmt}-{view}-{px}.png"
    if D.exists():raise FileExistsError(D)
    sc,obs=load(out,fmt);cam=studio(sc)
    g=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    w=g.data.materials[0].node_tree.nodes["Principled BSDF"]
    w.inputs["Base Color"].default_value=(.105,.083,.070,1.)
    w.inputs["Roughness"].default_value=.91;w.inputs["Specular IOR Level"].default_value=.22
    g.location.z=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)-.00031
    if view=="filled":
        water()
        w.inputs["Base Color"].default_value=(.100,.120,.101,1.)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.70 if view!="pourlip" else -1.91
    m=sc.world.node_tree.nodes["Background"];m.inputs["Strength"].default_value=.15
    m.inputs["Color"].default_value=(.228,.201,.183,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.211,-.198,.336) if view!="pourlip" else (-.099,-.100,.194)
            o.data.energy=29.1 if view!="pourlip" else 12.2
            o.data.size=.204;o.data.size_y=.080;o.data.color=(1.,.939,.869)
        elif o.location.y>0:
            o.location=(.217,.111,.211);o.data.energy=14.0 if view!="filled" else 19.7
            o.data.size=.149;o.data.size_y=.045;o.data.color=(.867,.920,1.)
        else:
            o.location=(.287,-.233,.206);o.data.energy=7.1
            o.data.size=.173;o.data.size_y=.097
        orient(o,(0.,-.076 if view=="pourlip" else -.105,.046))
    F={"hero":((.326,-.162,.312),(0.,-.131,.044),.494,.84),
       "pourlip":((.121,.110,.181),(0.,-.013,.050),.193,.82),
       "filled":((-.260,-.239,.365),(0.,-.127,.047),.500,.90)}
    pos,aim,s,r=F[view];cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    if view=="filled":
        sc.cycles.max_bounces=11;sc.cycles.transmission_bounces=7
    sc.render.filepath=str(D);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","pourlip","filled"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("pass the actual project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
