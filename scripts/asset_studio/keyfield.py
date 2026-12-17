"""A custom engraved keyboard alphabet, dipped key faces and a graduated paper bail."""
from math import pi
import numpy as np
from instrument_face import Print,GLYPHS,loop,FIELD
from camera_finish import material,plane
from meridian import turn,profile
from worsted import plain

ALPHA={
    "A":[[(0,0),(3,10),(6,0)],[(1,3.4),(5,3.4)]],
    "B":[[(0,0),(0,10),(3.9,10),(5.3,9),(5.6,7.6),(5.2,6.2),(4,5.3),(0,5.3)],
         [(4,5.3),(5.5,4.5),(6,2.7),(5.4,.9),(3.9,0),(0,0)]],
    "C":[[(6,8.5),(4.6,9.9),(2,9.9),(.6,8.6),(0,6),(0,3),(.8,1.1),(2.1,0),(4.7,0),(6,1.4)]],
    "D":[[(0,0),(0,10),(3.3,10),(5,9.1),(6,7.2),(6,2.7),(5,.9),(3.3,0),(0,0)]],
    "E":[[(6,10),(0,10),(0,0),(6,0)],[(0,5.2),(4.7,5.2)]],
    "F":[[(6,10),(0,10),(0,0)],[(0,5.2),(4.7,5.2)]],
    "G":[[(6,8.6),(4.6,10),(2.1,10),(.5,8.6),(0,6.3),(0,3.2),(.8,1.1),(2,0),
          (4.3,0),(5.9,1.3),(5.9,4.8),(3.25,4.8)]],
    "H":[[(0,10),(0,0)],[(6,10),(6,0)],[(0,5.1),(6,5.1)]],
    "I":[[(.7,10),(5.3,10)],[(3,10),(3,0)],[(.7,0),(5.3,0)]],
    "J":[[(1.2,10),(5.8,10)],[(4.5,10),(4.5,2.3),(4,1),(3,0),(1.4,0),(.2,1.2)]],
    "K":[[(0,0),(0,10)],[(0,3.7),(5.7,10)],[(2.4,6.2),(6,0)]],
    "L":[[(0,10),(0,0),(6,0)]],
    "M":[[(0,0),(0,10),(3,3.8),(6,10),(6,0)]],
    "N":[[(0,0),(0,10),(6,0),(6,10)]],
    "O":[loop(3,5,3,5)],
    "P":[[(0,0),(0,10),(4,10),(5.7,8.6),(5.7,6.2),(4,4.8),(0,4.8)]],
    "Q":[loop(3,5,3,5),[(3.7,2.6),(6.6,-.7)]],
    "R":[[(0,0),(0,10),(4,10),(5.7,8.6),(5.7,6.2),(4,4.8),(0,4.8)],[(2.8,4.8),(6,0)]],
    "S":[[(5.7,8.9),(4.3,10),(2.2,10),(.5,9),(.3,7.4),(1,6.2),(5.3,4.3),(6,3),
          (5.8,1.3),(4.3,.1),(2,.1),(.2,1.3)]],
    "T":[[(0,10),(6,10)],[(3,10),(3,0)]],
    "U":[[(0,10),(0,2.5),(.7,1),(2.1,0),(3.9,0),(5.4,1.1),(6,2.6),(6,10)]],
    "V":[[(0,10),(3,0),(6,10)]],
    "W":[[(0,10),(1.,0),(3,5.9),(5,0),(6,10)]],
    "X":[[(0,0),(6,10)],[(0,10),(6,0)]],
    "Y":[[(0,10),(3,5.2),(6,10)],[(3,5.2),(3,0)]],
    "Z":[[(0,10),(6,10),(0,0),(6,0)]],
    "!":[[(3,10),(3,3)],[(3,.2),(3,.53)]],
    '"':[[(1.5,10),(1.5,7.)],[(4.5,10),(4.5,7.)]],
    "#":[[(2,10),(.8,0)],[(5.2,10),(4,0)],[(0,3),(6,3)],[(0,7),(6,7)]],
    "$":[[(3,11),(3,-1)]],
    "%":[[(0,0),(6,10)],loop(1.1,8.5,1.1,1.5),loop(4.9,1.5,1.1,1.5)],
    "^":[[(.1,5),(3,10),(5.9,5)]],
    "&":[[(6,.1),(.8,7.3),(.8,9),(2,10),(3.4,10),(4.6,8.6),(4.,7.1),(.2,3.8),(.2,1.6),(1.6,.1),
          (3.3,.1),(4.7,1.4),(6,4.9)]],
    "*":[[(3,9),(3,1)],[(0,7),(6,3)],[(0,3),(6,7)]],
    "(":[[(4.9,10),(3,7.8),(2.1,5),(3,2.2),(4.9,0)]],
    ")":[[(1.1,10),(3,7.8),(3.9,5),(3,2.2),(1.1,0)]],
    "_":[[(0,0),(6,0)]],"+":[[(0,5),(6,5)],[(3,8),(3,2)]],
    "=":[[(0,3.5),(6,3.5)],[(0,6.5),(6,6.5)]],
    ";":[[(3,7),(3,7.5)],[(3,3),(2.2,.5)]],":":[[(3,7),(3,7.5)],[(3,2.5),(3,3)]],
    ",":[[(3,2),(2,-.6)]],".":[[(3,1),(3,.4)]],"/":[[(0,0),(6,10)]],
    "<":[[(6,8.5),(0,5),(6,1.5)]],">":[[(0,8.5),(6,5),(0,1.5)]],
    "?":[[(.3,8),(1.1,9.4),(2.7,10),(4.5,9.6),(5.4,8.5),(5.3,6.6),(3.,4.6),(3.,3.)],
         [(3,.3),(3,.6)]],
}
ALPHA["$"]+=ALPHA["S"]

ROWS=("1234567890-=","QWERTYUIOP","ASDFGHJKL;","ZXCVBNM,./")
SHIFT=dict(zip(ROWS[0]+';,./','!"#$%^&*()_+:<>?'))
LEGENDS="".join(ROWS)
MODES=("TAB","BACK","LOCK","SHIFT")
POOL=tuple(LEGENDS)+MODES
CENTRE={k:np.array((i%8-3.5,i//8-3.5))*FIELD/8 for i,k in enumerate(POOL)}
PITCH=19.1


def inscribe(plate,label,x,y,height,accent=False):
    step=.81*height
    for j,char in enumerate(label):
        for stroke in (ALPHA[char] if char in ALPHA else GLYPHS[char]):
            delta=(j-.5*(len(label)-1))*step
            xy=[(x+delta+height*(u-3.)*.1,y+height*(v-5.)*.1) for u,v in stroke]
            for a,b in zip(xy,xy[1:]):
                plate.line(a,b,.112*height,accent)


def laminate(out):
    plate=Print()
    for char,(x,y) in CENTRE.items():
        if char in SHIFT:
            inscribe(plate,char,x,y-.874,1.26)
            inscribe(plate,SHIFT[char],x,y+.914,1.04,True)
        else:
            inscribe(plate,char,x,y,1.94 if len(char)==1 else .845)
    mask=plate.ink+plate.accent
    dye=np.array((.863,.821,.69),np.float32)*(1.-mask[...,None])
    dye+=np.array((.115,.142,.139),np.float32)*plate.ink[...,None]
    dye+=np.array((.571,.187,.093),np.float32)*plate.accent[...,None]
    return material(out,"Ivory keys",dye,.339+.134*mask,-.028*mask,FIELD*3.32)


def board(out,bronze,steel):
    faces=laminate(out)
    resin=plain("Dark surround",(.021,.044,.047),.366)
    for row,labels in enumerate(ROWS):
        y=-17.-row*20.5
        h=68.-7.8*row
        offset=(0.,-3.8,0.,4.6)[row]
        seats=[(char,i-.5*(len(labels)-1)) for i,char in enumerate(labels)]
        if row==1:
            seats.extend([("TAB",-5.5),("BACK",5.5)])
        if row==2:
            seats.append(("LOCK",-5.5))
        if row==3:
            seats.extend([("SHIFT",-5.5),("SHIFT",5.5)])
        for char,k in seats:
            x=offset+k*PITCH
            p=x,y,h
            # Steel pushrod entering a tapered guide in the inclined keyboard well.
            seat=38.1+.357*(y+55)+3.2*np.hypot(1.,.357)
            turn("Bushing",[(1.85,-1.56),(4.32,-1.56),(4.32,.28),(4.04,.61),
                             (2.64,.7),(2.22,1.54),(1.87,1.54)],resin,hollow=True,
                 origin=(x,y,seat),count=40)
            turn("Stem",[(1.21,20.-h),(1.74,20.-h),(1.74,-5.)],steel,origin=p,count=24)
            turn("Resin shell",[(2.31,-7.1),(3.4,-6.7),(7.72,-5.1),(8.38,-4.47),
                                (8.7,-3.48),(8.7,-1.7),(8.,-1.2),(3.,-1.2)],resin,origin=p,count=48)
            turn("Rolled edge",[(7.36,-1.88),(8.69,-1.86),(8.92,-1.64),(8.92,.23),
                                (8.66,.64),(8.23,.81),(7.67,.81),(7.44,.58),(7.36,.21)],
                 bronze,hollow=True,origin=p,count=64)
            cap=turn("Legend "+(char if char.isalnum() else "mark "+str(ord(char))),[(.87,-1.41),(7.53,-1.41),(7.53,.44),(7.39,.57),
                                     (7.13,.54),(6.,.297),(4.,.09),(2.,.016),(.6,0.)],
                     faces,origin=p,count=72)
            mesh=cap.data
            uv=np.array([tuple(v.co)[:2] for v in mesh.vertices])*1000./3.32
            uv=.5+(uv+CENTRE[char])/FIELD
            ids=np.empty(len(mesh.loops),np.int32)
            mesh.loops.foreach_get("vertex_index",ids)
            mesh.uv_layers.active.data.foreach_set("uv",uv[ids].ravel().astype(np.float32))


def scale(out):
    # Ten columns per inch. Bottom ticks face the strike point.
    atlas=Print()
    u=FIELD/220
    for i in range(81):
        x=(i-40)*2.54*u
        length=(3.2 if i%10==0 else 2.4 if i%5==0 else 1.32)
        atlas.line((x,-4.12*u),(x,(length-4.12)*u),(.284 if i%5==0 else .184)*u,i%10==0)
        if i%10==0:
            inscribe(atlas,str(i),x,1.7*u,3.22*u)
    mask=atlas.ink+atlas.accent
    base=np.array((.858,.825,.708),np.float32)*(1.-mask[...,None])
    base+=np.array((.096,.135,.138),np.float32)*atlas.ink[...,None]
    base+=np.array((.625,.245,.164),np.float32)*atlas.accent[...,None]
    mat=material(out,"Pica rail",base,.388+.09*mask,-.016*mask,220.)
    obj=profile("Column guide",[(-107,-5.),(107,-5.),(107,5.),(-107,5.)],1.4,0,mat,.35)
    plane(obj,220.)
    obj.rotation_euler.x=pi/2
    obj.location=(0.,.09478,.119)
    return obj


LOWER={
    "a":[loop(2.9,3.2,2.7,3.2),[(5.6,6.4),(5.6,0)]],
    "b":[[(.2,0),(.2,10)],loop(2.9,3.2,2.7,3.2)],
    "c":[[(5.4,5.6),(4.3,6.4),(2,6.4),(.4,5),(.1,3.3),(.4,1.5),(1.9,0),(4.2,0),(5.5,.9)]],
    "d":[[(5.6,0),(5.6,10)],loop(2.9,3.2,2.7,3.2)],
    "e":[[(.1,3.3),(5.6,3.3),(5.3,5.1),(4.,6.4),(2,6.4),(.3,5),(.1,3.3),(.4,1.4),
          (2,0),(4.3,0),(5.4,.9)]],
    "f":[[(5.4,9.7),(4,10),(2.5,9.6),(2.,8.),(2.,0)],[(.3,6.1),(5,6.1)]],
    "g":[loop(2.9,3.2,2.7,3.2),[(5.6,6.4),(5.6,-1.8),(4.6,-3),(2.1,-3),(.8,-2.5)]],
    "h":[[(.3,10),(.3,0)],[(.3,4.5),(2,6.4),(4.1,6.4),(5.5,5.2),(5.5,0)]],
    "i":[[(3,6.4),(3,0)],[(3,9.3),(3,9.6)]],
    "j":[[(4,6.4),(4,-1.6),(3.1,-3),(1.3,-3)],[(4,9.3),(4,9.6)]],
    "k":[[(.4,10),(.4,0)],[(.4,2.6),(5.4,6.4)],[(2.2,4),(5.7,0)]],
    "l":[[(2,10),(2,1),(2.9,0),(4.1,0)]],
    "m":[[(0,0),(0,6.4)],[(0,5.3),(1.5,6.4),(2.8,5.5),(2.8,0)],[(2.8,5.2),(4.5,6.4),
          (5.9,5.5),(5.9,0)]],
    "n":[[(.3,6.4),(.3,0)],[(.3,4.5),(2,6.4),(4.1,6.4),(5.5,5.2),(5.5,0)]],
    "o":[loop(3,3.2,2.8,3.2)],
    "p":[[(.2,-3),(.2,6.4)],loop(2.9,3.2,2.7,3.2)],
    "q":[[(5.6,-3),(5.6,6.4)],loop(2.9,3.2,2.7,3.2)],
    "r":[[(.9,6.4),(.9,0)],[(.9,4.5),(2.6,6.4),(4.7,6.4)]],
    "s":[[(5.4,5.8),(4.2,6.4),(1.9,6.4),(.5,5.6),(.5,4.5),(1.4,3.8),(4.8,2.9),
          (5.5,2.2),(5.5,1.1),(4.2,0),(1.8,0),(.5,.7)]],
    "t":[[(2,9),(2,1),(3,0),(4.6,0)],[(.5,6.3),(4.6,6.3)]],
    "u":[[(.3,6.4),(.3,1.6),(1.8,0),(4,0),(5.6,1.5)],[(5.6,6.4),(5.6,0)]],
    "v":[[(.1,6.4),(3,0),(5.9,6.4)]],
    "w":[[(0,6.4),(1.3,0),(3,4.9),(4.7,0),(6,6.4)]],
    "x":[[(.3,6.4),(5.7,0)],[(5.7,6.4),(.3,0)]],
    "y":[[(.1,6.4),(3,0)],[(5.9,6.4),(2.,-2.4),(.1,-3)]],
    "z":[[(.4,6.4),(5.6,6.4),(.4,0),(5.6,0)]],
}
ALPHA.update(LOWER)
TYPECELL={k:np.array((i%8-3.5,i//8-2.5))*(FIELD/8,FIELD/6) for i,k in enumerate(LEGENDS)}


def dies(out):
    plate=Print()
    for k,(x,y) in TYPECELL.items():
        inscribe(plate,k.lower(),x,y-1.55,1.94)
        inscribe(plate,SHIFT.get(k,k),x,y+1.55,1.94)
    mask=plate.ink
    base=np.array((.472,.45,.403),np.float32)*(.683+.317*mask[...,None])
    mat=material(out,"Paired dies",base,.407-.162*mask,.063*mask,FIELD)
    mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.91
    return mat


def type_uv(obj,k):
    # Mirrored in receiver space: top of a resting type block points at the operator.
    mesh=obj.data
    xy=np.array([tuple(v.co)[:2] for v in mesh.vertices])*1000.
    uv=.5+(xy*(1.,-1.)+TYPECELL[k])/FIELD
    ids=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",ids)
    mesh.uv_layers.active.data.foreach_set("uv",uv[ids].ravel().astype(np.float32))
