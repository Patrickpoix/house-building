"""Silex O01. Pocket folding loupe. Dimensions in mm; authoring units in metres."""
from pathlib import Path
import sys
from math import pi,cos,sin,sqrt
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from meridian import turn,metal,profile
from worsted import plain
from texture_a019_study import save_image,RESOLUTION as N

ASSET="Silex-O01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
X,Z=26.,6.15
R,T,RI=64.,5.64,1.5168


def enamel(out):
    # Fine radial lap lines in the hard lacquer, with a small guilloche crescent.
    rng=np.random.default_rng(205)
    a=(np.arange(N,dtype=np.float32)+.5)*54/N
    x,y=a[None,:]-21.,a[:,None]-27.
    r=np.hypot(x,y)
    angle=np.arctan2(y,x)
    grain=rng.normal(0,1,(N,N)).astype(np.float32)
    polish=np.sin(r*43+.035*grain)+.45*np.cos(r*18+np.sin(17*angle))
    lozenge=np.abs(np.hypot(x+2.15,y)-6.24)
    sun=np.abs(r-8.39)
    ray=np.abs(np.sin(angle*24))*r/24.
    line=np.minimum(np.minimum(lozenge,sun),np.maximum(ray,np.abs(r-11.29)-1.86))
    gilt=np.clip((.070-line)/.035,0,1)
    tint=np.array([.241,.130,.126],np.float32)
    base=tint*(1+.031*grain+.028*polish)[...,None]
    base=base*(1.-gilt[...,None])+gilt[...,None]*np.array([.81,.597,.314],np.float32)
    rough=np.clip(.317+.023*polish+.019*grain+.064*gilt,.215,.48)
    h=.00042*polish+.00045*grain-.0095*gilt
    u,v=[(np.roll(h,1,axis=k)-np.roll(h,-1,axis=k))*N/108 for k in (1,0)]
    coord=np.stack((u,v,np.ones_like(u)),axis=-1)
    coord/=np.linalg.norm(coord,axis=-1,keepdims=True)
    mat=plain("Oxblood / fine lacquer",(.062,.029,.023),.303)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value=.26
    shader.inputs["Coat Roughness"].default_value=.27
    for i,(name,data) in enumerate((("Base Color",base),("Roughness",rough),
                                    ("Normal",.5+.5*coord))):
        tex=tree.nodes.new("ShaderNodeTexImage")
        tex.location=(-836,488-352*i)
        tex.image=save_image("Orrery_"+name.replace(" ",""),data,name!="Base Color",
                             output=out,pack=True)
        source=tex.outputs["Color"]
        if name=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.location=(-395,-192)
            tree.links.new(source,bump.inputs["Color"])
            source=bump.outputs["Normal"]
        tree.links.new(source,shader.inputs[name])
    return mat


def shield(name,radius,hole,z,thick,roll,mat):
    """Common tangents between unequal end radii and a bored, rolled pivot."""
    alpha=pi/3
    def rim(inset):
        def arc(a,b,n,x,r):
            t=np.linspace(a,b,n)
            return np.stack((x+r*np.cos(t),r*np.sin(t)),axis=-1)
        left=arc(alpha,2*pi-alpha,169,-X,radius-inset)
        right=arc(-alpha,alpha,81,0.,radius-13.-inset)
        return np.vstack((left,np.linspace(left[-1],right[0],29)[1:-1],
                          right,np.linspace(right[-1],left[0],29)[1:-1]))
    outer=rim(0)
    radial=outer/np.linalg.norm(outer,axis=-1,keepdims=True)
    rings=[]
    def add(xy,lift):
        rings.append(np.column_stack((xy,np.full(len(xy),z+lift))))
    add(radial*(hole+.09),0)
    add(radial*(hole+.19),0)
    add(rim(roll+.086),0)
    for t in np.linspace(0,pi/2,6):
        add(rim(roll*(1-sin(t))),roll*(1-cos(t)))
    for t in np.linspace(0,pi/2,6):
        add(rim(roll*(1-cos(t))),thick-roll+roll*sin(t))
    add(rim(roll+.086),thick)
    add(radial*(hole+.19),thick)
    add(radial*(hole+.09),thick)
    add(radial*hole,thick-.09)
    add(radial*hole,.09)
    vertices=np.vstack(rings)
    ids=np.arange(len(vertices)).reshape(len(rings),-1)
    up=np.roll(ids,-1,axis=0)
    faces=np.stack((ids,np.roll(ids,-1,1),np.roll(up,-1,1),up),axis=-1).reshape(-1,4)
    atlas=((vertices[:,:2]+[47.,27.])/54.)
    return surface(name,(vertices*.001).tolist(),faces.tolist(),atlas[faces],mat)


def body(out):
    shell=metal("Midnight / hard anodized",(.088,.092,.106),.322)
    brass=metal("Satin bronze",(.694,.452,.218),.272)
    steel=metal("Steel / polished pin",(.623,.632,.648),.199)
    garnet=enamel(out)
    for tag,z,cover in (("Lower",.50,0.),("Upper",10.65,11.8)):
        shield(tag+" plate",19.52,2.148,z,1.15,.27,shell)
        shield(tag+" inlay",18.78,2.148,cover,.50,.167,garnet)
    turn("Pivot pin",[(1.85,.025),(2.09,.065),(2.148,.28),(2.148,.55),
         (2.092,.62),(2.092,11.76),(1.96,11.84)],steel)
    for side,sign in (("Front",1),("Back",-1)):
        o=(0,0,Z)
        axis=(0,0,sign)
        turn(side+" washer",[(2.134,4.09),(3.91,4.09),(3.98,4.15),(3.98,4.46),
             (3.92,4.50),(2.134,4.50)],brass,origin=o,axis=axis,hollow=True)
        if sign<0:
            continue
        turn(side+" pivot seat",[(1.61,5.69),(2.12,5.69),(2.12,6.15),(3.68,6.15),
             (3.97,6.24),(3.97,6.35),(3.86,6.43),(3.21,6.43),(3.1,6.39),
             (2.96,6.34),(1.61,6.34)],brass,origin=o,axis=axis,hollow=True)
        turn(side+" button",[(1.41,5.69),(1.59,5.93),(1.59,6.34),(2.75,6.34),
             (2.83,6.39),(2.76,6.52),(2.11,6.63),(.95,6.69),(.36,6.70)],steel,
             origin=o,axis=axis)
    return shell,brass


def optic():
    glass=plain("Clear crown / biconvex",(.999,1.,.999),.002)
    shader=glass.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value=1.
    shader.inputs["IOR"].default_value=RI
    s=np.linspace(.055,14.975,76)
    section=[(r,-T/2+R-sqrt(R*R-r*r)) for r in s]
    shell=section+[(15.,-.982),(15.,.982)]+[(r,-z) for r,z in reversed(section)]
    turn("Crown glass",shell,glass,origin=(X,0,Z),count=256)


def swivel(shell,brass):
    old=set(bpy.context.scene.objects)
    turn("Swivel journal",[(2.146,-4.04),(4.67,-4.04),(4.91,-3.86),(4.91,3.86),
             (4.67,4.04),(2.146,4.04)],shell,origin=(0,0,Z),hollow=True)
    profile("Yoke",[(3.55,-3.14),(9.42,-4.75),(9.42,4.75),(3.55,3.14)],
            6.28,Z-3.14,shell,.31)
    origin=(X,0,Z)
    turn("Finger grip",[(15.06,-3.92),(16.68,-3.92),(17.45,-3.51),(17.56,-3.27),
         (17.56,-2.99,.129),(17.56,2.99,.129),(17.56,3.27),(17.45,3.51),
         (16.68,3.92),(15.06,3.92)],shell,origin=origin,hollow=True,knurl=112)
    for name,sign in (("Eye",1),("Object",-1)):
        axis=(0,0,sign)
        turn(name+" seat",[(14.42,1.17),(14.69,1.11),(15.06,1.11),
             (15.06,3.94),(14.94,3.994),(14.65,3.994),(14.47,3.78)],
             brass,origin=origin,axis=axis,hollow=True,count=192)
        turn(name+" index",[(15.774,3.92),(16.26,3.92),(16.18,3.981),
             (15.822,3.981)],brass,origin=origin,axis=axis,hollow=True,count=192)
    profile("Opening tab",[(16.75,-3.2),(19.97,-3.14),(20.49,-2.38),
            (20.49,2.38),(19.97,3.14),(16.75,3.2)],3.1,Z-1.55,brass,.29).location.x=.001*X
    optic()
    pivot=bpy.data.objects.new("Swivel / open 0 closed 180",None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.empty_display_type="CIRCLE"
    pivot.empty_display_size=.005
    for item in set(bpy.context.scene.objects)-old-{pivot}:
        item.parent=pivot
    return pivot


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    swivel(*body(out))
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
