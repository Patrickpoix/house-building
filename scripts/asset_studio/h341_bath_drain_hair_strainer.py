"""H341 open-flow bathtub hair strainer, original warm washroom scene asset.
Primary function photos: Danco Tub Mesh Strainer and OXO Bathtub Drain Protector.
Removable perforated shell, fixed finger bridge and independent silicone-style
rim seat. No mode that plugs the drain, hydraulic or hair-capture test, material,
cleaning or universal accommodation claim. H336 is a local reference only.
"""
from math import atan2,cos,pi,sin,sqrt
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
from h336_freestanding_soaking_bathtub import DX,DY

ID="H341"
NC,NR=9,9
S0=.01758
ZB,ZT=.00186,.00284
N=2*(NC+NR)*4
Q=72
M={}
def loft(A,closed=False):
    n=len(A[0]);k=len(A);v=[tuple(p) for row in A for p in row]
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j)
         for i in range(k if closed else k-1) for j in range(n)]
    if not closed:f.extend((tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))))
    return v,f

def xy(u,v,R):
    return R*u*sqrt(max(0.,1.-.5*v*v)),R*v*sqrt(max(0.,1.-.5*u*u))

def slotfloor(i,j):
    return not((j in (0,NR-1) and i in (0,1,NC-2,NC-1)) or
               (i in (0,NC-1) and j in (1,NR-2)) or (i==NC//2 and j==0))

def floorholes():
    for j in range(NR):
        for i in range(NC):
            if not slotfloor(i,j):continue
            u=-1+2*(i+.5)/NC;v=-1+2*(j+.5)/NR
            x,y=xy(u,v,S0)
            r=.000705+.000098*cos(.78*i+.88*j)
            yield i,j,x,y,r

def per():
    D=[(-1+2*j/(NC*4),-1.) for j in range(NC*4)]
    D.extend((1.,-1+2*j/(NR*4)) for j in range(NR*4))
    D.extend((1-2*j/(NC*4),1.) for j in range(NC*4))
    D.extend((-1.,1-2*j/(NR*4)) for j in range(NR*4))
    return D

def walls():
    out=((S0,ZB),(.01911,.00319),(.02034,.00424),(.02123,.00563),
        (.02168,.00728),(.02204,.00885),(.02238,.01064),(.02258,.01203),
        (.02285,.01372),(.02299,.01552),(.02318,.0174),(.02330,.01959),
        (.02339,.02140),(.02364,.02277),(.0255,.02372),(.02689,.02417),
        (.02739,.02458))
    inn=((S0,ZT),(.01859,.00424),(.01934,.00515),(.02020,.00578),
        (.02056,.00736),(.02095,.00891),(.02124,.01069),(.02150,.01207),
        (.02168,.01375),(.02187,.01553),(.02202,.01744),(.02213,.01961),
        (.02226,.02145),(.02250,.02289),(.02336,.02414),(.0250,.02504),(.02625,.02522))
    return out,inn

def side_cut():
    return {(i,(8*k+j+(0 if i==3 else 4))%N) for k in range(18) for j in (2,3,4) for i in (3,7)}

def basket():
    V=[];F=[];D={}
    def point(x,y,z):
        q=tuple(round(k,11) for k in (x,y,z))
        if q not in D:D[q]=len(V);V.append((x,y,z))
        return D[q]
    def one(u,v,r,z):
        return point(*xy(u,v,r),z)
    H={(i,j):(x,y,r) for i,j,x,y,r in floorholes()}
    for j in range(NR):
        v0=-1+2*j/NR;v1=-1+2*(j+1)/NR
        for i in range(NC):
            u0=-1+2*i/NC;u1=-1+2*(i+1)/NC
            B=((u0,v0),(u1,v0),(u1,v1),(u0,v1))
            J=[(a+(c-a)*t,b+(d-b)*t) for (a,b),(c,d) in zip(B,B[1:]+B[:1]) for t in np.arange(4)/4]
            U=[one(u,v,S0,ZT) for u,v in J];L=[one(u,v,S0,ZB) for u,v in J]
            if (i,j) not in H:
                s=one((u0+u1)/2,(v0+v1)/2,S0,ZT);t=one((u0+u1)/2,(v0+v1)/2,S0,ZB)
            else:
                x,y,r=H[i,j];R=[]
                for rr,z in ((r*1.13,ZB),(r,ZB+.00021),(r,ZT-.00020),(r*1.15,ZT)):
                    F0=[]
                    for u,v in J:
                        X,Y=xy(u,v,S0);D0=sqrt((X-x)**2+(Y-y)**2)
                        F0.append(point(x+rr*(X-x)/D0,y+rr*(Y-y)/D0,z))
                    R.append(F0)
            for k in range(16):
                l=(k+1)%16
                if (i,j) in H:
                    F.extend(((L[k],L[l],R[0][l],R[0][k]),(U[l],U[k],R[-1][k],R[-1][l])))
                    for A,B in zip(R,R[1:]):F.append((A[k],A[l],B[l],B[k]))
                else:
                    F.extend(((U[l],U[k],s),(L[k],L[l],t)))
    out,inn=walls();order=per()
    O=[[one(u,v,r,z) for u,v in order] for r,z in out]
    I=[[one(u,v,r,z) for u,v in order] for r,z in inn]
    S=side_cut()
    for i in range(len(out)-1):
        for j in range(N):
            if (i,j) in S:continue
            k=(j+1)%N
            U=(O[i][j],O[i][k],O[i+1][k],O[i+1][j])
            L=(I[i][j],I[i][k],I[i+1][k],I[i+1][j])
            F.extend((U,tuple(reversed(L))))
            for pos,l in zip(((i-1,j),(i,k),(i+1,j),(i,(j-1)%N)),range(4)):
                if pos in S:
                    m=(l+1)%4
                    F.append((U[m],U[l],L[l],L[m]))
    R=[O[-1]]+[[one(u,v,r,z) for u,v in order]
       for r,z in ((.02752,.02496),(.02731,.02534),(.02678,.02556),(.02643,.02555))]+[I[-1]]
    for i in range(N):
        j=(i+1)%N
        for a,b in zip(R,R[1:]):F.append((a[i],a[j],b[j],b[i]))
    return V,F

def circle(profiles,closed=True,n=176):
    return loft([[(r*cos(t),r*sin(t),z) for j in range(n) for t in (j*2*pi/n,)]
                 for r,z in profiles],closed)

def seat():
    # Deliberately open centre. Recess above a narrow ledge catches the
    # rolled steel lip without surrounding or blocking its removable cage.
    return circle(((.02403,.02001),(.02567,.02028),(.02791,.02144),(.03071,.02293),
      (.03424,.02423),(.03735,.02493),(.04002,.02527),(.04152,.02552),
      (.04186,.02610),(.04170,.02691),(.04105,.02766),(.03949,.02817),
      (.03627,.02858),(.03337,.02859),(.03098,.02818),(.02915,.02760),
      (.02848,.02714),(.02831,.02663),(.02822,.02559),(.02815,.02428),
      (.02767,.02345),(.02677,.02315),(.02472,.02311),(.02421,.02253),
      (.02410,.02152)))

def rail():
    # Low flat brass finger bridge stays fixed to the lifted basket, never
    # pivots as a stopper and leaves flow on either side.
    P=((-0.02394,.0097,.02546,.00372,.00139),(-.02215,.0098,.02610,.00489,.00201),
        (-.01952,.0098,.02899,.00442,.00237),(-.01574,.0099,.03318,.00388,.0020),
        (-.01010,.0100,.03551,.00359,.00186),(-.00416,.01051,.03600,.00363,.00188),
        (.0000,.01092,.03611,.0037,.00189),(.00778,.01060,.03569,.00364,.00180),
        (.01528,.01003,.03344,.00382,.00191),(.02060,.00960,.02777,.00457,.00225),
        (.02339,.00970,.02570,.00440,.00152),(.02397,.00975,.02547,.00375,.00146))
    A=[]
    for k in range(len(P)-1):
        a,b=np.asarray(P[k]),np.asarray(P[k+1])
        for q in np.arange(7)/7.:
            # Linear X length with smoothly eased section; preserve actual
            # flat anchors without change of shape at a visual angle.
            r=q*q*(3.-2*q); x=a[0]+(b[0]-a[0])*q
            _,y,z,w,h=a+(b-a)*r
            A.append([(x,y+w*cos(t),z+h*sin(t)) for j in range(48) for t in (2*pi*j/48,)])
    x,y,z,w,h=P[-1];A.append([(x,y+w*cos(t),z+h*sin(t)) for j in range(48) for t in (2*pi*j/48,)])
    return loft(A)

def thumb():
    # Small thyme insert makes the shallow lift grasp legible in the photograph.
    A=[]
    for x,y,z,w,h in ((-.0078,.01023,.03701,.00189,.00067),
            (-.00725,.01031,.03757,.00249,.00109),(-.00608,.01053,.03782,.00289,.00113),
            (.00491,.01062,.03796,.00281,.00109),(.00699,.01056,.03769,.00248,.00098),
            (.0078,.01054,.03728,.00187,.00064)):
        A.append([(x,y+w*cos(t),z+h*sin(t)) for j in range(48) for t in (2*pi*j/48,)])
    return loft(A)

def accent():
    # Narrow molded reveal circles the outer support and remains farther outside
    # the drainage aperture, not a valve or replacement stopper.
    return circle(((.03892,.02504),(.03937,.02493),(.03988,.02510),(.04003,.02542),
            (.03984,.02575),(.03921,.02594),(.03872,.02570)))

def parts():
    return [(ID+" open formed microperforated deep strainer basket",basket(),"metal"),
       (ID+" permanent open terracotta supporting rim seat",seat(),"clay"),
       (ID+" low bronze fixed lift finger bridge",rail(),"metal"),
       (ID+" dark thyme lift bridge grip",thumb(),"sage"),
       (ID+" muted outer support edge thread",accent(),"sage")]

def materials(out):
    for k,n,c,r,m in (
       ("metal","warm brushed champagne stainless appearance",(.462,.393,.282),.39,.68),
       ("clay","quieter brown rose clay silicone style",(.399,.197,.143),.68,.024),
       ("sage","dark thyme overmold grip",(.149,.233,.157),.70,.012)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        P=q.node_tree.nodes["Principled BSDF"];P.inputs["Base Color"].default_value=q.diffuse_color
        P.inputs["Roughness"].default_value=r;P.inputs["Metallic"].default_value=m
        P.inputs["Specular IOR Level"].default_value=.31
        M[k]=q
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];V=U.T
    ab=np.sin(2*pi*(273*U+391*V))*np.cos(2*pi*(359*U-291*V))
    fine=np.sin(2*pi*(413*U+533*V))*np.cos(2*pi*(481*V-277*U))
    x=image_from_values(ID+" light axial marks brushed steel",
       .39+.028*np.sin(2*pi*(648*U+1.4*V))+.023*np.sin(2*pi*(329*U+3.7*V)),T/"champagne-steel-rough.png","Non-Color")
    y=image_from_values(ID+" clay silicone warm roughness",.68+.051*ab+.038*fine,T/"silicone-rough.png","Non-Color")
    for k,q in (("metal",x),("clay",y),("sage",y)):
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=q
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
    d.update();d.materials.append(M[k]);uv=d.uv_layers.new(name="Satin brushed perforation projector")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.493+x/.104+.57*z*p.normal.x,.483+y/.104+.49*z*p.normal.y)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update();o={x.name:x for x in sc.objects if x.type=="MESH"}
    if len(o)!=5:raise ValueError(f"different number of strainer parts after load {len(o)}")
    return sc,o

def tree(o,delta=None):
    m=o.matrix_world if delta is None else delta
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def ref(out,sc):
    root=out.parents[1]/"H336"
    for r in sorted(root.glob("r*"),reverse=True):
        f=r/"H336.glb"
        if not(f.is_file() and (r/"audit-blend.json").is_file() and (r/"audit-glb.json").is_file()):continue
        before=set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
        O=[o for o in sc.objects if o not in before and o.type=="MESH"]
        if len(O)!=7:raise ValueError("unexpected change in original H336 GLB")
        for o in O:o.name="Temporary "+o.name
        bpy.context.view_layer.update()
        return O,r.name
    raise FileNotFoundError("existing audited H336 actual drain reference is needed")

def lifted(n):
    return any(k in n for k in ("deep strainer basket","fixed lift finger","lift bridge grip"))

def fixture(out,sc,obs,keep=False):
    R,version=ref(out,sc)
    Tb=[tree(o) for o in R]
    F=tree(next(o for o in R if "open waste flange" in o.name))
    O=lambda q:next(o for n,o in obs.items() if q in n)
    C=tree(O("supporting rim seat"));A=tree(O("strainer basket"))
    v=[]
    for r in (.02860,.03106,.03476,.03755):
        for t in np.arange(16)*2*pi/16:
            x=r*cos(t);y=r*sin(t)
            a=F.ray_cast((DX+x,DY+y,.181),(0.,0.,-1.),.062)[0]
            b=C.ray_cast((x,y,.004), (0.,0.,1.),.034)[0]
            if a is None or b is None:raise ValueError("actual resting ring no longer spans H336 flange")
            v.append(a.z-b.z)
    Z=max(v)+.00027
    seats=[Z-d for d in v]
    if not .00024<=min(seats)<.00040 or max(seats)>.0015:
        raise ValueError("actual rim has excessive visual seating gap")
    S=[]
    T=Matrix.Translation((DX,DY,Z))
    for n,o in obs.items():
        X=tree(o,T@o.matrix_world)
        if any(X.overlap(a) for a in Tb):raise ValueError(f"real H336 installed solid clash {n}")
        S.append(X)
    through=0
    for i,j,x,y,r in floorholes():
        if any(k.ray_cast((DX+x,DY+y,.177),(0,0,-1),.119)[0] is not None for k in Tb+S):
            continue
        through+=1
    if through<47:raise ValueError(f"real installed open axial flow connections lost {through}")
    wall_gaps=[];pipe=tree(next(o for o in R if "waste tail" in o.name))
    for z in (.0039,.00793,.01295,.01849):
        for i in range(12):
            a=i*2*pi/12;d=(cos(a),sin(a),0.)
            r0=F.ray_cast((DX,DY,Z+z),d,.065)[0]
            if r0 is None:r0=pipe.ray_cast((DX,DY,Z+z),d,.065)[0]
            g=A.ray_cast((.032*d[0],.032*d[1],z),(-d[0],-d[1],0.),.024)[0]
            if r0 is None or g is None:continue
            t=(r0.x-DX-g.x)*d[0]+(r0.y-DY-g.y)*d[1]
            if t<.00048:raise ValueError("actual basket near drain nominal width violates clearance")
            wall_gaps.append(t*1e3)
    if len(wall_gaps)<27:raise ValueError("actual basket-to-waste clearance under-sampled")
    for z in (0.,.0025,.0059,.010,.018,.025):
        V=Matrix.Translation((DX,DY,Z+z))
        for n,o in obs.items():
            if lifted(n):
                P=tree(o,V@o.matrix_world)
                if any(P.overlap(s) for s in Tb):raise ValueError(f"actual lift out contacts the drain frame {z,n}")
    if keep:
        for o in obs.values():o.matrix_world=T@o.matrix_world
    else:
        for o in R:bpy.data.objects.remove(o,do_unlink=True)
    return dict(actual_fixture="H336 "+version+" audited GLB",actual_fixture_ring_probe_count=len(v),
        actual_fixture_display_ground_gap_minmax_mm=[round(min(seats)*1e3,4),round(max(seats)*1e3,4)],
        actual_installed_unobstructed_floor_apertures_into_bath_drain=through,
        actual_fixture_removal_no_interference_poses=6,actual_fixture_radial_samples=len(wall_gaps),
        actual_minimum_clearance_to_waste_mm=round(min(wall_gaps),4),fixture_world_display_height_mm=round(1e3*Z,5),
        fluid_or_hair_capture_not_validated=True)

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        B=bmesh.new();B.from_mesh(o.data);bmesh.ops.remove_doubles(B,verts=list(B.verts),dist=1.e-8)
        if not o.data.uv_layers.active or B.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in B.edges) or any(f.calc_area()<1.e-14 for f in B.faces):
            raise ValueError("actual mesh or UV is not closed and portable "+n)
        if "microperforated" in n:
            wanted=2-2*(len(list(floorholes()))+36)
            if len(B.verts)-len(B.edges)+len(B.faces)!=wanted:
                raise ValueError("actual through openings fail topological count")
        nv+=len(B.verts);B.free()
    dims=np.ptp(np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (82.<dims[0]<87. and 82.<dims[1]<87. and 35.<dims[2]<41.):
        raise ValueError(f"unexpected simple bath strainer outline {dims}")
    O=lambda q:next(o for n,o in obs.items() if q in n)
    A=tree(O("microperforated"));S=tree(O("supporting rim"))
    B=tree(O("fixed lift finger"));H=tree(O("lift bridge grip"))
    if not B.overlap(A) or not H.overlap(B):
        raise ValueError("actual finger bridge and handle insert aren't captured in the basin")
    hs=0;bars=0
    for i,j,x,y,r in floorholes():
        if A.ray_cast((x,y,.008),(0.,0.,-1.),.012)[0] is not None:
            raise ValueError(f"actual round floor perforation is blocked {i,j}")
        if A.ray_cast((x+r*1.34,y,.006),(0.,0.,-1.),.009)[0] is None:
            raise ValueError(f"actual load-free metal web between holes has collapsed {i,j}")
        hs+=1;bars+=1
    sp=0;order=per()
    for row,offset,z in ((3,0,.00645),(7,4,.01286)):
        for j in range(18):
            k=(8*j+offset+3)%N;a,b=xy(*order[k],1.0);d=(a,b,0.)
            # Local cast only between cup skins at the intended center slot.
            if A.ray_cast((.016*a,.016*b,z),d,.011)[0] is not None:
                raise ValueError(f"actual side flow notch is obstructed {row,j}")
            sp+=1
    gap=[]
    for t in np.arange(12)*2*pi/12:
        d=(cos(t),sin(t),0.);x,y=d[:2]
        a=A.ray_cast((.034*x,.034*y,.02512),(-x,-y,0),.021)[0]
        p=S.ray_cast((0,0,.02512),d,.035)[0]
        if a is None or p is None:
            raise ValueError("assembled basket roll or seat geometry missing")
        g=(p.x-a.x)*x+(p.y-a.y)*y
        if not .00042<g<.0020:raise ValueError(f"actual roll-lip clearance invalid {g}")
        gap.append(g)
    for z in (0.,.0015,.0048,.010,.016,.023):
        T=Matrix.Translation((0.,0.,z))
        for n,o in obs.items():
            if lifted(n) and tree(o,T@o.matrix_world).overlap(S):
                raise ValueError(f"actual strainer assembly cannot lift through the rim {z,n}")
    M0=fixture(out,sc,obs)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,h,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or p.stat().st_size!=n:raise ValueError("bad GLB")
            d=json.loads(f.read(h))
        if len(d.get("images",[]))!=2 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("portable metal and elastomer roughness maps missing")
    return dict(format=fmt,world_dimensions_mm=dims.round(3).tolist(),actual_editable_parts=len(obs),welded_vertices=nv,
        actual_open_bottom_pores=hs,actual_neighboring_metal_web_rays=bars,actual_open_side_windows=sp,
        actual_seat_clearance_probes=len(gap),actual_minimum_basket_to_seat_clearance_mm=round(min(gap)*1e3,4),
        actual_removable_basket_poses=6,**M0)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original bath drain hair strainer without a plug. Real holes, separate permanently open support rim and removable basket. Matched to the H336 digital fixture only; no flow, capture, physical fit or water safety claims."
    O[0]["reference"]="Official Danco tub mesh strainer and OXO bathtub drain protector images informed product function. No branded details, image scans or meshes copied."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    g=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    q=g.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.100,.077,.062,1.)
    q.inputs["Roughness"].default_value=.90;q.inputs["Specular IOR Level"].default_value=.23
    stage=np.array((0.,0.,.017))
    g.location.z=.0015
    if view=="basket":
        for n,o in obs.items():
            p=(.048,-.009,.003) if lifted(n) else (-.030,.006,-.016)
            o.matrix_world=Matrix.Translation(p)@o.matrix_world
        g.location.z=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)-.00025
    if view=="installed":
        A=fixture(out,sc,obs,True)
        stage=np.array((DX,DY,A["fixture_world_display_height_mm"]*.001+.022))
        g.location.z=.0019
        print("H341 final fixture display "+json.dumps(A),flush=True)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.72 if view!="installed" else -1.61
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.14
    w.inputs["Color"].default_value=(.230,.205,.184,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=tuple(stage+(-.122,-.101,.181));o.data.energy=9.1 if view!="installed" else 13.5
            o.data.size=.129;o.data.size_y=.060;o.data.color=(1.,.954,.894)
        elif o.location.y>0:
            o.location=tuple(stage+(.136,.129,.105));o.data.energy=6.4 if view!="installed" else 8.7
            o.data.size=.106;o.data.size_y=.037;o.data.color=(.883,.933,1.)
        else:
            o.location=tuple(stage+(.156,-.112,.081));o.data.energy=2.8
            o.data.size=.122;o.data.size_y=.080
        orient(o,stage)
    x,y,z=stage
    P={"hero":((.110,-.145,.160),(0.,-.001,.019),.112,.93),
       "basket":((.071,-.153,.155),(.011,-.001,.015),.170,.83),
       "installed":((x+.170,y-.200,z+.250),(x,y,z),.151,.88)}
    pos,aim,s,r=P[view];cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",required=True,type=Path);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","basket","installed"),default="hero")
    p.add_argument("--size",default=1280,type=int);p.add_argument("--samples",default=64,type=int)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use actual local root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
