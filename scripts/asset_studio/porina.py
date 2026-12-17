"""Cut botanical specimen of Papaver rhoeas, with open pores under the stigma discs."""
from pathlib import Path
import sys
from math import pi,sin,cos
import numpy as np
import bpy
from mathutils import Vector
PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from orbifolia import sweep
from worsted import plain
from camera_finish import material
from hide import lattice

ASSET="Porina-B10"
ROOT=PROJECT/"assets"/"Studio"/ASSET
# fruit centre bases and axes in millimetres; the two heads have different sizes and ray counts.
HEADS=[("Crown",(13.,2.7,161.2),(.195,-.108,.975),16.4,7.34,10,.227),
       ("Satellite",(-27.6,7.7,120.),(-.437,.155,.886),13.7,6.38,9,-.169)]

def frame(axis):
    v=np.asarray(axis,float);v/=np.linalg.norm(v)
    e=np.cross([0.,1.,0.],v);e/=np.linalg.norm(e)
    return e,np.cross(v,e),v
def mount(p,ax,xyz):
    e,f,v=frame(ax)
    return .001*(np.asarray(p)+np.asarray(xyz)@np.stack([e,f,v]))
def vv(n):
    return np.arange(n)*2.*pi/n

def colour(out,label,n):
    rng=np.random.default_rng(301+n)
    u=np.arange(2048,dtype=np.float32)/2048.; x=u[None,:];t=u[:,None]
    haze=lattice(rng,13);fiber=lattice(rng,279);frit=lattice(rng,788)
    phi=2.*pi*(n*x+.047*np.sin(2*pi*(x+.55*t))+.018*haze)
    suture=np.exp(-((np.sin(.5*phi))/.106)**2)
    panel=.5+.5*np.cos(phi)
    vein=np.sin(2*pi*(131.*x+1.19*np.sin(4*pi*t+8*pi*x)+.62*haze))
    bloom=np.clip(.52*haze+.62*lattice(rng,23)+.31*lattice(rng,48)-.28,0.,1.)
    color=np.array([.612,.518,.331],np.float32)*(1.+.107*haze+.039*fiber+.031*frit+.009*vein)[...,None]
    color+=np.array([.054,.061,.044],np.float32)*suture[...,None]
    color+=np.array([.018,.034,-.018],np.float32)*panel[...,None]
    color-=np.array([.093,.122,.087],np.float32)*bloom[...,None]
    mat=material(out,label+" wall",np.clip(color,0,1),.62+.063*haze+.049*fiber,
                 .0032*vein+.0085*suture+.0036*frit,32.)
    # Separate polar image for the disk. Ray papillae are elongated, catching
    # grazing light. Use the actual crest count; the two maps aren't interchangeable.
    xx=(x-.5)/.46;zz=(t-.5)/.46
    r=np.hypot(xx,zz);q=np.arctan2(zz,xx)
    bend=.086*np.sin(5*r+2*q)+.062*np.sin(9*r-3*q)
    ray=np.exp(-(np.sin(.5*n*q+bend)/.20)**2)*np.clip((r-.071)*8.,0.,1.)
    furrow=np.exp(-((np.abs(np.sin(.5*n*q+bend))-.209)/.081)**2)
    pap=np.clip(.63*low(rng,449)+.36*low(rng,720),-.4,1.)
    base=np.array([.704,.599,.414],np.float32)
    ink=np.array([.342,.269,.171],np.float32)
    shade=np.clip(.86*ray*(.81+.19*np.cos(128*r+3*np.sin(23*q))**2)+.24*furrow,0.,1.)[...,None]
    pix=(base*(1-shade)+ink*shade)*(1.+.115*haze+.053*fiber+.079*pap*ray)[...,None]
    top=material(out,label+" stigma",pix,.606+.069*frit+.052*ray,
                 .0063*frit+.021*pap*ray+.019*ray-.012*furrow,17.)
    return mat,top

def low(rng,n):return lattice(rng,n)

def shell(spec,mat,inner):
    name,p,axis,H,R,lanes,rot=spec
    n=lanes*42
    a=vv(n);theta=a+rot
    narrow=(np.abs((lanes*a+pi)%(2*pi)-pi)/pi)
    edge=np.arccos(.18)/pi
    wide=np.clip((narrow-edge)/(1.-edge),0.,1.)
    width=(.095+.905*np.sin(wide*pi*.5)**.71)*(1.+.13*np.sin(3*theta+.84)+.055*np.cos(5*theta))
    shape=(1.+.023*np.cos(3*theta+.31)+.017*np.sin(2*theta-1.2))
    prof=[(.0,.149),(.023,.163),(.055,.233),(.098,.378),(.17,.523),(.26,.663),
          (.37,.808),(.50,.921),(.62,.983),(.70,1.0),(.77,.986),(.816,.95),
          (.854-.034*width,.914),(.861+.042*width,.881),(.925,.845),(.941,.825)]
    hole=12
    kmax=len(prof);rings=[];uv=[];faces=[];mats=[]
    for inside in (0,1):
        for j,(t,r0) in enumerate(prof):
            t=np.broadcast_to(t,(n,))
            rib=.014*np.cos(lanes*a+.13*np.sin(4.2*t))+.0026*np.sin(3*lanes*a)
            r=R*r0*shape*(1.+rib)-inside*(.25+.10*(1.-t))
            z=H*t+inside*.24*(1.-t)**7+.08*np.cos(3*theta+.2)*np.sin(pi*t)
            # Bare wall: subtle ribs, not hair. Asymmetry is smooth and varies with height.
            rings.append(np.c_[r*np.cos(theta)+.31*t**2,r*np.sin(theta)-.15*t**2,z])
    verts=np.vstack(rings);stride=kmax*n
    def add(face,coords,mi=0):faces.append(tuple(face));uv.extend(coords);mats.append(mi)
    def bridge(ids):
        add(ids,[(0.,0.),(1.,0.),(1.,.32),(0.,.32)],1)
    skip=np.cos(lanes*(a+pi/n))<.18
    for j in range(kmax-1):
        for i in range(n):
            if j==hole and skip[i]:continue
            h=(i+1)%n;ids=(j*n+i,j*n+h,(j+1)*n+h,(j+1)*n+i)
            tex=[(i/n,j/(kmax-1)),((i+1)/n,j/(kmax-1)),((i+1)/n,(j+1)/(kmax-1)),(i/n,(j+1)/(kmax-1))]
            add(ids,tex)
            add([id+stride for id in ids[::-1]],tex[::-1],1)
    for i in range(n):
        h=(i+1)%n
        if skip[i]:
            lo=hole*n+i;lh=hole*n+h;hi=lo+n;hh=lh+n
            bridge([lo,lh,lh+stride,lo+stride])
            bridge([hh,hi,hi+stride,hh+stride])
            if not skip[(i-1)%n]:bridge([hi,lo,lo+stride,hi+stride])
            if not skip[h]:bridge([lh,hh,hh+stride,lh+stride])
        j=(kmax-1)*n
        bridge([j+i,j+h,j+h+stride,j+i+stride])
    for inside in (0,1):
        offset=inside*stride
        idx=len(verts);verts=np.vstack([verts,verts[offset:offset+n].mean(axis=0)])
        for i in range(n):
            h=(i+1)%n; f=[idx,offset+i,offset+h]
            coords=[(.5,.5),(.5+.45*cos(theta[i]),.5+.45*sin(theta[i])),(.5+.45*cos(theta[h]),.5+.45*sin(theta[h]))]
            add(f if inside else f[::-1],coords if inside else coords[::-1],inside)
    ob=surface(name+" / pierced capsule",mount(p,axis,verts).tolist(),faces,uv,mat)
    ob.data.materials.append(inner);ob.data.polygons.foreach_set("material_index",np.asarray(mats,np.int32))
    ob["pores"]=lanes
    return ob

def disk(spec,mat,edge_mat):
    name,p,axis,H,R,lanes,rot=spec
    n=lanes*52; a=vv(n);theta=a+rot
    lobe=.969+.031*np.cos(lanes*a)+.021*np.sin(3*theta)+.010*np.sin(5*theta+1.21)
    ranks=np.exp(-(np.sin(lanes*a/2)/.196)**2)
    atlas=[];rings=[]
    # Crown underside seats across the capsule lip. Edge is everted and crenate.
    for rad,z,raised in [(.10,.928,0.),(.63,.922,0.),(.84,.920,0.),(.94,.926,0.),(1.,.943,0.),
                          (1.022,.954,.025),(1.017,.965,.083),(.989,.969,.119),
                          (.934,.969,.180),(.82,.977,.234),(.64,.988,.254),
                          (.46,1.001,.273),(.24,1.015,.240),(.12,1.019,.091),(.046,1.02,.012)]:
        rr=R*rad*lobe
        zz=z*H+raised*ranks*(1.+.18*np.sin(3*theta))+.17*rad**2*np.cos(3*theta+.34)+.112*rad**3*np.sin(6*theta-.78)
        xx=rr*np.cos(theta);yy=rr*np.sin(theta)
        rings.append(np.c_[xx+.31,yy-.15,zz])
        atlas.append(np.c_[.5+.46*rr/R*np.cos(a),.5+.46*rr/R*np.sin(a)])
    xyz=np.vstack(rings);uvpts=np.vstack(atlas)
    f=[];uv=[];groups=[]
    meridian=np.r_[0.,np.cumsum(np.mean(np.linalg.norm(np.diff(np.asarray(rings),axis=0),axis=2),axis=1))]/18.
    for j in range(len(rings)-1):
        for i in range(n):
            h=(i+1)%n;ids=(j*n+i,j*n+h,(j+1)*n+h,(j+1)*n+i)
            f.append(ids);groups.append(int(j<7))
            if j<7:
                uv.extend(((i/n,meridian[j]),((i+1)/n,meridian[j]),((i+1)/n,meridian[j+1]),(i/n,meridian[j+1])))
            else:uv.extend(uvpts[list(ids)])
    for j in [0,len(rings)-1]:
        c=len(xyz);xyz=np.vstack([xyz,rings[j].mean(axis=0)])
        for i in range(n):
            h=(i+1)%n;ids=(c,j*n+i,j*n+h);pts=[(.5,.5),atlas[j][i],atlas[j][h]]
            if not j:ids=ids[::-1];pts=pts[::-1]
            f.append(ids);uv.extend(pts);groups.append(int(not j))
    ob=surface(name+" / stigma disc",mount(p,axis,xyz).tolist(),f,uv,mat)
    ob.data.materials.append(edge_mat);ob.data.polygons.foreach_set("material_index",np.asarray(groups,np.int32))
    return ob

def tube(name,ctrl,rad,mat):
    ctrl=np.array(ctrl,float)
    v=np.linspace(0.,1.,58)[:,None]
    p=(1.-v)**3*ctrl[0]+3*(1.-v)**2*v*ctrl[1]+3*(1.-v)*v**2*ctrl[2]+v**3*ctrl[3]
    tangent=3*((1.-v)**2*(ctrl[1]-ctrl[0])+2*(1.-v)*v*(ctrl[2]-ctrl[1])+v**2*(ctrl[3]-ctrl[2]))
    a=vv(42);rings=[]
    for j,(o,t) in enumerate(zip(p,tangent)):
        e,f,b=frame(t)
        rr=np.interp(v[j,0],[0.,.12,.70,1.],rad)*(1.+.018*np.sin(7.*a+v[j,0]))
        rings.append(.001*(o+rr[:,None]*(np.cos(a)[:,None]*e+np.sin(a)[:,None]*f)))
    ob=sweep(name,rings,mat)
    # Continuous longitudinal grain; no repeated tile at every cross-section.
    n=len(a);tex=[]
    for k in range(len(rings)-1):
        v0=np.linalg.norm(p[k]-p[0])/24.;v1=np.linalg.norm(p[k+1]-p[0])/24.
        for i in range(n):tex.extend(((i/n,v0),((i+1)/n,v0),((i+1)/n,v1),(i/n,v1)))
    me=ob.data;coords=np.empty(len(me.loops)*2,np.float32);me.uv_layers.active.data.foreach_get("uv",coords)
    coords[:len(tex)*2]=np.asarray(tex).ravel();me.uv_layers.active.data.foreach_set("uv",coords)
    return ob

def bristles(name,ctrl,rad,mat,count,seed):
    # Patent peduncle hairs; the fruit wall itself is glabrous. Build closed
    # tapered fibres rooted in the same Bézier section as the host stem.
    rng=np.random.default_rng(seed);ctrl=np.array(ctrl,float);verts=[];faces=[];uv=[]
    sides=7;angle=vv(sides)
    for k in range(count):
        v=.015+.949*(k+rng.uniform(.12,.88))/count
        a=2*pi*((k*.61803398875+rng.normal(0.,.056))%1.)
        b=1-v
        p=b**3*ctrl[0]+3*b*b*v*ctrl[1]+3*b*v*v*ctrl[2]+v**3*ctrl[3]
        tang=3*(b*b*(ctrl[1]-ctrl[0])+2*b*v*(ctrl[2]-ctrl[1])+v*v*(ctrl[3]-ctrl[2]))
        e,f,z=frame(tang)
        out=np.cos(a)*e+np.sin(a)*f
        across=np.cross(z,out)
        r=np.interp(v,[0.,.12,.70,1.],rad)*(1.+.018*np.sin(7.*a+v))
        root=p+(r-.079)*out
        length=rng.uniform(.63,1.39)
        tilt=rng.uniform(-.24,.52);sway=rng.uniform(-.21,.21)
        offset=len(verts)
        for h,w in [(0.,.051),(.17,.046),(.56,.029),(1.,.0105)]:
            center=root+length*(h*out+(.42*h*h+tilt*h)*z+sway*h*h*across)
            forward=out+(tilt+.84*h)*z+2*sway*h*across
            right=across-np.dot(across,forward)/np.dot(forward,forward)*forward
            right/=np.linalg.norm(right);up=np.cross(forward,right);up/=np.linalg.norm(up)
            verts.extend(.001*(center+w*(np.cos(angle)[:,None]*right+np.sin(angle)[:,None]*up)))
        for j in range(3):
            for i in range(sides):
                h=(i+1)%sides;lo=offset+j*sides
                faces.append((lo+i,lo+h,lo+sides+h,lo+sides+i))
                uv.extend(((i/sides,j/3),((i+1)/sides,j/3),((i+1)/sides,(j+1)/3),(i/sides,(j+1)/3)))
        for j in (0,3):
            seq=list(range(sides))
            if not j:seq.reverse()
            faces.append([offset+j*sides+i for i in seq])
            uv.extend((.5+.46*np.cos(angle[i]),.5+.46*np.sin(angle[i])) for i in seq)
    return surface(name+" / setae",verts,faces,uv,mat)

def stem_material(out):
    rng=np.random.default_rng(188)
    c=np.arange(2048,dtype=np.float32)/2048.; u=c[None,:];v=c[:,None]
    grain=lattice(rng,362);cloud=lattice(rng,21)
    line=.5+.5*np.cos(2.*pi*(13.*u+.099*cloud+.12*np.sin(2*pi*v)))
    strip=np.clip((line-.73)*3.,0.,1.)
    hue=np.array((.474,.455,.277),np.float32)*(1.+.139*cloud+.065*grain+.128*line)[...,None]
    return material(out,"Dry peduncle",hue,.615+.038*grain,.016*strip+.0026*grain,14.)

def fork_base():
    # Start within the existing main stem; mere later overlap would leave an exposed cut end.
    _,p,axis,*_=HEADS[0];p=np.asarray(p);axis=frame(axis)[2];t=.28084;b=1.-t
    return b**3*np.array([0.,0.,.47])+3*b*b*t*np.array([-10.,4.,79.])+3*b*t*t*(p-26.*axis)+t**3*(p+.59*axis)

def build(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    if not (PROJECT/"scripts"/"texture_a019_study.py").is_file():raise ValueError("checkout")
    ROOT.mkdir(parents=True,exist_ok=True)
    mark=ROOT/".gitignore"
    if not mark.exists():mark.write_text("*\n",encoding="ascii")
    if mark.read_text().strip()!="*":raise ValueError("local-only namespace required")
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    stem=stem_material(out);hair=plain("Sunlit straw bristles",(.47,.397,.246),.684);inner=plain("Straw / inner wall",(.343,.254,.122),.758)
    fork=fork_base()
    for i,sp in enumerate(HEADS):
        name,p,a,H,R,n,ang=sp
        pigment,stigma=colour(out,name,n);shell(sp,pigment,inner);disk(sp,stigma,pigment)
        p=np.array(p);a=frame(a)[2]
        ctrl=[fork if i else [0.,0.,.47],[-8.,3.,85.] if i else [-10.,4.,79.],p-26.*a,p+.59*a]
        widths=[.69,1.11,.89,1.02] if i else [1.58,1.72,1.23,1.10]
        tube(name+" / peduncle",ctrl,widths,stem)
        bristles(name,ctrl,widths,hair,183 if i else 339,692+i)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
        export_texcoords=True,export_normals=True,export_tangents=True,export_materials="EXPORT",export_image_format="AUTO")
if __name__=="__main__":build(*sys.argv[sys.argv.index("--")+1:])
