"""H334 open crown shampoo rinse visor, a static domestic scene asset.
Primary functional-image references: Kair Bath Visor and reer MyHappyBath Cap.
Original shell, twin side spill geometry, soft brow liner and adjustable rear
snap strip. Not a fit, age, seal, child-safety, waterproofing or protection claim.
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

ID="H334"
RX,RY=.0692,.0779
AA=2.182
TAIL0,TAIL1=1.987,3.513
NSTRAP=17
HOLES=(9,11,13,15)
ACTIVE=13
M={}

def band(a,d=0.):
    return (RX+d)*sin(a),-(RY+d)*cos(a)+.00082*sin(2*a)+.0013

def deck(a,u):
    b=abs(a)
    w=.0035+.0495*np.exp(-(b/1.21)**2.97)
    w+=.0092*np.exp(-((b-1.115)/.39)**2)
    z=.0306-.0178*(1.-np.exp(-(b/1.00)**2.33))
    z+=.0028*np.exp(-((b-1.92)/.51)**2)
    z+=.0119*(1.-u)**2.28
    z+=.0096*u**3.3*np.exp(-(b/1.02)**5.2)
    z-=.00345*u**4.55*np.exp(-((b-1.35)/.21)**2)
    z+=.00145*sin(2*pi*u)*np.exp(-((b-1.06)/.54)**2)+.00028*sin(9*a)*u*u
    x,y=band(a,.0028+w*u)
    return x,y,z

def revolve(R,wrap=False):
    W=len(R[0]);N=len(R);v=[tuple(p) for a in R for p in a]
    f=[(k*W+j,k*W+(j+1)%W,((k+1)%N)*W+(j+1)%W,((k+1)%N)*W+j)
       for k in range(N if wrap else N-1) for j in range(W)]
    if not wrap:f.extend((tuple(reversed(range(W))),tuple(range((N-1)*W,N*W))))
    return v,f

def visor():
    R=[]
    for a in np.linspace(-AA,AA,209):
        # Thin continuous molded sheet, quarter-rounded at both inner/outer ends.
        shell=.00090+.00026*np.exp(-((a)/1.02)**2)
        P=[(u,shell) for u in np.linspace(.009,.982,41)]
        P+=((.994,.71*shell),(1.,.20*shell),(1.,-.50*shell),(.991,-.91*shell))
        P+=[(u,-shell) for u in np.linspace(.982,.009,41)]
        P+=((.002,-.70*shell),(0.,-.29*shell),(0.,.32*shell),(.003,.75*shell))
        R.append([(x,y,z+q) for u,q in P for x,y,z in (deck(a,u),)])
    return revolve(R)

def soft_brow():
    S=[]
    for a in np.linspace(-2.132,2.132,171):
        z=deck(a,0.)[2]
        w=.67+.33*(.5+.5*cos(pi*a/2.132))
        section=((-.00391,-.0043),(-.00346,-.0018),(-.00208,.00420),
             (-.00048,.00538),(.00124,.00501),(.00325,.00299),(.00502,.00096),
             (.00540,-.00178),(.00341,-.00472),(.00012,-.00625),(-.00258,-.00560))
        smooth=[]
        for j,b in enumerate(section):
            c,d=section[j-1],section[(j+1)%len(section)]
            smooth.extend((b[0]+.24*((1-t)**2*(c[0]-b[0])+t*t*(d[0]-b[0])),
                    b[1]+.24*((1-t)**2*(c[1]-b[1])+t*t*(d[1]-b[1])))
                    for t in np.linspace(0,1,7))
        S.append([(x,y,z+q*w-.0005) for d,q in smooth for x,y in (band(a,d*w),)])
    return revolve(S)

def highlight():
    # Slightly raised satin edge bead along the front; disappears short of each side outlet.
    R=[]
    for a in np.linspace(-1.10,1.10,117):
        x,y,z=deck(a,.968);u=(a/1.10)**8
        r=.00025+.00039*(1.-u)
        R.append([(x+.93*r*cos(t)*sin(a),y-.93*r*cos(t)*cos(a),z+.00087+r*sin(t))
                  for j in range(12) for t in (2*pi*j/12,)])
    return revolve(R)

def strapZ(a,upper):
    if upper:
        return .0330-.01025*np.exp(-((a-1.96)/.198)**2)+.00037*sin(7*a)
    return .0271-.00304*np.exp(-((4.30-a)/.291)**2)+.00037*cos(6*a)

def hole_center(j):
    a=TAIL0+(j+.5)*(TAIL1-TAIL0)/NSTRAP
    x,y=band(a,0.)
    return a,x,y

def lower():
    R=[]
    for j,a in enumerate(np.linspace(3.081,4.304,99)):
        s=j/98;z=strapZ(a,False)
        w=.0068+.00087*sin(pi*s)**.63
        K=((-.88,-.76),(-.96,-.45),(-1.,-.15),(-1.,.23),(-.94,.62),(-.85,.85),
           (.84,.85),(.94,.62),(1.,.24),(1.,-.19),(.97,-.50),(.84,-.83))
        R.append([(x,y,z+q*.00224) for d,q in K for x,y in (band(a,d*w),)])
    return revolve(R)

def upper():
    V=[];F=[];xid={}
    def point(x,y,z):
        k=(round(x,11),round(y,11),round(z,11))
        if k not in xid:xid[k]=len(V);V.append((x,y,z))
        return xid[k]
    def edgep(s,w,sg):
        a=TAIL0+s*(TAIL1-TAIL0)
        width=.00694+.00099*max(0.,sin(pi*s))**.61
        x,y=band(a,w*width)
        z=strapZ(a,True)+sg*.00191+.00024*w*w*sg
        return point(x,y,z)
    for i in range(NSTRAP):
        s0=i/NSTRAP;s1=(i+1)/NSTRAP
        Q=((s0,-1.),(s1,-1.),(s1,1.),(s0,1.))
        box=[(a+(c-a)*j/4,b+(d-b)*j/4) for (a,b),(c,d) in zip(Q,Q[1:]+Q[:1]) for j in range(4)]
        U=[edgep(s,w,1) for s,w in box];L=[edgep(s,w,-1) for s,w in box]
        if i in HOLES:
            a,x,y=hole_center(i);z=strapZ(a,True)
            R=[]
            for rho,zz in ((.00281,z-.00191),(.00249,z-.00151),(.00249,z+.00150),(.00283,z+.00191)):
                H=[]
                for j in U:
                    X,Y,_=V[j];d=sqrt((X-x)**2+(Y-y)**2)
                    H.append(point(x+rho*(X-x)/d,y+rho*(Y-y)/d,zz))
                R.append(H)
        else:
            u=edgep((s0+s1)/2,0.,1.);l=edgep((s0+s1)/2,0.,-1.)
        for j in range(16):
            k=(j+1)%16
            if i in HOLES:
                F.extend(((L[j],L[k],R[0][k],R[0][j]),(U[k],U[j],R[-1][j],R[-1][k])))
                for A,B in zip(R,R[1:]):F.append((A[j],B[j],B[k],A[k]))
            else:
                F.extend(((U[k],U[j],u),(L[j],L[k],l)))
            if j in tuple(range(4))+tuple(range(8,12)) or (i==0 and j>=12) or (i==NSTRAP-1 and 4<=j<8):
                F.append((U[j],U[k],L[k],L[j]))
    return V,F

def stud():
    a,x,y=hole_center(ACTIVE)
    A=[]
    for z,r in ((.02580,.0013),(.02605,.00235),(.02810,.00264),(.02935,.0021),
          (.02986,.00178),(.03108,.00168),(.03540,.00171),(.03618,.00179),
          (.03663,.00216),(.03698,.00332),(.03752,.00364),(.03805,.00361),
          (.03874,.00328),(.03903,.00282),(.03913,.00141)):
        A.append([(x+r*cos(t),y+r*sin(t),z) for j in range(72) for t in (2*pi*j/72,)])
    return revolve(A)

def collarstops(sign):
    a=sign*2.119
    x,y=band(a,.0030);z=deck(a,0.)[2]-.0012
    A=[]
    for r,z0 in ((.00276,z-.00383),(.00465,z-.00342),(.00503,z-.0028),
          (.0055,z-.0012),(.00533,z+.0007),(.00488,z+.0018),(.00350,z+.0026)):
        A.append([(x+r*cos(t),y+1.35*r*sin(t),z0+.10*sign*r*cos(t))
                  for j in range(72) for t in (2*pi*j/72,)])
    return revolve(A)

def parts():
    return [
        (ID+" double spill one-piece open molded visor",visor(),"body"),
        (ID+" warm oatmeal form-fit soft brow insert",soft_brow(),"soft"),
        (ID+" muted front rim warm sage bead",highlight(),"edge"),
        (ID+" left conformal rear understrap",lower(),"clay"),
        (ID+" right rear four true aperture adjustment strap",upper(),"clay"),
        (ID+" low round captured rear snap pin",stud(),"pin"),
        (ID+" left brow and band molded ear transition",collarstops(-1),"body"),
        (ID+" right brow and band molded ear transition",collarstops(1),"body")]

def materials(out):
    for k,n,c,r in (
       ("body","quiet deep glasshouse sage",(.174,.316,.244),.49),
       ("soft","warm oat contrasting brow elastomer",(.542,.401,.260),.71),
       ("edge","frost sunlit fern edging",(.357,.451,.295),.54),
       ("clay","muted terracotta adjuster polymer",(.433,.208,.141),.63),
       ("pin","deep kiln red closure",(.295,.123,.093),.57)):
        m=bpy.data.materials.new(ID+" "+n);m.diffuse_color=(*c,1.);m.use_nodes=True
        p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=.30
        M[k]=m
    t=out/"textures";t.mkdir()
    U=np.linspace(0.,1.,1024,dtype=np.float32)[None,:];V=U.T
    A=np.sin(2*pi*(171*U+93*V))*np.sin(2*pi*(209*U-214*V))
    B=np.sin(2*pi*(381*U+401*V))*np.cos(2*pi*(435*U-248*V))
    for k,R in (("body",.49+.051*A+.014*B),("soft",.71+.033*A+.038*B),("clay",.63+.043*A+.022*B)):
        img=image_from_values(ID+" "+k+" polymer durable grain",R,t/(k+"-rough.png"),"Non-Color")
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=img
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();d.materials.append(M[k]);UV=d.uv_layers.new(name="Open molded surface projector grains")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            UV.data[j].uv=(.50+x/.24+.72*z*p.normal.x,.47+y/.28+.74*z*p.normal.y)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*a) for a in parts()]
    o[0]["scene_scope"]="Static styling of an open crown dual-spill shampoo visor. Port geometry and clear central aperture only; no child or real head size, underwater, waterflow simulation, protective, wear, product safety or material claims."
    o[0]["references"]="Kair Bath Visor and reer MyHappyBath product photos are functional cues. Independently originated sage, oatmeal and clay parts without logos, vendor scans or artwork."
    bpy.context.view_layer.objects.active=o[0];bpy.ops.object.select_all(action="SELECT")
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
    d={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(d)!=8:raise ValueError(f"actual snap and open brim component count changed {len(d)}")
    return sc,d

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                [tuple(p.vertices) for p in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if not o.data.uv_layers.active or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces):
            raise ValueError("lost geometry continuity "+n)
        nv+=len(b.verts);b.free()
    dim=np.ptp(np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (172<dim[0]<215 and 198<dim[1]<224 and 31<dim[2]<43):
        raise ValueError(f"unexpected folded or closed-crown envelope {dim}")
    get=lambda t:tree(next(o for n,o in obs.items() if t in n))
    shell=get("double spill");brow=get("soft brow");L=get("understrap");U=get("aperture adjustment")
    P=get("rear snap")
    if not L.overlap(P) or U.overlap(P) or U.overlap(L):
        raise ValueError("snap rest state is not captured or has solid collision")
    open_count=0
    for x,y in ((0.,0.),(.047,0.),(-.047,0.),(.038,-.035),(-.038,-.035),(.038,.038),
                (-.038,.038),(0.,-.054),(0.,.054)):
        if any(B.ray_cast((x,y,.066),(0.,0.,-1.),.10)[0] is not None for B in (shell,brow,L,U)):
            raise ValueError("actual crown has a panel across its hair aperture")
        open_count+=1
    drain=[]
    for sign in (-1,1):
        V=[]
        for a in (0.,.38,.64,.90,1.12,1.33):
            x,y,z=deck(sign*a,.56)
            p=shell.ray_cast((x,y,.080),(0.,0.,-1.),.100)[0]
            if p is None:raise ValueError("missing real continuous shelf test point")
            V.append(p.z)
        if any(a-b<.00065 for a,b in zip(V,V[1:])):
            raise ValueError(f"side chute geometry no longer gradients away from front centre {V}")
        x,y,z=deck(sign*1.33,.965)
        e=shell.ray_cast((x,y,.080),(0.,0.,-1.),.100)[0]
        if e is None or V[0]-e.z<.013 or e.z>V[-1]+.0011:
            raise ValueError("actual twin side discharge openings too high")
        drain.append(round((V[0]-e.z)*1e3,4))
    guards=0.
    for a in (-.48,-.22,0.,.22,.48):
        x,y,z=deck(a,.56);k=shell.ray_cast((x,y,.080),(0.,0.,-1.),.100)[0]
        x,y,z=deck(a,.966);q=shell.ray_cast((x,y,.080),(0.,0.,-1.),.100)[0]
        if q is None or k is None or q.z-k.z<.0042:raise ValueError("actual raised front spill-stop lip missing")
        guards+=1
    pass_holes=0
    for j in HOLES:
        _,x,y=hole_center(j)
        for dx,dy in ((0.,0.),(.00125,0.),(-.00125,0.),(0.,.00125),(0.,-.00125)):
            if U.ray_cast((x+dx,y+dy,.051),(0.,0.,-1.),.035)[0] is not None:
                raise ValueError(f"actual molded strap hole obstructed {j}")
            pass_holes+=1
    a,x,y=hole_center(ACTIVE)
    z=strapZ(a,True);gaps=[]
    for t in np.arange(9)*2*pi/9:
        d=(cos(t),sin(t),0.)
        p=P.ray_cast((x,y,z),d,.004)[0];q=U.ray_cast((x,y,z),d,.005)[0]
        if p is None or q is None:raise ValueError("missing actual snap shaft or drilled wall surface")
        gap=(q.x-p.x)*d[0]+(q.y-p.y)*d[1]
        if not .00038<gap<.00117:raise ValueError(f"actual snap radial clearance incorrect {gap}")
        gaps.append(gap)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as fp:
            magic,v,n,l,k=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("bad GLB")
            D=json.loads(fp.read(l))
        if len(D.get("images",[]))!=3 or any("bufferView" not in i for i in D["images"]):
            raise ValueError("packed visual finishes lost during GLB conversion")
    return dict(format=fmt,world_dimensions_mm=dim.round(3).tolist(),actual_meshes=len(obs),
        welded_vertices=nv,real_clear_crown_rays=open_count,twin_visual_chute_fall_mm=drain,
        shelf_gradient_ray_checks=12,actual_front_lip_checks=int(guards),
        actual_open_rear_strap_hole_count=len(HOLES),actual_clear_strap_rays=pass_holes,
        snap_captured_in_lower_strap=True,
        measured_min_active_pin_radial_clearance_mm=round(min(gaps)*1e3,4),
        static_geometry_no_real_fit_or_seal_test=True)

def mount():
    # Neutral faceless display mandrel: no likeness, fit certification or manufactured sizing.
    A=[]
    for z,r,q in ((-.070,.039,.041),(-.063,.044,.046),(-.055,.047,.049),
          (-.038,.050,.053),(-.017,.055,.060),(.002,.059,.065),
          (.019,.0616,.0711),(.034,.0617,.0723),(.053,.0602,.0711),
          (.073,.0553,.0662),(.091,.0492,.0600),(.107,.0400,.0497),
          (.119,.028,.0360),(.128,.0158,.0194),(.132,.0056,.0082)):
        A.append([(r*cos(t)*(1.-.020*sin(t)),q*.938*sin(t)+.0019,z)
                  for j in range(132) for t in (2*pi*j/132,)])
    d=bpy.data.meshes.new("Temporary faceless prop")
    v,f=revolve(A);d.from_pydata(v,[],f);d.update()
    for p in d.polygons:p.use_smooth=len(p.vertices)==4
    o=bpy.data.objects.new("Temporary faceless neutral display post",d)
    bpy.context.scene.collection.objects.link(o)
    m=bpy.data.materials.new("Temporary sand porcelain display mandrel");m.use_nodes=True
    s=m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value=(.305,.250,.198,1.)
    s.inputs["Roughness"].default_value=.79;s.inputs["Specular IOR Level"].default_value=.24
    d.materials.append(m)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    P=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value=(.086,.072,.060,1.)
    P.inputs["Roughness"].default_value=.93;P.inputs["Specular IOR Level"].default_value=.21
    floor.location.z=min((o.matrix_world @ v.co).z for o in obs.values() for v in o.data.vertices)-.00034
    if view=="display":
        floor.location.z=-.0702
        mount()
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.84 if view=="closure" else -1.70
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.13
    w.inputs["Color"].default_value=(.224,.199,.179,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.226,-.206,.319) if view!="closure" else (-.110,.179,.194)
            o.data.energy=21.6 if view!="closure" else 8.30
            o.data.size=.187;o.data.size_y=.073;o.data.color=(1.,.953,.897)
        elif o.location.y>0:
            o.location=(.209,.215,.221) if view!="closure" else (.098,.182,.121)
            o.data.energy=12.9 if view!="closure" else 5.25
            o.data.size=.172;o.data.size_y=.065;o.data.color=(.870,.926,1.)
        else:
            o.location=(.247,-.227,.158);o.data.energy=5.2 if view!="closure" else 2.1
            o.data.size=.191;o.data.size_y=.122
        orient(o,(0.,.068,.027) if view=="closure" else (0.,-.017,.025))
    V={"hero":((.173,-.278,.253),(0.,-.019,.024),.270,.85),
       "closure":((-.061,.283,.158),(-.004,.073,.027),.104,.80),
       "display":((.216,-.362,.222),(0.,-.017,.032),.311,.94)}
    pos,aim,size,ratio=V[view]
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=size
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*ratio);sc.cycles.samples=spp
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","closure","display"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("pass actual local project root")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
