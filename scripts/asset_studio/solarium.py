"""Solarium I04 | tabletop open equatorial dial at 30 degrees north."""
from pathlib import Path
import sys
from math import pi,cos,sin
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from meridian import turn
from worsted import plain
from camera_finish import plane
from equinoctial import numerals,rose,verdigris,ROMAN,HOUR,WIDTH,SPAN,ZOOM,RADIUS,tile

ASSET="Solarium-I04"
ROOT=PROJECT/"assets"/"Studio"/ASSET
C=np.array([0.,0.,187.])
E=np.array([1.,0.,0.])
LAT=pi/6.
P=np.array([0.,cos(LAT),sin(LAT)])
D=np.array([0.,sin(LAT),-cos(LAT)])


def section(r,outer,span,radius):
    points=[]
    for i,(a,b) in enumerate(((outer-radius,span*.5-radius),(r+radius,span*.5-radius),
                              (r+radius,-span*.5+radius),(outer-radius,-span*.5+radius))):
        for k in np.linspace(0.,1.,6):
            theta=(i+k)*pi*.5
            points.append([a+radius*cos(theta),b+radius*sin(theta)])
    return np.array(points)


def band(name,span,along,profile,mat,count,scale=False):
    # Carry the cross-section around the polar or meridian axis. The
    # interior face uses the full resolution of one tile per 15 degrees.
    offset=np.cross(along,D)
    a=np.linspace(-span,span,count+1)
    ray=D*np.cos(a[:,None])+along*np.sin(a[:,None])
    v=C+profile[:,0,None]*ray[:,None,:]+profile[:,1,None]*offset
    n=len(profile)
    vertices=v.reshape(-1,3).tolist()
    faces=[]
    uv=[]
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.vstack((profile,profile[0])),axis=0),axis=1))]
    centerDistance=profile[:,0].mean()
    for k in range(count):
        for j in range(n):
            i=(j+1)%n
            faces.append((k*n+j,k*n+i,(k+1)*n+i,(k+1)*n+j))
            if scale and j==11:
                cell=k//24
                x=np.array([k%24,k%24,k%24+1,k%24+1])/24.-.5
                y=profile[[j,i,i,j],1]
                chart=tile(cell)+ZOOM*np.stack([WIDTH*x,y],axis=-1)
                uv.extend(.5+chart/50.)
            else:
                x=centerDistance*a[[k,k,k+1,k+1]]
                y=length[[j,j+1,j+1,j]]
                chart=np.stack([x,y],axis=-1)
                if scale:
                    uv.extend(.5+tile(14)/50.+chart/2230.)
                else:
                    uv.extend(chart/129.)
    for k in (0,count):
        center=len(vertices)
        vertices.append(v[k].mean(0).tolist())
        for j in range(n):
            idx=[center,k*n+j,k*n+(j+1)%n]
            face=idx if k else idx[::-1]
            faces.append(face)
            for l in face:
                z=np.zeros(2) if l==center else profile[l%n]-profile.mean(0)
                uv.append((.5+tile(14)/50.+z/192.) if scale else (.5+z/129.))
    return surface(name,(.001*np.asarray(vertices)).tolist(),faces,uv,mat)


def bearing(sign,alloy,dark):
    normal=sign*P
    def insert(name,profile,mat=alloy,**kwargs):
        turn(name,profile,mat,axis=normal,origin=C,count=72,**kwargs)
    insert("Bearing",[(5.22,123.),(8.38,123.28),(9.,124.41),(9.28,139.4),
                      (8.45,141.22),(7.24,142.)],dark)
    insert("Bezel",[(8.65,138.1),(9.77,139.),(9.91,140.27),(9.71,141.),
                    (8.72,141.37),(7.7,141.44)])
    insert("Ferrule",[(1.24,94.),(2.32,94.32),(2.51,96.4),(2.83,117.),
                      (3.23,119.23),(3.74,120.),(4.72,121.41),(5.47,122.1),(5.68,124.52)])
    insert("Collet",[(3.,115.),(3.52,115.48,.193),(3.55,117.13,.199),(3.18,117.54)],
           dark,knurl=29)
    insert("Boss",[(4.33,141.),(7.73,141.65),(7.96,142.44,.316),
                   (7.97,145.56,.32),(7.46,146.13),(6.,146.67),(4.1,146.89)],knurl=45)
    insert("Dome",[(5.21,146.32),(5.41,147.03),(4.87,148.59),
                   (3.51,150.07),(1.92,150.76),(.46,150.98)],dark)


def badge(dial,alloy,dark):
    # Read this latitude stamp from the north side. Use the spare area of
    # the same band texture rather than adding a second set of maps.
    pos=(0.,47.,0.)
    bezel=turn("Oval",[(10.8,24.2),(11.99,24.3),(12.26,24.79),(12.06,25.62),
                       (11.65,25.93),(11.26,25.81),(11.24,25.52)],
               dark,hollow=True,origin=pos,count=136)
    bezel.scale.x=2.92
    plate=turn("Latitude",[(11.05,24.12),(11.34,24.52),(11.32,25.65),
                           (11.1,25.76)],dial,origin=pos,count=136)
    plate.scale.x=2.92
    mesh=plate.data
    xy=np.array([tuple(v.co)[:2] for v in mesh.vertices])*[2920.,1000.]
    uv=.5+(np.array([-12.5,18.75])-.31*xy)/50.
    order=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",order)
    mesh.uv_layers.active.data.foreach_set("uv",uv[order].astype(np.float32).ravel())
    for sign in [-1.,1.]:
        turn("Rivet",[(1.2,25.5),(1.21,25.86),(.94,26.19),(.44,26.46)],
             alloy,origin=(sign*27.2,47.,0.),count=40)


def framework(out,alloy,patina,dark):
    half=len(ROMAN)*HOUR/2.
    dial=numerals(out)
    badge(dial,alloy,dark)
    band("Hours",half,E,section(RADIUS,RADIUS+1.53,SPAN,.233),dial,24*len(ROMAN),True)
    band("Equatorial",half+.028,E,section(116.39,119.72,30.63,.617),patina,301)
    band("Meridian",pi*.5+.015,P,section(128.42,137.33,11.89,1.25),patina,332)
    for side in (-1,1):
        for name,axis,width,r,off in (("Bead",E,half+.008,116.78,14.395),
                                    ("Flank",P,pi*.5,132.63,5.87)):
            ring=section(r-.734,r+.734,1.47,.702)
            ring[:,1]+=side*off
            band(name,width,axis,ring,alloy,232)
        a=side*(half+.011)
        u=D*cos(a)+E*sin(a)
        turn("End",[(2.46,-16.76),(2.64,-16.13),(2.68,16.13),(2.46,16.76)],alloy,
             origin=C+117.31*u,axis=P,count=40)
        for j in (-1,1):
            turn("Pin",[(1.43,16.51),(1.51,16.97),(1.33,17.25),(.22,17.79)],dark,
                 axis=j*P,origin=C+117.31*u,count=32)
        bearing(side,alloy,dark)
    turn("Polar axis",[(1.159,-95.),(1.159,95.)],dark,axis=P,origin=C,count=64)
    turn("Saddle",[(4.,118.6),(5.3,119.45),(5.43,120.81),(4.22,121.05),
                   (3.92,126.63),(5.09,126.93),(5.04,129.66)],alloy,axis=D,origin=C,count=68)


def foot(out,alloy,dark):
    rubber=plain("Cork",(.061,.033,.02),.819)
    for j in [0,1,2]:
        a=2.*pi*j/3.
        p=np.array([68.*sin(a),68.*cos(a),0.])
        turn("Foot",[(8.1,0.),(8.9,.57),(8.9,1.76),(8.4,2.03)],rubber,origin=p,count=60)
        turn("Level",[(8.,1.8),(9.51,2.36),(9.9,3.,.23),(9.96,6.8,.262),(9.46,7.35),
                      (6.73,7.7),(4.39,8.8),(4.07,12.52)],alloy,origin=p,knurl=66)
        turn("Washer",[(5.1,10.),(7.21,10.3),(7.67,11.48),(7.52,12.43)],dark,origin=p,count=56)
    turn("Plinth",[(79.6,12.),(84.,12.21),(85.16,13.53),(85.23,15.51),(83.74,16.4),
                   (82.9,16.72),(82.94,21.76),(82.62,22.59),(79.83,24.14),(78.,24.46)],
         dark,count=238)
    for rad,z in [(84.5,15.),(82.25,20.),(81.25,22.91)]:
        hoop=section(rad-1.,rad+1.12,1.655,.71)
        hoop[:,1]+=z
        turn("Rim",hoop,alloy,hollow=True,count=216)
    turn("Spigot",[(22.33,23.18),(24.,24.81),(23.94,26.62),(22.9,27.75),(21.13,28.56),
                    (18.,28.73),(15.4,29.83),(12.13,32.31),(10.81,35.76),(10.8,43.94),
                    (11.66,45.16),(11.87,48.01),(9.91,49.61),(7.31,51.74)],
         alloy,count=118)
    turn("Throat",[(10.35,36.32),(11.12,36.62),(11.33,37.73,.21),
                   (11.31,42.54,.21),(10.8,43.34)],dark,knurl=96)
    press=(0.,-51.42,0.)
    turn("Compass rim",[(22.8,23.92),(24.77,24.31),(25.09,25.23),(24.58,26.01),
                        (23.79,26.44),(23.34,26.34),(23.1,25.89),(23.06,24.89)],
         alloy,origin=press,count=132,hollow=True)
    face=turn("North",[(22.98,24.38),(23.18,24.75),(23.2,25.76),(22.84,25.92)],
              rose(out),origin=press,count=136)
    plane(face)
    turn("Capstone",[(1.14,25.79),(1.27,25.98),(1.1,26.39),(.39,26.69)],alloy,origin=press,count=42)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    alloy=plain("Burnished brass",(.653,.39,.144),.279)
    dark=plain("Blued bronze",(.069,.097,.114),.331)
    for mat in [alloy,dark]:
        mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.944
    patina=verdigris(out)
    foot(out,alloy,dark)
    framework(out,alloy,patina,dark)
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
