"""Orin U01: concert ukulele, laid flat. Coordinates are millimetres before meshing."""
from math import pi,sin,cos
from pathlib import Path
from mathutils import Matrix,Vector
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn,profile,metal
from worsted import plain
from lute_wood import tonewood,SPAN,WIDTH
from lune import surface
from orbifolia import sweep
from saddler import arc,unit

ASSET="Orin-U01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
NUT=194.
SCALE=378.
HOLE=-105.
TOP=65.
TILT=pi/20


def outline():
    controls=np.array([[-15.,0],[-15.,47.],[-41.,75.],[-77.,75.],
                       [-98.,75.],[-109.,62.],[-128.,62.],
                       [-151.,62.],[-170.,104.5],[-214.,104.5],
                       [-266.,104.5],[-299.,72.],[-299.,0.]])
    t=np.arange(88)[:,None]/88
    weights=np.hstack(((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))
    edge=np.vstack([weights@controls[j:j+4] for j in range(0,12,3)])
    side=np.vstack((edge,controls[-1],edge[-1:0:-1]*[1.,-1.]))
    radial=side-np.array([HOLE,0.])
    assert (np.diff(np.unwrap(np.arctan2(radial[:,1],radial[:,0])))>0.).all()
    return side,unit(radial)


def plate(name,curves,mat,wrap=False):
    # Each curve is an entire concentric ring. A bore remains open through the top.
    m,n=len(curves),len(curves[0])
    pos=np.stack(curves)
    ids=np.arange(m*n).reshape(m,n)
    right=np.roll(ids,-1,axis=1)
    faces=np.stack((ids,right,np.roll(right,-1,axis=0),np.roll(ids,-1,axis=0)),axis=2)
    if wrap:
        d=arc(np.vstack((curves[0],curves[0][0])))
        u=np.tile(d[None,:]/SPAN,(m,1))
        v=np.c_[pos[:,:,2],pos[:,0,2]]/WIDTH
        a=np.stack((u,v),axis=2)
        uvs=np.stack((a[:,:-1],a[:,1:],np.roll(a[:,1:],-1,axis=0),
                      np.roll(a[:,:-1],-1,axis=0)),axis=2)
    else:
        q=pos.reshape(-1,3)[faces]
        uvs=np.stack(((q[...,0]+304)/SPAN,(np.abs(q[...,1])+4)/WIDTH),axis=-1)
    return surface(name,(.001*pos.reshape(-1,3)).tolist(),faces.reshape(-1,4).tolist(),
                   uvs.reshape(-1,2),mat)


def body(m):
    side,ray=outline()
    def row(points,z):
        return np.c_[points,np.full(len(side),z)]
    tangent=unit(np.roll(side,-1,axis=0)-np.roll(side,1,axis=0))
    inward=np.stack((-tangent[:,1],tangent[:,0]),axis=1)
    def edge(c,z):
        return row(side+c*inward,z)
    def hole(r,z):
        return row(ray*r+np.array([HOLE,0.]),z)
    plate("Soundboard",[hole(26.45,62.5),edge(2.12,62.5),edge(1.96,62.68),edge(1.96,64.81),
          edge(2.12,65.),edge(2.7,65.),hole(27.,65.),hole(26.54,65.),hole(26.18,64.67),
          hole(26.18,62.76)],m["wood"])
    plate("Bent sides",[edge(2.23,2.),edge(.19,2.),edge(.19,63.1),edge(2.23,63.1)],m["wood"],True)
    for z in (0.,61.7):
        plate("Binding",[edge(2.08,z),edge(.51,z),edge(.07,z+.35),edge(0.,z+.69),
              edge(0.,z+2.71),edge(.16,z+3.08),edge(.54,z+3.3),edge(2.08,z+3.3)],m["bone"])
        plate("Side stripe",[edge(.42,z+.54),edge(-.06,z+.54),edge(-.06,z+.98),
              edge(.42,z+.98)],m["black"])
    plate("Purfling",[edge(2.,64.79),edge(2.02,65.05),edge(2.85,65.05),
          edge(2.86,64.79)],m["black"])
    back=sweep("Back plate",[.001*edge(c,z) for c,z in [(2.11,0),(1.96,.11),(1.96,2.15),
                                                       (2.11,2.46),(2.68,2.46)]],m["wood"])
    lay=back.data.uv_layers.active.data
    for v,loop in zip(lay,back.data.loops):
        x,y,z=back.data.vertices[loop.vertex_index].co
        v.uv=((1000*x+304)/SPAN,(1000*abs(y)+14)/WIDTH)
    for a,b,k in ((27.77,28.25,"black"),(28.93,32.58,"black"),(33.23,33.69,"black"),
                  (29.36,29.86,"bone"),(31.64,32.16,"bone")):
        z=65.07 if k=="black" else 65.11
        turn("Rosette",[(a,64.87),(b,64.87),(b,z-.037),(b-.045,z),(a+.045,z),(a,z-.037)],
             m[k],origin=(HOLE,0,0),hollow=True,count=224)

    # A narrow row of slanted tiles is set into the black rosette between fillets.
    for batch,mat in ((0,m["pearl"]),(1,m["bone"])):
        verts,faces,uv=[],[],[]
        for k in range(batch,120,2):
            a=pi*k/60
            off=len(verts)
            for z in (64.94,65.117):
                for r,t in ((29.99,a),(31.46,a+.024),(31.46,a+.056),(29.99,a+.032)):
                    verts.append((.001*(HOLE+r*cos(t)),.001*r*sin(t),.001*z))
            for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
                faces.append(tuple(off+i for i in face))
                uv.extend(((0,0),(1,0),(1,1),(0,1)))
        surface("Rosette / slant inlay",verts,faces,uv,mat)


def block(name,x,y,z,w,d,h,m,bevel):
    hull=[(x+w*i/2,y+d*j/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    return profile(name,hull,h,z,m,bevel)


def map_plane(obj,axis=(0,1)):
    coords=np.array([tuple(v.co) for v in obj.data.vertices])
    xy=coords[:,axis].copy()
    thickness=coords[:,3-sum(axis)]
    xy[:,0]+=.177*thickness
    xy[:,1]+=.407*thickness
    uv=(xy*1000+np.array([10.,50.]))/np.array([SPAN,WIDTH])
    ids=np.empty(len(obj.data.loops),np.int32)
    obj.data.loops.foreach_get("vertex_index",ids)
    obj.data.uv_layers.active.data.foreach_set("uv",uv[ids].ravel().astype(np.float32))


def width(x):
    return 17.95+(194.-x)*.0201


def stringpath(xs,mat,r,name):
    p=np.asarray(xs)
    tangent=unit(np.gradient(p,axis=0))
    left=unit(np.cross(tangent,[0.,0.,1.]))
    up=np.cross(tangent,left)
    a=np.arange(12)[None,:,None]*pi/6
    rings=p[:,None,:]+r*(left[:,None,:]*np.cos(a)+up[:,None,:]*np.sin(a))
    return sweep(name,.001*rings,mat)


def neck(m):
    x=np.linspace(-17.6,197.,142)[:,None]
    a=np.linspace(pi,2*pi,52)[None,:]
    d=15.38+.015*(194.-x)+36.4*np.exp(-((x+17.6)/22.)**2)
    w=width(x)
    y=np.hstack((w*np.cos(a),w*.999,w*.939,-w*.939,-w*.999))
    z=np.hstack((62.+d*np.sin(a),0.*w+64.,0.*w+65.18,0.*w+65.18,0.*w+64.))
    rows=np.stack((np.broadcast_to(x,y.shape),y,z),axis=2)
    obj=sweep("Flamed neck",.001*rows,m["wood"])
    map_plane(obj,(0,2))
    board=profile("Fingerboard",[(x,j*width(x)) for x,j in ((-61.,-1),(194.,-1),(194.,1),(-61.,1))],
                  5.2,64.88,m["dark"],.42)
    map_plane(board)
    for i in range(1,19):
        x=NUT-SCALE*(1.-2.**(-i/12))
        w=width(x)-.68
        turn("Fret %02d"%i,[(.42,-w),(.77,-w+.36),(.854,-w+.74),(.854,w-.74),
             (.77,w-.36),(.42,w)],m["silver"],axis=(0,1,0),origin=(x,0,70.079),count=32)
        if i in (5,7,10,12,15,17):
            h=.5*SCALE*2**(-i/12)*(2**(1/12)-1)
            for y in ((-6.,6.) if i==12 else (0.,)):
                turn("Position",[(1.75,69.8),(1.75,70.066),(1.67,70.118)],m["pearl"],
                     origin=(x+h,y,0),count=48)
    block("Nut",195.56,0,65.,3.32,35.81,6.46,m["bone"],.44)
    foot=block("Bridge",-189.,0,64.87,28.,86.,4.63,m["dark"],1.51)
    map_plane(foot,(1,0))
    block("Saddle",-184.,0,68.91,2.29,50.,6.76,m["bone"],.64)

def head(m):
    base=Vector((196.,0.,65.))
    angle=Matrix.Rotation(TILT,3,'Y')
    hdr=[(-1.,-17.65),(9.,-17.65),(24.,-25.),(76.,-29.),(95.,-30.),
         (103.,-24.),(107.,-6.),(107.,6.),(103.,24.),(95.,30.),
         (76.,29.),(24.,25.),(9.,17.65),(-1.,17.65)]
    peg=profile("Headstock",hdr,13.7,-13.7,m["wood"],1.22)
    map_plane(peg)
    peg.location=.001*(base+angle@Vector((0,0,-13.7)))
    peg.rotation_euler=angle.to_euler()
    def local(obj,z):
        obj.location=.001*(base+angle@Vector((0,0,z)))
        obj.rotation_euler=angle.to_euler()
    veneer=[(1.96+.969*(x-1.96),.977*y) for x,y in hdr]
    cap=profile("Head veneer",veneer,.978,0,m["dark"],.314)
    map_plane(cap)
    local(cap,-.342)
    for j in (-1,1):
        for k in range(3):
            root=46.+4.83*k
            diamond=[(root,j*.31),(root+5.02,j*3.44),(root+9.09,j*3.65),
                     (root+3.88,j*.52)]
            local(profile("Frond inlay",diamond,.15,0,m["pearl"],.031),.536)
    local(profile("Frond tip",[(61.44,0),(64.72,-1.39),(69.22,0),(64.72,1.39)],
                  .15,0,m["pearl"],.032),.536)
    normal=angle@Vector((0,0,1))
    for j,(radius,q) in enumerate(((.318,-1.),(.456,-1/3),(.386,1/3),(.29,1.))):
        sign=1 if q>0 else -1
        x,y=(34.,16.*sign) if abs(q)==1 else (78.,12.*sign)
        p=base+angle@Vector((x,y,0))
        turn("Bushing",[(4.92,-.36),(5.16,.08),(5.05,.68),(3.98,.92),
             (3.98,2.81),(3.71,3.26),(2.4,3.26)],m["silver"],origin=p,axis=normal,count=72)
        turn("Post",[(2.48,2.83),(2.56,3.31),(2.4,4.41),(2.4,10.52),(2.76,11.18),
             (2.68,11.62),(2.2,11.77)],m["silver"],origin=p,axis=normal,count=72)
        turn("Machine",[(6.08,-23.24),(6.96,-22.32),(7.17,-16.24),(7.42,-15.54),
             (7.42,-13.56)],m["silver"],origin=p,axis=normal,count=72)
        # Anti-rotation tab and captive screw at the rear of the sealed tuner.
        ear=[(x+u,y+v) for u,v in ((3.,-4.33),(11.7,-2.88),(13.27,-1.64),
                                    (13.27,1.64),(11.7,2.88),(3.,4.33))]
        local(profile("Anchor tab",ear,1.27,0,m["silver"],.356),-14.8)
        bolt=p+angle@Vector((10.,0.,0.))
        turn("Anchor screw",[(1.33,-15.96),(1.96,-15.61),(1.96,-14.64)],
             m["silver"],origin=bolt,axis=normal,count=56)
        local(block("Slot",x+10.,y,0,2.38,.42,.22,m["black"],.08),-16.)
        turn("Reducer rim",[(4.97,-23.49),(5.54,-23.49),(5.72,-23.15),(4.9,-23.15)],
             m["black"],origin=p,axis=normal,hollow=True,count=72)
        turn("End cap",[(2.,-24.11),(3.93,-23.92),(5.1,-23.48),(5.1,-23.09)],
             m["silver"],origin=p,axis=normal,count=72)
        off=(0.,sign,0.)
        under=p-normal*18.
        turn("Worm shaft",[(1.76,5.86),(2.23,6.41),(2.23,15.76),(2.,18.54),(2.,23.2)],
             m["silver"],origin=under,axis=off,count=48)
        turn("Key",[(3.23,18.65),(7.69,19.21),(8.68,19.93),(9.06,21.17),
             (9.06,24.28),(8.23,25.42),(5.82,25.98),(2.,26.1)],m["black"],
             origin=under,axis=off,count=72).scale.x=.614
        turn("Key fastener",[(1.6,25.92),(1.82,26.16),(1.76,26.46),(1.15,26.68)],
             m["silver"],origin=under,axis=off,count=52)
        # Saddle and nut heights refer to the underside of the string.
        points=[(-197.5,20.8*q,68.7),(-196.,20.8*q,69.72+radius),(-185.,20.8*q,75.48+radius),
                (-184.,20.8*q,75.6+radius),(-183.,20.78*q,75.58+radius),
                (-169.,20.48*q,75.44+radius),(177.,13.6*q,71.55+radius),
                (194.,13.22*q,71.36+radius),(196.,13.22*q,71.32+radius)]
        turn("Bridge eye",[(1.17,69.39),(1.47,69.51),(1.39,69.73),(.73,69.78),
             (.68,69.34)],m["bone"],origin=(-196.9,20.8*q,0),hollow=True,count=48)
        # Wind continuously, tucking the tail into the post underneath the crown.
        for i,t in enumerate(np.linspace(0.,2.12,126)):
            phi=sign*(2*pi*t-pi/2)
            r=2.36+radius-.74*max((t-1.95)/.17,0.)**2
            a=Vector((r*cos(phi),r*sin(phi),6.25+1.15*t))
            points.append(tuple(p+angle@a))
        stringpath(points,m["wire"],radius,"String "+str(j+1))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    wood,dark=tonewood(out)
    m=dict(wood=wood,dark=dark,
           silver=metal("Nickel",(.657,.635,.574),.267),
           bone=plain("Ivory resin",(.764,.635,.434),.421),
           pearl=plain("Inlay",(.679,.744,.713),.304),
           black=plain("Ebonized",(.011,.009,.008),.331),
           wire=plain("Fluorocarbon",(.276,.243,.171),.362))
    body(m)
    neck(m)
    head(m)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker=ROOT/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip()!="*":
        raise ValueError("Expected local-only asset namespace")
    output=ROOT/tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
