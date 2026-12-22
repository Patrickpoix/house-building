"""H330 curved two-way-body dry brush with a real sliding head, not a medical device.
Visual product-type references: Hydrea London Professional Vegan Dry Body Brush
with Long Curved Detachable Handle, Yerba Prima Tampico Skin Brush; original
warm smoked oak silhouette, slotted tuft plate and thyme cotton palm strap.
"""
from math import cos, pi, sin, sqrt
from pathlib import Path
import argparse, json, re, struct, sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H330"
M={}
CX,CY=9,12
HY=.105
FACE=.0184
HEIGHT=.0229
FIBERS=41
SKIP={(i,j) for i in (0,1,7,8) for j in (0,11)} | {(i,j) for i in (0,8) for j in (1,10)}
COLORS=4

def loom():
    return [],[]

def add(g,h):
    v,f=g;w,q=h;k=len(v);v.extend(w);f.extend(tuple(k+i for i in a) for a in q)
    return g

def loft(rings,closed=False):
    n=len(rings[0]);k=len(rings);v=[tuple(p) for r in rings for p in r]
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j)
       for i in range(k if closed else k-1) for j in range(n)]
    if not closed:f.extend((tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))))
    return v,f

def smooth_poly(Q,s=.18,n=7):
    Path=[]
    for j,b in enumerate(Q):
        A,C=Q[j-1],Q[(j+1)%len(Q)]
        Path.extend(tuple(b[k]+s*((1-t)**2*(A[k]-b[k])+t*t*(C[k]-b[k]))
                    for k in range(len(b))) for t in np.linspace(0,1,n))
    return Path

def tube(P,R,n=7,closed=False,axis=(1.,0.,0.)):
    p=np.asarray(P)
    if closed:t=np.roll(p,-1,0)-np.roll(p,1,0)
    else:t=np.vstack((p[1]-p[0],p[2:]-p[:-2],p[-1]-p[-2]))
    t/=np.linalg.norm(t,axis=1)[:,None]
    d=np.broadcast_to(axis,t.shape).copy()
    bad=abs(np.einsum("ij,ij->i",d,t))>.97;d[bad]=(0.,0.,1.)
    bad=abs(np.einsum("ij,ij->i",d,t))>.97;d[bad]=(0.,1.,0.)
    a=np.cross(t,d);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(t,a)
    r=np.broadcast_to(R,(len(p),))[:,None]
    return loft(np.stack([p+r*(a*cos(2*pi*j/n)+b*sin(2*pi*j/n)) for j in range(n)],axis=1),closed)

def xy(u,v,a=.0395,b=.0610):
    return a*u*(.49+.51*sqrt(max(.03,1.-.94*v*v))),HY+b*(v+.078*v**7*(1.-u*u))

def ports():
    for j in range(CY):
        for i in range(CX):
            if (i,j) not in SKIP:
                u=-1+2*(i+.5)/CX;v=-1+2*(j+.5)/CY
                x,y=xy(u,v)
                yield i,j,x,y, .00197+.00017*sin(.7*i+1.2*j)

def panel():
    # Single solid wood head with contoured perimeter and independently milled blind sockets.
    V=[];F=[];idx={}
    def p(x,y,z):
        key=tuple(round(k,11) for k in (x,y,z))
        if key not in idx:idx[key]=len(V);V.append((x,y,z))
        return idx[key]
    D={(i,j):(x,y,r) for i,j,x,y,r in ports()}
    rs=4
    for j in range(CY):
        v0=-1+2*j/CY; v1=-1+2*(j+1)/CY
        for i in range(CX):
            u0=-1+2*i/CX;u1=-1+2*(i+1)/CX
            Q=((u0,v0),(u1,v0),(u1,v1),(u0,v1))
            B=[xy(a[0]+(b[0]-a[0])*k/rs,a[1]+(b[1]-a[1])*k/rs)
                    for a,b in zip(Q,Q[1:]+Q[:1]) for k in range(rs)]
            L=[p(x,y,FACE) for x,y in B]
            if (i,j) not in D:
                c=p(*xy((u0+u1)/2,(v0+v1)/2),FACE)
                for k in range(4*rs):F.append((L[k],L[(k+1)%(4*rs)],c))
                continue
            x,y,r=D[i,j]; A=[]
            for z,t in ((FACE,1.10),(FACE+.00063,1.),(HEIGHT-.00064,1.),(HEIGHT,.87)):
                W=[]
                for X,Y in B:
                    d=sqrt((X-x)**2+(Y-y)**2)
                    W.append(p(x+t*r*(X-x)/d,y+t*r*(Y-y)/d,z))
                A.append(W)
            c=p(x,y,HEIGHT)
            for k in range(4*rs):
                l=(k+1)%(4*rs)
                F.append((L[k],L[l],A[0][l],A[0][k]))
                for a,b in zip(A,A[1:]):F.append((a[k],a[l],b[l],b[k]))
                F.append((A[-1][k],A[-1][l],c))
    R=[(-1+2*j/(CX*rs),-1.) for j in range(CX*rs)]
    R.extend((1.,-1+2*j/(CY*rs)) for j in range(CY*rs))
    R.extend((1-2*j/(CX*rs),1.) for j in range(CX*rs))
    R.extend((-1.,1-2*j/(CY*rs)) for j in range(CY*rs))
    A=[]
    for a,b,z,q in ((.0395,.0610,FACE,0.),(.0413,.0630,.0191,0.),(.0421,.064,.0211,0.),
                        (.0424,.0642,.0262,0.),(.0420,.0636,.0300,0.),(.0408,.0624,.0332,0.),
                        (.0388,.0603,.0348,0.),(.0365,.0577,.0356,.0003),
                        (.031,.0499,.03615,.0004),(.021,.033,.03635,.0002),(.010,.015,.03660,0.)):
        A.append([p(*xy(u,v,a,b),z+q*(1-u*u)*(1-v*v)) for u,v in R])
    c=p(0.,HY,.03662)
    for j in range(len(R)):
        k=(j+1)%len(R)
        for a,b in zip(A,A[1:]):F.append((a[k],a[j],b[j],b[k]))
        F.append((A[-1][k],A[-1][j],c))
    return V,F

def handle():
    P=np.array([
       (-.279,0.,.0490,.0080,.0044),(-.273,0.,.0491,.0108,.0060),(-.258,-.0005,.0495,.0131,.0075),
       (-.23,-.0012,.0525,.0141,.0084),(-.197,-.0016,.0573,.01415,.0086),(-.161,-.0007,.0621,.0131,.0081),
       (-.120,.002,.0653,.0117,.0071),(-.080,.004,.0641,.0105,.0069),(-.043,.0046,.0593,.0100,.0069),
       (-.011,.003,.0531,.0095,.00695),(.016,.001,.0476,.00905,.00685),(.035,0.,.0459,.00805,.00682),
       (.0448,0.,.04525,.00770,.0061),(.0477,0.,.0449,.0069,.0055)])
    Y=np.linspace(P[0,0],P[-1,0],108)
    def cat(y):
        k=max(0,min(len(P)-2,int(np.searchsorted(P[:,0],y,side="right")-1)))
        b,c=P[k],P[k+1]
        a=P[k-1] if k>0 else 2*b-c
        d=P[k+2] if k+2<len(P) else 2*c-b
        u=(y-b[0])/(c[0]-b[0]);l=c[0]-b[0]
        m=(c[1:]-a[1:])/(c[0]-a[0]);n=(d[1:]-b[1:])/(d[0]-b[0])
        return (2*u**3-3*u*u+1)*b[1:]+(u**3-2*u*u+u)*l*m+(-2*u**3+3*u*u)*c[1:]+(u**3-u*u)*l*n
    A=[]
    for y in Y:
        x,z,w,h=cat(y)
        A.append([(x+w*np.sign(cos(t))*abs(cos(t))**.81,y,z+h*sin(t))
                  for j in range(52) for t in (2*pi*j/52,)])
    return loft(A)

def heel():
    return loft([[(a*cos(t),-.286+b*sin(t),z) for j in range(72) for t in (2*pi*j/72,)]
                 for a,b,z in ((.0082,.0156,.0444),(.0101,.0168,.0460),(.0104,.0169,.0517),
                        (.0095,.0160,.0540),(.0060,.0071,.0541),(.0048,.0058,.0528),
                        (.0048,.0058,.0462),(.0060,.0071,.0444))],True)

def heel_loop():
    # Cord passes up through the real wooden heel eye, then round the cable exit.
    P=[]
    for i in range(164):
        t=2*pi*i/164
        P.append((.00042+.0116*sin(t)**3,-.3047+.0187*cos(t),.0490+.0124*sin(t)))
    p=np.asarray(P);g=loom()
    for sign in (-1,1):
        x=2*pi*np.arange(len(p))/len(p)
        a=p+sign*.00046*np.column_stack((np.cos(19*x),np.zeros(len(x)),np.sin(19*x)))
        add(g,tube(a,.00057,8,True,axis=(0.,0.,1.)))
    return g

def male():
    profile=smooth_poly(((-.00755,.0382),(.00755,.0382),(.00773,.0387),(.00593,.0440),
          (.00576,.0467),(.00540,.0478),(-.00540,.0478),(-.00576,.0467),(-.00593,.0440),(-.00773,.0387)),.14,5)
    return loft([[(x*.94,Y,.0410+(z-.0410)*.89) for x,z in profile] if j in (0,4)
                 else [(x,Y,z) for x,z in profile]
                 for j,Y in enumerate((.031,.035,.095,.1090,.1112))])

def rail(sign):
    profile=smooth_poly(((.00885,.0349),(.01375,.0349),(.0142,.03550),(.0142,.04455),
        (.0136,.04523),(.00668,.04523),(.00639,.04475),(.00878,.03838),(.00894,.0376)),.12,5)
    return loft([[(sign*(x+(.00075 if j in (0,4) and x<.009 else 0.)),Y,z) for x,z in profile]
                for j,Y in enumerate((.0535,.0548,.076,.115,.1161))])

def stop():
    profile=smooth_poly(((-.0138,.0348),(.0138,.0348),(.0142,.03520),(.0142,.0404),
                 (.0132,.0417),(-.0132,.0417),(-.0142,.0404),(-.0142,.03520)),.17,6)
    return loft([[(x,Y,z) for x,z in profile] for Y in (.1157,.1163,.1204,.1212)])

def strip(a,b,style):
    z0=.0348
    E=[]
    for x in np.linspace(-.0326,.0326,81):
        u=x/.0326
        q=z0+.0279*(1.-u**4)+.0011*sin(pi*u)+(.00028 if style=="accent" else 0.)
        shape=smooth_poly(((a,q-.00092),(b,q-.00092),(b,q+.00072),(a,q+.00072)),.25,4)
        E.append([(x+.0010*sin(pi*(y-.122)/.026),y+.00080*cos(2*pi*u),z)
                  for y,z in shape])
    return loft(E)

def stitch():
    g=loom()
    for y in (.1110,.1330):
        for x in np.linspace(-.0310,.0310,37):
            Q=[]
            for t in np.linspace(-1,1,7):
                X=x+.00063*t;u=X/.0326
                z=.0348+.0279*(1.-u**4)+.0011*sin(pi*u)+.00073+.00020*(1.-t*t)
                yy=y+.00080*cos(2*pi*u)+.00026*t
                Q.append((X+.0010*sin(pi*(yy-.122)/.026),yy,z))
            add(g,tube(Q,.000159,7,axis=(0.,0.,1.)))
    return g

def anchor(x):
    return loft([[(x+r*cos(t),.122+r*sin(t),z-.196*abs(x+r*cos(t)-x))
                  for j in range(56) for t in (2*pi*j/56,)]
                  for r,z in ((.00265,.0356),(.0033,.03638),(.0033,.0380),(.00262,.0390),(.00160,.03913))])

def bristles():
    gen=np.random.default_rng(330041)
    k=[loom() for _ in range(COLORS)]
    for i,j,x,y,r in ports():
        phase=gen.uniform(0,2*pi);group=gen.uniform(-.0013,.0013)
        for b in range(FIBERS):
            t=2*pi*b*.61803398875+phase+gen.uniform(-.082,.082)
            D=np.array((cos(t),sin(t),0.))
            d=r*.81*sqrt((b+.38)/FIBERS)
            root=np.array((x,y,HEIGHT-.00110))+d*D
            L=gen.uniform(.0141,.0177)+group-.00105*abs((j-4.5)/CY)
            curve=D*gen.uniform(.00059,.00155)+np.array((.00052*np.sign(x),-.00026,0.))
            P=[root,root+(0.,0.,-.004),root+(.38*curve)+(0.,0.,-.56*(L+.004)),
                    root+(.83*curve)+(0.,0.,-(L+.003)),root+curve+(0.,0.,-(L+.004))]
            R=gen.uniform(.000088,.000130)
            C=gen.choice(COLORS,p=(.23,.42,.25,.10))
            add(k[C],tube(P,R*np.array((1.,1.,.95,.70,.43)),7))
    return k

def parts():
    k=bristles()
    return [(ID+" smoked oak oval head with blind tuft sockets",panel(),"wood"),
       (ID+" long curved smoked oak reach handle",handle(),"wood"),
       (ID+" ash heel through eye",heel(),"wood"),
       (ID+" padded woven thyme palm strap",strip(.1086,.1354,"body"),"strap"),
       (ID+" narrower muted cinnamon strap line",strip(.1210,.1234,"accent"),"stripe"),
       (ID+" independent visible edge textile seams",stitch(),"seam"),
       (ID+" palm strap aged brass pin left",anchor(-.0317),"brass"),
       (ID+" palm strap aged brass pin right",anchor(.0317),"brass"),
       (ID+" tapered removable handle tongue",male(),"dark"),
       (ID+" dovetail holding guide left",rail(-1),"dark"),
       (ID+" dovetail holding guide right",rail(1),"dark"),
       (ID+" dovetail head end stop",stop(),"dark"),
       (ID+" braided independent heel loop",heel_loop(),"cord")]+[
       (ID+f" independent natural tuft filaments {i}",g,"br"+str(i)) for i,g in enumerate(k)]

def materials(out):
    for k,n,c,r,m in (
       ("wood","steam-darkened honey oak",(.366,.192,.091),.52,.0),
       ("strap","thyme tape dense earthy weave",(.162,.219,.147),.79,.0),
       ("stripe","cinnamon woven center accent",(.451,.233,.126),.79,.0),
       ("seam","oat woven seams",(.488,.353,.236),.81,.0),
       ("brass","smoked warm rivet brass",(.428,.267,.117),.39,.72),
       ("dark","dark manganese-bronze joint",(.166,.117,.083),.41,.57),
       ("cord","natural flax hanging loop",(.454,.334,.207),.82,.0),
       ("br0","dark down tan brush fiber",(.372,.239,.139),.73,.0),
       ("br1","wheaten honey brush fiber",(.507,.358,.231),.69,.0),
       ("br2","oat gold dyed brush fiber",(.629,.500,.337),.71,.0),
       ("br3","cream thread glints fine brush fiber",(.696,.557,.383),.67,.0)):
        mat=bpy.data.materials.new(ID+" "+n);mat.diffuse_color=(*c,1.);mat.use_nodes=True
        q=mat.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=mat.diffuse_color
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.28
        if k.startswith("br"):q.inputs["Sheen Weight"].default_value=.20
        M[k]=mat
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,2048,dtype=np.float32)[None,:];V=U.T
    x=U+.014*np.sin(2*pi*(2.2*V+.53*U))+.006*np.sin(2*pi*(6.6*V+U))
    winter=(.5+.5*np.sin(2*pi*(29*x+.33*np.sin(2*pi*(3.3*x+.17*V)))))**11
    pores=(.5+.5*np.sin(2*pi*(143*x+1.3*V)))**8*(.5+.5*np.sin(2*pi*(51*V+6*x)))**7
    shade=.93-.17*winter-.10*pores+.067*np.sin(2*pi*(9*x+.24*V))+.043*np.sin(2*pi*(55*x+1.1*V))
    colored=np.stack((.554*shade,.366*shade,.232*shade),-1)
    wood=image_from_values(ID+" packed longitudinal oak grain",colored,T/"smoked-oak-color.png","sRGB")
    rough=.53+.044*winter+.026*np.sin(2*pi*(142*x+V))+.018*pores
    rwood=image_from_values(ID+" packed oak grain roughness",rough,T/"smoked-oak-rough.png","Non-Color")
    woven=.79+.073*np.sin(2*pi*168*U)*np.sin(2*pi*209*V)+.031*np.sin(2*pi*(193*U+147*V))
    rcloth=image_from_values(ID+" cotton construction mapping",woven,T/"cotton-weave-rough.png","Non-Color")
    for k,im,s in (("wood",wood,"Base Color"),("wood",rwood,"Roughness"),
                   ("strap",rcloth,"Roughness"),("stripe",rcloth,"Roughness")):
        nt=M[k].node_tree;q=nt.nodes.new("ShaderNodeTexImage");q.image=im
        nt.links.new(q.outputs["Color"],nt.nodes["Principled BSDF"].inputs[s])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
    d.update();d.materials.append(M[k]);uv=d.uv_layers.new(name="Longitudinal wood-face grain and material projection")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for i in p.loop_indices:
            x,y,z=d.vertices[d.loops[i].vertex_index].co
            uv.data[i].uv=(.48+x/.097+1.7*z*p.normal.x,.72+y/.482+.48*z*p.normal.y)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);obs=[mesh(*q) for q in parts()]
    obs[0]["scope"]="Static household body brush. Original independently modeled heathered fibers, blind wood sockets, sliding joint, real storage eye and three-dimensional fabric strap. No medical or grip performance claims."
    obs[0]["reference"]="Manufacturer product imagery: Hydrea London long curved detachable dry body brush and Yerba Prima Tampico Skin Brush. No copied geometry, scan, labels or imagery."
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        data=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
        print(ID+" "+fmt+" "+json.dumps(data),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=COLORS+13:raise ValueError(f"component count for original brush differs: {len(obs)}")
    return sc,obs

def tree(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0;fiber_count=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1.e-14 for p in bm.faces):
            raise ValueError("actual format has invalid UV, nominal volume or topology: "+n)
        if "natural tuft" in n:
            unseen=set(bm.verts)
            while unseen:
                todo=[unseen.pop()];n0=1
                while todo:
                    v=todo.pop()
                    for e in v.link_edges:
                        w=e.other_vert(v)
                        if w in unseen:
                            unseen.remove(w);todo.append(w);n0+=1
                if n0!=35:raise ValueError(f"fiber continuity/independence changed {n0}")
                fiber_count+=1
        nv+=len(bm.verts);bm.free()
    if fiber_count!=FIBERS*len(list(ports())):
        raise ValueError(f"independent closed fiber count changed {fiber_count}")
    dim=np.ptp(np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (83<dim[0]<86 and 485<dim[1]<500 and 65<dim[2]<82):
        raise ValueError(f"brush world envelope drifted {dim}")
    get=lambda s:next(o for n,o in obs.items() if s in n)
    head=tree(get("oval head"));strap=tree(get("thyme palm"));heel0=tree(get("heel through"))
    male0=get("handle tongue");handle0=get("reach handle")
    posts=[tree(get(i)) for i in ("guide left","guide right","head end stop")]
    roots=[];bore_checks=0
    F=[tree(o) for n,o in obs.items() if "natural tuft" in n]
    for i,j,x,y,r in ports():
        a=head.ray_cast((x,y,.011),(0.,0.,1.),.025)[0]
        b=head.ray_cast((x+r*1.26,y,.011),(0.,0.,1.),.025)[0]
        if a is None or not .02285<a.z<.02295 or b is None or not .01835<b.z<.01846:
            raise ValueError(f"actual socket depth or undrilled shoulder changed {i,j,a,b}")
        bore_checks+=1
        if (i+j)%3!=0:continue
        count=0
        for t in (0.,pi/3,2*pi/3):
            d=(cos(t),sin(t),0.)
            o=(x-.0017*d[0],y-.0017*d[1],.02013)
            if any(B.ray_cast(o,d,.0034)[0] is not None for B in F):count+=1
        if count<2:raise ValueError(f"actual fiber group has no roots inside its socket {i,j,count}")
        roots.append(count)
    gaps=[];lug=tree(male0)
    for z in (.039,.0402,.0415,.043):
        for y in (.061,.084,.103):
            a=lug.ray_cast((0.,y,z),(1.,0.,0.),.014)[0]
            b=posts[1].ray_cast((0.,y,z),(1.,0.,0.),.016)[0]
            if a is None or b is None or not .00023<b.x-a.x<.0024:
                raise ValueError(f"joint right groove clearance not realized {y,z}")
            gaps.append(b.x-a.x)
    for dy in (0.,-.006,-.019,-.032,-.046,-.061,-.078):
        W=Matrix.Translation((0.,dy,0.))
        for o in (male0,handle0):
            T=tree(o,W@o.matrix_world)
            if any(T.overlap(m) for m in posts+[head,strap]):
                raise ValueError(f"handle translated through wood, strap or rails {dy,o.name}")
    loops=0
    for x in (-.0026,0.,.0026):
        if heel0.ray_cast((x,-.287,.065),(0.,0.,-1.),.032)[0] is not None:
            raise ValueError("solid geometry occupies the heel eye")
        loops+=1
    below=[]
    for x in (-.016,-.008,0.,.008,.016):
        a=strap.ray_cast((x,.124,.042),(0.,0.,1.),.026)[0]
        b=head.ray_cast((x,.124,.046),(0.,0.,-1.),.022)[0]
        if a is None or b is None or a.z-b.z<.022:
            raise ValueError(f"actual passage under palm strap is too narrow {x}")
        below.append(a.z-b.z)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,v,n,length,k=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("invalid GLB")
            d=json.loads(f.read(length))
        if len(d.get("images",[]))<3 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("wood grain or textile finish lost on portability")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),editable_meshes=len(obs),
        welded_vertices=nv,independently_milled_blind_sockets=bore_checks,independent_closed_tuft_filaments=fiber_count,
        actual_root_capture_groups=len(roots),root_rays_inside_sockets=sum(roots),
        actual_channel_min_side_clearance_mm=round(min(gaps)*1e3,4),assembled_clearance_probe_locations=len(gaps),
        independent_slider_pose_checks=7,actual_heel_eye_rays=loops,
        actual_palm_strap_min_passage_mm=round(min(below)*1e3,3))

def render(out,fmt,view,px,spp):
    dst=out/f"{fmt}-{view}-{px}.png"
    if dst.exists():raise FileExistsError(dst)
    sc,obs=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.046,.036,.030,1.)
    p.inputs["Specular IOR Level"].default_value=.21
    for n,o in obs.items():
        h=any(k in n for k in ("reach handle","heel through","handle tongue","heel loop"))
        if view in ("hero","tufts"):
            o.matrix_world=Matrix.Translation((0.,0.,.074))@Matrix.Rotation(pi,4,"Y")@o.matrix_world
        elif not h:
            o.matrix_world=Matrix.Translation((.101,-.145,0.))@o.matrix_world
    floor.location.z=-.013 if view!="detached" else -.0008
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.77 if view!="tufts" else -2.05
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.234,.208,.185,1.)
    bg.inputs["Strength"].default_value=.13
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.270,-.15,.392) if view!="tufts" else (-.111,.087,.173)
            o.data.energy=24.0 if view!="tufts" else 7.1
            o.data.size=.263;o.data.size_y=.149
        elif o.location.y>0:
            o.location=(.194,.217,.267) if view!="tufts" else (.076,.226,.088)
            o.data.energy=15.6 if view!="tufts" else 4.1
            o.data.size=.242;o.data.size_y=.056;o.data.color=(.881,.942,1.)
        else:
            o.location=(.262,-.216,.290)
            o.data.energy=4.7 if view!="tufts" else 1.7
            o.data.size=.254;o.data.size_y=.188
        orient(o,(0.,.090,.056) if view=="tufts" else (.024,-.093,.029))
    V={
        "hero":((.458,-.125,.477),(.001,-.079,.040),.552,.73),
        "tufts":((-.183,.141,.174),(0.,.101,.054),.158,.75),
        "detached":((.434,-.166,.520),(.039,-.125,.028),.501,.73)}
    pos,aim,scale,ratio=V[view]
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.location=pos;orient(cam,aim)
    sc.render.resolution_x=px;sc.render.resolution_y=round(ratio*px);sc.cycles.samples=spp
    if view=="tufts":
        sc.cycles.adaptive_threshold=.003
        sc.cycles.use_denoising=False
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","tufts","detached"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid exclusive revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("pass the actual local project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
