"""Meridian's original instrument lettering and graduations. No system fonts or logos."""
from math import cos, sin, pi
import numpy as np
from worsted import plain
from texture_a019_study import RESOLUTION, save_image

TAU = 2*pi
FIELD = 50.0
SUB = (0.,-9.75)
COUNTER = 11  # ten full millimetres plus a blank interval between 10 and 0
SCALE = RESOLUTION/FIELD


def loop(cx,cy,w,h):
    return [(cx+w*cos(k*TAU/32),cy+h*sin(k*TAU/32)) for k in range(33)]


# Stroke coordinates in a 6 x 10 cell, y up. Deliberately open, curved numerals.
GLYPHS = {
    "0":[[(.3,3),(.3,7),( .6,8.3),(1.45,9.3),(2.45,9.75),(3.55,9.75),(4.55,9.3),
          (5.4,8.3),(5.7,7),(5.7,3),(5.4,1.7),(4.55,.7),(3.55,.25),(2.45,.25),
          (1.45,.7),(.6,1.7),(.3,3)]],
    "1":[[(1,8),(3.5,9.75),(3.5,.25)],[(1.4,.25),(5.6,.25)]],
    "2":[[(.3,7.5),(.6,8.5),(1.4,9.35),(2.5,9.75),(3.65,9.75),(4.8,9.3),(5.55,8.4),
          (5.7,7.35),(5.3,6.1),(4.4,5),(.25,.25),(5.75,.25)]],
    "3":[[(.45,9.7),(5.4,9.7),(2.5,5.6),(3.9,5.6),(5.1,4.9),(5.7,3.6),(5.6,2.3),
          (5,1.1),(3.9,.4),(2.5,.23),(1.1,.62),(.3,1.4)]],
    "4":[[(4.5,.2),(4.5,9.75),(.2,3),(5.9,3)]],
    "5":[[(5.45,9.75),(.9,9.75),(.55,5.3),(2.2,6),(3.7,6),(4.95,5.4),(5.65,4.1),
          (5.65,2.6),(5,1.2),(3.9,.4),(2.3,.24),(1,.69),(.3,1.45)]],
    "6":[[(5,9.65),(3.5,9.5),(2,8.5),(.85,6.9),(.3,5.1),(.27,3.3)],loop(3,3.1,2.7,2.86)],
    "7":[[(.2,9.75),(5.6,9.75),(1.7,.24)]],
    "8":[loop(3,7.37,2.42,2.37),loop(3,2.66,2.7,2.45)],
    "9":[loop(3,6.9,2.7,2.86),[(5.7,6.7),(5.7,4.9),(5.15,3.1),(4,1.5),(2.5,.5),(1,.35)]],
    "m":[[(.1,.25),(.1,6.3)],[(.1,5.1),(1.3,6.3),(2.7,6.3),(3.4,5.4),(3.4,.25)],
         [(3.4,5.2),(4.55,6.3),(5.8,6.3),(6.6,5.4),(6.6,.25)]],
    ".":[[(1,.2),(1,.53)]],"-":[[(0,4.3),(4.2,4.3)]]," ":[],
}


class Print:
    def __init__(self):
        self.ink=np.zeros((RESOLUTION,RESOLUTION),dtype=np.float32)
        self.accent=np.zeros_like(self.ink)

    def line(self,a,b,width,accent=False):
        dx,dy=b[0]-a[0],b[1]-a[1]
        box=[(max(0,int((min(l,r)-width+FIELD/2)*SCALE)-1),
              min(RESOLUTION,int((max(l,r)+width+FIELD/2)*SCALE)+2)) for l,r in zip(a,b)]
        (l,r),(bottom,top)=box
        px=(np.arange(l,r)[None,:]+.5)/SCALE-FIELD/2-a[0]
        py=(np.arange(bottom,top)[:,None]+.5)/SCALE-FIELD/2-a[1]
        f=np.clip((px*dx+py*dy)/(dx*dx+dy*dy),0,1)
        coverage=np.clip(.5+SCALE*(width*.5-np.hypot(px-f*dx,py-f*dy)),0,1)
        area=(self.accent if accent else self.ink)[bottom:top,l:r]
        np.maximum(area,coverage,out=area)

    def text(self,label,x,y,height,accent=False):
        advance={".":3.1," ":4.6,"-":6,"m":9.2}
        offsets=[advance.get(c,8.3) for c in label]
        scale=height/10
        x-=(sum(offsets)-2.3)*scale/2
        for c,w in zip(label,offsets):
            for stroke in GLYPHS[c]:
                path=[(x+i*scale,y+(j-5)*scale) for i,j in stroke]
                for a,b in zip(path,path[1:]):
                    self.line(a,b,max(.100,1.05*scale),accent)
            x+=w*scale

    def scale(self,at,divisions,radius,font,factor,marks=None):
        for k in range(marks if marks is not None else divisions):
            angle=TAU*k/divisions
            def point(r):
                return at[0]+r*sin(angle),at[1]+r*cos(angle)
            major=k%factor==0
            if divisions==100:
                deep=3.45 if major else 2.75 if k%5==0 else 1.72
                width=.245 if major else .177 if k%5==0 else .124
            else:
                deep=.95 if major else .51
                width=.121 if major else .078
            self.line(point(radius-deep),point(radius),width)
            if major:
                self.text(str(k if divisions==100 else k//factor),
                          *point(radius-(5.81 if divisions==100 else 1.92)),font)


def printed(out):
    plate=Print()
    plate.scale((0,0),100,23.75,2.29,10)
    plate.scale(SUB,COUNTER*5,5.66,.94,5,marks=51)
    plate.text("0.01 mm",8.63,4.75,1.72)
    plate.text("0-10",8.63,1.82,1.39,True)
    x=np.linspace(-25,25,RESOLUTION,dtype=np.float32)
    rad=np.hypot(x[None,:]-SUB[0],x[:,None]-SUB[1])
    plate.accent=np.maximum(plate.accent,np.clip(.5+SCALE*(.058-np.abs(rad-5.99)),0,1))
    rng=np.random.default_rng(27)
    tooth=rng.normal(0,.012,rad.shape).astype(np.float32)
    field=np.array((.893,.877,.819),np.float32)*(1+tooth[:,:,None])
    field*=1-.054*(rad<5.99)[:,:,None]
    for mask,color in ((plate.ink,(.062,.093,.112)),(plate.accent,(.706,.252,.107))):
        field=field*(1-mask[:,:,None])+np.asarray(color,np.float32)*mask[:,:,None]
    roughness=.61+2.1*tooth-.17*(plate.ink+plate.accent)
    relief=.000008*(plate.ink+plate.accent)+.000036*tooth
    dy,dx=np.gradient(relief,FIELD*.001/RESOLUTION)
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    mat=plain("Warm opal / two-colour scale",(.79,.753,.68),.6)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    for row,(channel,pixels) in enumerate((("Base Color",field),("Roughness",roughness),
                                            ("Normal",.5*normal+.5))):
        node=tree.nodes.new("ShaderNodeTexImage")
        node.location=(-825,450-row*320)
        node.image=save_image("Meridian_"+channel.replace(" ",""),pixels,channel!="Base Color",
                              output=out,pack=True)
        node.extension="EXTEND"
        value=node.outputs["Color"]
        if channel=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.location=(-480,-180)
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,shader.inputs[channel])
    return mat
