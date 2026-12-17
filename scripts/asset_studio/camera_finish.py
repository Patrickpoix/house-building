"""Original hammered leather and filled engravings. All plate coordinates in millimetres."""
from math import sin,cos,pi
import numpy as np
from instrument_face import Print,GLYPHS,FIELD
from hide import cell_edges,lattice
from texture_a019_study import RESOLUTION as N,save_image
from worsted import plain
from saddler import unit


def material(out,name,base,rough,height,mm):
    dy,dx=np.gradient(height,mm/N)
    normal=unit(np.stack((-dx,-dy,np.ones_like(dx)),axis=-1))
    mat=plain(name,(.024,.027,.028),.46)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    for j,(slot,pixels) in enumerate((("Base Color",base),("Roughness",rough),
                                      ("Normal",normal*.5+.5))):
        node=tree.nodes.new("ShaderNodeTexImage")
        node.location=(-865,466-352*j)
        node.image=save_image(name+"_"+slot.replace(" ",""),np.clip(pixels,0.,1.),
                              slot!="Base Color",output=out,pack=True)
        value=node.outputs["Color"]
        if slot=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.location=(-470,-220)
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,shader.inputs[slot])
    return mat


def pebble(out):
    rng=np.random.default_rng(562)
    crack=np.exp(-(cell_edges(rng)/.168)**1.6)
    fleck=lattice(rng,628)
    body=lattice(rng,41)
    tone=1.+.045*body+.128*fleck-.187*crack
    base=np.array((.142,.164,.156),np.float32)*tone[...,None]
    return material(out,"Pebbled",base,.52+.073*crack+.042*fleck,
                    .006*body+.005*fleck-.041*crack,118.)


def key(plate,a,r1,r2,accent=False,width=.158):
    plate.line((r1*sin(a),r1*cos(a)),(r2*sin(a),r2*cos(a)),width,accent)


def arc(plate,s,angle,radius,height,accent=False,flip=1):
    glyphs={**GLYPHS,":":[[(3.,3.),(3.,3.7)],[(3.,7.),(3.,7.7)]]}
    space=[{".":3.,":":4.6," ":5.,"m":9.4}.get(c,8.4) for c in s]
    x=-(sum(space)-2.4)*.5
    for c,advance in zip(s,space):
        for stroke in glyphs[c]:
            pts=[]
            for i,j in stroke:
                a=angle+flip*(x+i)*height/(10.*radius)
                r=radius+flip*(j-5)*height/10.
                pts.append((r*sin(a),r*cos(a)))
            for p,q in zip(pts,pts[1:]):
                plate.line(p,q,.104*height,accent)
        x+=advance


def engrave(out,mode):
    plate=Print()
    if mode=="Iris":
        arc(plate,"80 mm  1:3.5",0.,17.88,1.85)
        for k,label in enumerate(("3.5","4","5.6","8","11","16","22")):
            a=pi+(3-k)*pi/9.
            arc(plate,label,a,17.67,1.64,k==3,-1)
            key(plate,a,18.99,20.02,k==3)
        # Reuse the area inside the lens annulus as a separate shutter dial.
        for k,label in enumerate(("1","2","4","8","15","30","60","125","250","500")):
            a=(k-7)*pi/5.
            arc(plate,label,a,6.35,1.34,k==7)
            key(plate,a,7.34,8.08,k==7)
    else:
        # Relative travel from infinity for a thin lens, fixed 80 mm.
        for distance in (1.,1.1,1.2,1.3,1.5,1.75,2.,2.5,3.,4.,5.,7.,10.,20.):
            delta=80.**2/(distance*1000.-80.)
            a=-80.**2/1920.*.693+delta*.693
            labelled=distance in (1.,1.1,1.2,1.5,2.,3.,5.,10.)
            key(plate,a,13.3 if labelled else 14.12,15.,distance==2.)
            if labelled:
                arc(plate,"%g"%distance,a,11.48,1.72,distance==2.)
        a=-80.**2/1920.*.693
        key(plate,a,13.3,15.)
        for sign in (-1.,1.):
            u=np.linspace(0.,2.*pi,48)
            stroke=[((11.5+.53*sin(t))*sin(a+sign*.054*(1.+cos(t))),
                     (11.5+.53*sin(t))*cos(a+sign*.054*(1.+cos(t)))) for t in u]
            for p,q in zip(stroke,stroke[1:]):
                plate.line(p,q,.18)
        plate.text("m",0.,-7.64,2.4,True)
    ink=plate.ink;accent=plate.accent
    base=np.array((.117,.123,.126),np.float32)*(1.-ink-accent)[...,None]
    base+=np.array((.954,.924,.836),np.float32)*ink[...,None]
    base+=np.array((.956,.451,.153),np.float32)*accent[...,None]
    return material(out,mode,base,.39+.15*(ink+accent),-.016*(ink+accent),FIELD)


def plane(obj,mm=FIELD,axes=(0,1)):
    mesh=obj.data
    xyz=np.array([tuple(v.co) for v in mesh.vertices])
    ids=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",ids)
    uv=.5+xyz[:,axes]*(1000./mm)
    mesh.uv_layers.active.data.foreach_set("uv",uv[ids].ravel().astype(np.float32))
