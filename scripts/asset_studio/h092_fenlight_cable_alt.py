"""Supplemental H092 cable-notch photograph from the unchanged archive.

The previous balcony-style viewpoint was behind the opaque room-wall prop.
This close and shallow overhead viewpoint starts on the tank side of that
wall, with a darker lower stage and actual exposed slot/cable sight lines.
It does not export, edit or resave the product.
"""
import math,sys
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import mat
from h092_fenlight_aquarium import bx
import h092_fenlight_aquarium as base

CAMERA=((.254,.250,.489),(.147,.123,.284),.152,.883)
PORT="Photo only independent 5p72mm routing cable witness"

def camera_ray(p):
    x,t,_,_=CAMERA
    D=np.asarray(t)-np.asarray(x)
    D=D/np.linalg.norm(D)
    return tuple(np.asarray(p)-206.*D),tuple(D)

def visible(cast,names):
    # Match orthographic ray direction, not a perspective proxy. Check the
    # raised lead, the span just above the cut, and the adjacent optically
    # open notch against the two actual neighboring solid glass patches.
    x=base.CX
    good=0
    P=((x,112.57,275.31),(x,112.6,285.7),(x+.37,115.96,297.39),
       (x+2.79,124.45,307.99),(x+6.28,137.11,313.83),(x+8.12,154.67,313.47))
    for p in P:
        a,d=camera_ray(p)
        q=cast(PORT,a,d,218.)
        if q is None:raise ValueError("camera ray must hit the actual visible photo cable")
        if all(cast(n,a,d,max(0.,float(np.linalg.norm(np.array(q)-a))-.07)) is None for n in names if n!=PORT):
            good+=1
    if good<4:raise ValueError("opaque/photo stage masks real notch cable from the supplemental camera")
    for d0,solid in ((-8.6,False),(8.6,False),(-22.5,True),(22.5,True)):
        p,pd=camera_ray((x+d0,112.35,280.7))
        q=cast(base.LIDR,p,pd,216.)
        if (q is not None)!=solid:raise ValueError("camera view must distinguish the cable notch and its adjacent actual lid")
    print(f"H092 cable supplemental geometry: {good} unobstructed cable probes and four adjacent glass/void sightlines",flush=True)

def photo(c,v):
    if v!="cable":raise ValueError("supplemental cable view only")
    f=mat("Photo only subdued dark olive mineral floor for glass edge contrast",.889,(.116,.149,.124))[0]
    bx(c,"Photo only subdued lower satin sweep with no front wall",-1830.,1640.,-1670.,1810.,-35.,-.13,49.,f)
    o=base.cable(c)
    m=mat("Photo only cinnamon-clay inactive elastomer cable contrast",.683,(.367,.124,.062))[0]
    o.data.materials.clear();o.data.materials.append(m)
    bpy.context.view_layer.update()
    O={q.name:q for q in bpy.context.scene.objects if q.type=="MESH"}
    visible(lambda n,p,d,L:base.cast(O[n],p,d,L),O)

if __name__=="__main__":
    a=base.cli()
    if (a.action,a.format,a.view,a.size)!=("render","blend","cable",1600):
        raise ValueError("use render rNN --format blend --view cable --size 1600")
    base.CAM["cable"]=CAMERA
    base.photo=photo
    base.render(a)
