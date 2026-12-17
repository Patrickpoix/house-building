"""Delta V03. Fluted infusion carafe with a curved free surface and cork ball."""
from pathlib import Path
import sys
from math import pi, sqrt
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from echo import crown
from orbifolia import sweep
from cork import ball,cork

ASSET="Delta-V03"
ROOT=PROJECT/"assets"/"Studio"/ASSET
SAMPLES=432
GLASS=1.4714
INFUSION=1.333
# Mouth, cork and fill dimensions in mm.
BALL=33.
BORE=50.
GAP=.016
VOLUME=675000.


def medium(name,ior,transmission,path,thickness,roughness):
    # Choose the same extinction in Blender's linear colour convention and
    # glTF's logarithmic one by moving the reference close to unit transmittance.
    sigma=-np.log(np.asarray(transmission))/path
    distance=.002/sigma.max()
    x=sigma*distance
    color=1.-x/(1.+.25*x)
    mat=crown(name,color,distance,thickness,roughness)
    mat.node_tree.nodes['Principled BSDF'].inputs["IOR"].default_value=ior
    return mat


def seat(gap):
    # Parallel offsets of the whole inner heel, including the floor fillet.
    t=np.linspace(-pi/2.,0.,35)
    r=BORE-6.+(6.-gap)*np.cos(t)
    z=13.2+(6.-gap)*np.sin(t)
    return np.vstack(([[2.,z[0]],[37.,z[0]]],np.column_stack((r,z))))


def meniscus(radius,contact=30.,length=2.71):
    """Straight-wall Young-Laplace approximation, angle measured inside liquid."""
    limit=.5*np.deg2rad(90.-contact)
    def offset(t):
        return np.log(np.tan(.5*t))+2.*np.cos(t)
    # A tangent microfillet closes the modelling gap at the wall. Avoid
    # splitting normals exactly at the medium boundary during interchange.
    rounding=.036
    bottom,top=.5*limit,limit
    for _ in range(25):
        mid=.5*(bottom+top)
        if length*(offset(limit)-offset(mid))>rounding*(1.+np.sin(2.*mid)):
            bottom=mid
        else:
            top=mid
    t=mid*np.geomspace(1.,1e-5,146)
    x=radius+length*(offset(t)-offset(limit))
    rise=2.*length*np.sin(t)
    base=rise[0]-rounding*np.cos(2.*mid)
    a=np.linspace(0.,.5*pi+2.*mid,11)[:-1]
    trim=np.column_stack((radius+rounding*(np.cos(a)-1.),base+rounding*np.sin(a)))
    return np.vstack((trim,np.column_stack((x,rise)),[1.25,0.]))


def content():
    heel=seat(GAP)
    radius=BORE-GAP
    upper=meniscus(radius)
    step=SAMPLES*.5*np.sin(2.*pi/SAMPLES)

    def volume(profile):
        a,h=profile[:-1].T
        b,k=profile[1:].T
        return np.sum((a*a+a*b+b*b)*(k-h))*step/3.

    base=np.vstack((heel,upper+[0.,heel[-1,1]]))
    height=heel[-1,1]+(VOLUME-volume(base))/(step*radius*radius)
    liquid=np.vstack((heel,upper+[0.,height]))
    if not 23.<height<103.:
        raise ValueError("Fill outside cylindrical section")
    print("CHECK interior",volume(liquid)*.001,height,liquid[len(heel),1],flush=True)
    return liquid


def vessel():
    # Swirl grows out of a smooth kick-up and dissolves before the neck.
    outside=[[3.,2.9],[30.,2.73],[38.,2.01],[41.,.62],[42.,.16],[43.,0.],[46.,0.],
             [47.,.13],[48.6,.51],[50.37,1.44],[51.71,2.6],[52.51,3.86],[53.1,5.21],
             [53.36,6.48],[53.55,9.1],[53.8,12.6]]
    for h in np.linspace(14.,107.,40):
        outside.append([53.95+.68*np.sin(pi*(h-14.)/101.),h])
    shoulder=outside[-1][0]
    for t in np.linspace(0.,1.,51)[1:]:
        f=t**2*(3.-2.*t)
        outside.append([shoulder*(1.-f)+25.8*f,107.+74.*t])
    outside.extend([[25.8,192.],[25.86,200.],[26.2,207.],[26.87,213.],[27.92,218.],
                    [29.4,223.],[30.94,227.],[32.7,230.45],[33.73,232.11],
                    [34.34,233.32],[34.5,233.9],[34.47,234.56],[34.12,235.12],
                    [33.57,235.49],[32.95,235.56],[32.48,235.48],[31.99,235.21],
                    [31.43,234.47],[30.65,233.07],[29.28,230.27],[27.62,226.45],
                    [26.28,222.9],[25.09,218.61],[24.08,213.87],[23.17,206.82],
                    [22.91,199.],[22.85,191.],[22.85,181.]])
    # Select the highest supporting tangent of the funnel, allowing a slight
    # amount of compression in the stopper.
    center=max(h+sqrt(BALL*BALL-r*r) for r,h in outside if r<BALL)-.065
    for t in np.linspace(1.,0.,51)[1:]:
        f=t**2*(3.-2.*t)
        outside.append([BORE*(1.-f)+22.85*f,107.+74.*t])
    return np.vstack((outside,seat(0.)[::-1])),center


def skin(name,profile,mat,twist=False):
    a=np.arange(SAMPLES)[None,:]*(2.*pi/SAMPLES)
    radius,z=profile[:,0,None],profile[:,1,None]
    if twist:
        def smooth(t):
            t=np.clip(t,0.,1.)
            return t*t*(3.-2.*t)
        t=smooth((z-7.)/23.)*smooth((164.-z)/71.)
        t[np.argmax(z):]=0.
        stripe=.5+.5*np.cos(18.*(a-.00509*z))
        radius=radius+t*(2.04*stripe**1.61-.967)
    rings=np.stack(np.broadcast_arrays(radius*np.cos(a),radius*np.sin(a),z),axis=2)
    return sweep(name,.001*rings,mat)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    liquid=content()
    profile,center=vessel()
    print("CHECK stopper",center,flush=True)
    # Use one absorption shader per closed body: Cycles pairs the shader
    # and object on volume exit. A second shader at a wet/dry boundary may
    # carry spurious absorption into the background. The 16 micron gap keeps
    # surfaces distinct, at the cost of a second optical interface.
    glass=medium("Borosilicate",GLASS,(.963,.992,.985),.024,.0038,.018)
    tea=medium("Amber infusion",INFUSION,(.772,.343,.059),.09,.081,.014)
    skin("Delta body",profile,glass,True)
    skin("Infusion",liquid,tea)
    ball(cork(out,BALL),BALL,center)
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
