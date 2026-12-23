"""H178 | 'Sunday Cocoa': compact countertop chocolate temperer.
Original sandstone appliance with a removable bowl over an annular seat,
stationary perforated baffle, eased scraper, actual separate sensing stem,
and housed temperature controls. Geometric pose and display only; no
electronics, temperature-control curve, resistance, or certification claims.
https://www.chocovision.com/shop-all/p/revolation-2-c
https://www.chocovision.com/shop-all/p/revolation-v
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ASSET="H178"
CY=4.40
TURN=math.radians(36.)
N=192
ROLES=("Case","Feet","Seat","Bowl","Bridge","Baffle","Scraper","Probe","Fascia","Screen","Glyphs","Dial")
MATS=("H178 circular satin stainless bowl","H178 warm oiled cherry controls","H178 sandstone enamel housing",
      "H178 muted opal sage baffle","H178 dark chocolate polymer accents","H178 blue charcoal LCD","H178 warm pale teal lit glyphs")
def check(ok,message):
    if not ok:raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None];t=math.tau
    a=.51*np.sin(t*(5.24*x-8.3*y))+.34*np.cos(t*(8.27*x+6.56*y))
    metal=.62*np.sin(t*(354.7*x+2.83*y+.29*a))+.21*np.cos(t*(647.4*x-7.8*y))
    grit=.47*np.sin(t*(201.4*x-185.3*y))+.34*np.cos(t*(367*x+243.7*y))
    wood=.51*np.cos(t*(41.77*x+1.58*y+.78*a))+.34*np.sin(t*(91.28*x+4.11*y))
    pores=(.5+.5*np.sin(t*(178.1*x+5.11*y+.51*a)))**12
    steel=material(out,MATS[0],np.array((.480,.457,.423),dtype=np.float32)*(1+(.041*a+.032*metal+.026*grit)[...,None]),
                   .371+.042*metal+.028*a,.008*(.53*metal+.21*grit),83.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    oak=material(out,MATS[1],np.array((.356,.158,.072),dtype=np.float32)*(1+(.18*wood+.119*a-.124*pores)[...,None]),
                 .471+.043*wood+.057*pores,.0103*(.34*wood-.21*pores+.18*grit),78.)
    oak.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    moss=plain(MATS[2],(.394,.269,.173),.435)
    moss.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.23
    sage=plain(MATS[3],(.202,.265,.184),.50)
    cocoa=plain(MATS[4],(.096,.063,.055),.52)
    screen=plain(MATS[5],(.031,.066,.066),.38)
    lit=plain(MATS[6],(.558,.742,.633),.432)
    bs=lit.node_tree.nodes["Principled BSDF"]
    bs.inputs["Emission Color"].default_value=(.52,.72,.62,1.)
    bs.inputs["Emission Strength"].default_value=.13
    return steel,oak,moss,sage,cocoa,screen,lit

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def loop(self,R):
        j=len(self.v)
        self.v.extend(R)
        return list(range(j,len(self.v)))
    def join(self,a,b,omit=()):
        n=max(len(a),len(b))
        for i in range(n):
            if i in omit:continue
            j=(i+1)%n
            if len(a)==1:f=(a[0],b[j],b[i])
            elif len(b)==1:f=(a[i],a[j],b[0])
            else:f=(a[i],a[j],b[j],b[i])
            self.f.append(f)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring))
    def put(self,role,M,uv_fn=None,interior=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        if interior is not None:
            material,first=interior
            me.materials.append(material)
            for p in me.polygons:
                if p.index>=first:
                    p.material_index=1
        uv=me.uv_layers.new(name="Tempering bowl satin and cherry end-grain UV")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*4.,.5+(y+.17*z)*8.)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob












def circle(r,z,n=N,x=0.,y=CY):
    return [(x+r*math.cos(t),y+r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def soft(t,x,y,p):
    c,s=math.cos(t),math.sin(t)
    return x*math.copysign(abs(c)**p,c),y*math.copysign(abs(s)**p,s)

def turn_bowl(o):
    if o is not None:
        o.shape_key_add(name="Basis")
        k=o.shape_key_add(name="Service bowl geometric turn")
        c,s=math.cos(TURN),math.sin(TURN);y0=CY*.001
        for v,q in zip(o.data.vertices,k.data):
            x,y,z=v.co
            q.co=(x*c-(y-y0)*s,y0+x*s+(y-y0)*c,z)
        k.value=0.

def chassis(enamel,cocoa):
    m=Mesh();G=[]
    P=((0.,0.,4.33,0.,1.),(115.,90.11,4.33,0.,.60),(121.17,97.45,5.09,0.,.61),
       (125.48,101.36,8.96,0.,.62),(129.63,106.21,15.29,0.,.61),
       (132.38,110.30,23.25,.08,.61),(133.29,112.64,34.19,.12,.61),
       (133.01,113.82,52.31,.33,.61),(132.88,112.53,68.71,.51,.61),
       (132.27,109.61,82.77,.67,.62),(130.65,104.55,93.19,.79,.64),
       (128.26,101.29,100.68,.80,.67),(125.33,98.66,105.96,.82,.70),
       (120.52,96.48,108.48,.86,.74),(116.79,95.42,109.19,.9,.80),
       (108.66,95.18,109.67,.97,.91),(97.08,95.02,109.68,1.,.99),
       (95.56,95.56,109.52,1.,1.),(94.61,94.61,108.78,1.,1.),
       (94.16,94.16,107.78,1.,1.),(93.95,93.95,105.63,1.,1.),
       (92.99,92.99,102.92,1.,1.),(91.34,91.34,98.16,1.,1.),
       (89.48,89.48,91.62,1.,1.),(85.31,85.31,83.26,1.,1.),
       (82.07,82.07,75.01,1.,1.),(78.35,78.35,68.09,1.,1.),
       (70.42,70.42,60.96,1.,1.),(64.91,64.91,55.38,1.,1.),
       (58.37,58.37,51.92,1.,1.),(52.21,52.21,50.93,1.,1.),(0.,0.,50.55,1.,1.))
    for w,l,z,cy,p in P:
        G.append([(x,CY*cy+y,z) for t in (i*math.tau/N for i in range(N)) for x,y in (soft(t,w,l,p),)]
                 if w else [(0.,CY*cy,z)])
    m.add(G)
    m.put("Case | rounded sandstone shell with deep open tempered bowl well",enamel)
    m=Mesh()
    for x in (-92.23,92.23):
        for y in (-72.11,72.11):
            m.add([[(r*math.cos(t)+x,1.13*r*math.sin(t)+y,z) for t in (i*math.tau/76 for i in range(76))]
                  if r else [(x,y,z)] for z,r in ((.08,0.),(.08,12.66),(.57,14.04),(2.89,14.71),
                              (4.98,14.49),(5.1,12.23),(5.1,0.))])
    m.put("Feet | four warm charcoal ventilating and protecting supports",cocoa)

def metalwork(steel,cocoa):
    m=Mesh()
    P=((50.91,47.82),(50.91,62.02),(51.42,63.83),(52.34,64.28),(55.06,63.81),
       (57.11,62.56),(59.34,59.24),(59.58,57.91),(59.58,49.37),(58.32,48.71),(56.31,47.83))
    m.add([circle(r,z) for z,r in P],close=True)
    m.put("Seat | stationary annular turntable well support",cocoa)
    m=Mesh()
    P=((59.59,0.),(59.59,53.24),(60.11,58.92),(61.02,64.58),(62.64,70.28),(66.20,74.53),
       (72.04,79.06),(81.19,83.02),(91.6,87.90),(101.16,91.29),(107.59,93.18),
       (111.74,94.35),(114.37,94.76),(115.07,96.04),(115.77,96.99),(116.92,97.14),
       (118.19,96.65),(118.85,95.73),(118.97,93.58),(118.51,91.61),(117.78,90.59),
       (116.09,90.11),(111.89,88.72),(101.14,86.07),(91.54,82.86),(81.52,78.53),
       (73.31,73.88),(67.34,67.65),(64.41,60.89),(63.18,54.45),(62.98,48.11),(62.96,0.))
    m.add([circle(r,z) for z,r in P])
    turn_bowl(m.put("Bowl | lift-out polished bowl with real tapered chocolate cavity",steel,
                    lambda _,x,y,z,p,me:(.44+x*4.92+(y-.001*CY)*4.91+z*6.54,.46+y*4.32+z*4.82)))
YS=23.12
ZROW=(72.28,81.40,94.62,107.50,118.52,126.37)
XROW=(-1.,-.84,-.63,-.38,-.13,.13,.38,.63,.84,1.)

def blend_width(z):
    q=(z-72.28)/54.09
    return 61.23+22.6*q-4.86*q*q

def witnesses():
    return [(i,j) for i in range(1,8) for j in (1,2)]

def divider(sage):
    m=Mesh();LUT={}
    n=10
    def face_sample(a,b,c,d):
        return ([(a+(b-a)*j/n,c) for j in range(n)]+[(b,c+(d-c)*j/n) for j in range(n)]
                +[(b-(b-a)*j/n,d) for j in range(n)]+[(a,d-(d-c)*j/n) for j in range(n)])
    def select(T,sy):
        Q=[]
        for u,z in T:
            x=round(u*blend_width(z),8);z=round(z,8)
            k=(x,z,sy)
            if k not in LUT:LUT[k]=m.loop([(x,YS+sy*2.08,z)])[0]
            Q.append(LUT[k])
        return Q
    hole_set=set(witnesses())
    for i,(a,b) in enumerate(zip(XROW,XROW[1:])):
        for j,(c,d) in enumerate(zip(ZROW,ZROW[1:])):
            P=face_sample(a,b,c,d)
            F=select(P,-1);K=select(P,1)
            x=.5*(a+b);zz=.5*(c+d);xc=x*blend_width(zz)
            if (i,j) in hole_set:
                ts=[math.atan2(z-zz,u*blend_width(z)-xc) for u,z in P]
                N=[F]
                for yy,cone in ((-2.08,.33),(-1.69,0.),(1.69,0.),(2.08,.32)):
                    r=3.28+.18*((i+j)%2)
                    dest=3.48-.16*((i+j)%2)
                    N.append(m.loop([(xc+(r+cone)*math.cos(a),YS+yy,zz+(dest+cone)*math.sin(a)) for a in ts]))
                N.append(K)
                for aa,bb in zip(N,N[1:]):m.join(aa,bb)
            else:
                m.join(F,m.loop([(xc,YS-2.08,zz)]))
                m.join(m.loop([(xc,YS+2.08,zz)]),K)
    P=[]
    for a,b in zip(XROW,XROW[1:]):P.extend((a+(b-a)*j/n,ZROW[0]) for j in range(n))
    for a,b in zip(ZROW,ZROW[1:]):P.extend((XROW[-1],a+(b-a)*j/n) for j in range(n))
    for a,b in zip(XROW[:0:-1],XROW[-2::-1]):P.extend((a+(b-a)*j/n,ZROW[-1]) for j in range(n))
    for a,b in zip(ZROW[:0:-1],ZROW[-2::-1]):P.extend((XROW[0],a+(b-a)*j/n) for j in range(n))
    u=select(P,-1);v=select(P,1)
    A=m.loop([(x*1.003,YS-.61,63.5+(z-63.5)*1.002) for x,y,z in (m.v[i] for i in u)])
    B=m.loop([(x*1.003,YS+.61,63.5+(z-63.5)*1.002) for x,y,z in (m.v[i] for i in v)])
    m.join(v,B);m.join(B,A);m.join(A,u)
    m.put("Baffle | one fixed lift-out seeded divider with fourteen true circulation ports",sage,
          lambda _,x,y,z,p,me:(.49+x*2.67+y*12.87,.37+z*3.27))

def bridge(sage,steel,cocoa):
    m=Mesh()
    for x in (-46.19,46.19):
        rows=[]
        S=((24.04,124.55,6.69,4.85),(27.37,127.05,7.39,5.13),(34.11,131.46,7.40,5.37),
           (48.49,134.13,7.16,5.31),(62.43,133.29,7.00,5.16),(77.56,128.64,7.08,5.28),
           (92.49,122.08,8.50,5.33),(98.72,112.63,8.69,5.36),(98.91,103.06,8.23,4.87),
           (98.93,100.11,7.02,3.92))
        for y,z,w,h in S:
            rows.append([(x+w*math.cos(t),y,z+h*math.sin(t)) for t in (j*math.tau/100 for j in range(100))])
        m.add(rows)
    m.put("Bridge | two removable support struts anchor baffle to rear deck",sage)
    m=Mesh()
    P=((68.12,0.),(68.12,56.92),(68.13,59.14),(68.72,61.35),(69.58,62.03),
       (70.72,62.41),(74.59,63.20),(75.61,62.00),(76.79,58.67),(76.87,0.))
    S=[]
    for z,w in P:
        S.append([(u,YS+v-3.10,z) for t in (i*math.tau/148 for i in range(148))
                  for u,v in (soft(t,w,3.12,.66),)] if w else [(0.,YS-3.10,z)])
    m.add(S)
    m.put("Scraper | broad low inert flexible baffle wiper with smooth feeding edge",cocoa)
    m=Mesh()
    P=((77.11,0.),(77.11,.54),(77.52,1.06),(78.68,1.17),(104.09,1.27),
       (125.01,1.30),(126.03,2.48),(126.52,3.44),(128.67,3.41),(129.30,2.81),(129.48,0.))
    m.add([circle(r,z,104,x=25.05,y=18.72) for z,r in P])
    m.put("Probe | separate immersed static sensing pin with dry shoulder",steel)
def local(u,v,n):
    return (u,-109.9+.365*v-.931*n,73.00+.931*v+.365*n)

def layer(x,v,w,h,n,p=.66,freq=0.):
    return [local(x+u*(1.+freq*math.cos(29*t)),v+a*(1.+freq*math.cos(29*t)),n)
            for t in (j*math.tau/132 for j in range(132)) for u,a in (soft(t,w,h,p),)] if w else [local(x,v,n)]

def slider(m,x,y,w,h,a,b,p=.74):
    m.add([layer(x,y,r,s,n,p) for n,r,s in
           ((a,w-.33,h-.20),(a+.22,w,h),(b-.19,w,h),(b,w-.26,h-.18))])

def control(wood,cocoa,glass,lit):
    m=Mesh()
    P=((-1.12,64.84,15.94,.0,5.1),(0.09,66.59,17.31,.0,5.10),
       (2.72,66.43,17.23,0.,5.1),(4.91,65.21,16.83,0.,5.02),
       (5.59,63.81,16.19,0.,4.88),(5.60,23.85,12.47,-22.17,.65),
       (5.14,23.19,11.94,-22.17,.65),(4.31,22.93,11.72,-22.17,.65),
       (-.04,22.78,11.67,-22.17,.65),(-.92,23.58,12.29,-22.17,.63))
    Q=[layer(x,0.,w,h,a,.67 if p>1 else p) for a,w,h,x,p in P]
    m.add(Q,close=True)
    m.put("Fascia | moulded sloped dark surround with true recessed window",cocoa)
    m=Mesh()
    slider(m,-22.17,0.,22.94,11.73,2.95,4.80,.66)
    m.put("Screen | fitted dark glass readout panel",glass)
    m=Mesh()
    # Drawn from original bar shapes, safe U/V axis order when inspected.
    bits={"a":(0.,7.03,2.55,.65),"g":(0.,0.,2.55,.66),"d":(0.,-7.03,2.55,.65),
          "f":(-3.0,3.46,.63,2.72),"b":(3.0,3.46,.63,2.72),"e":(-3.0,-3.46,.63,2.72),"c":(3.0,-3.46,.63,2.72)}
    for u,pos in ((-36.48,"abgcd"),(-26.80,"bc"),(-13.10,"afgcd")):
        for j in pos:
            x,y,r,s=bits[j]
            slider(m,u+x,y-.43,r,s,4.819,5.44,.845)
    slider(m,-19.43,-7.07,.81,.80,4.82,5.46,.77)
    for x,y,w,h in ((-4.03,4.54,1.24,.53),(-4.03,7.89,1.24,.50),(-5.71,6.20,.51,1.10),
                    (-2.31,6.20,.51,1.10),(.11,3.15,1.55,.50),(.11,-3.55,1.55,.53),
                    (-1.88,-.18,.50,2.55)):
        slider(m,x,y,w,h,4.82,5.42,.835)
    m.put("Glyphs | static readable 31.5 degrees Celsius demo",lit)
    m=Mesh()
    Q=[]
    for n,r,f in ((4.73,0.,0.),(4.73,11.40,0.),(5.28,12.26,0.),(6.35,12.81,.018),
                  (7.61,13.03,.035),(12.13,13.20,.040),(15.71,12.51,.032),
                  (17.03,11.43,.018),(17.65,9.72,.010),(17.94,6.03,0.),(18.03,0.,0.)):
        Q.append(layer(40.15,.19,r,r,n,1.,f))
    m.add(Q)
    m.put("Dial | cherry knurled rotary temperature control",wood,
          lambda _,x,y,z,p,me:(.51+x*5.35+z*3.69,.45+y*4.42+z*4.52))

def product(root,out):
    steel,wood,enamel,sage,cocoa,glass,lit=pbr(root,out)
    chassis(enamel,cocoa);metalwork(steel,cocoa);divider(sage);bridge(sage,steel,cocoa);control(wood,cocoa,glass,lit)
def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    ignore=out.parent/".gitignore"
    if not ignore.exists():
        write_new(ignore,"*\n")
    check(ignore.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    product(root,out)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_morph=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H178 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and cherry controls")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        animated=[o for o in doc["nodes"] if o["name"].split(" ")[1]=="Bowl"]
        check(len(animated)==1 and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB retains the independent bowl service turn")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual turned metal and walnut microtexture inputs")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    return sc

def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        bm.normal_update()
        check(all(e.is_manifold for e in bm.edges),ob.name+" must be manifold")
        check(all(f.calc_area()>1.e-13 for f in bm.faces),ob.name+" degeneracy")
        check(bm.calc_volume(signed=True)>0 and bool(ob.data.uv_layers),ob.name+" positive closed UV solid")
        unseen=set(bm.verts)
        chunks=[]
        while unseen:
            seed=unseen.pop()
            todo=[seed]
            size=0
            while todo:
                v=todo.pop()
                size+=1
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in unseen:
                        unseen.remove(w)
                        todo.append(w)
            chunks.append(size)
        coords=[v.co for v in bm.verts]
        stats=dict(faces=len(bm.faces),uv_seam_edges_before_weld=raw,bodies=len(chunks),
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),euler=len(bm.verts)-len(bm.edges)+len(bm.faces),
                   lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        return BVHTree.FromBMesh(bm),stats
    finally:
        bm.free()

def part(sc,role):
    hits=[ob for ob in sc.objects if ob.name.startswith(ASSET+" "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None
def points(o):
    return [tuple(1000.*x for x in (o.matrix_world@v.co)) for v in o.data.vertices]

def bowl_turn(o):
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Editable bowl service turn in both formats")
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-6,"Parked bowl default")
    c,s=math.cos(TURN),math.sin(TURN)
    for q,w in zip(a.data,b.data):
        x,y,z=[1000.*v for v in (o.matrix_world@q.co)]
        a1,b1,c1=[1000.*v for v in (o.matrix_world@w.co)]
        v=(x*c-(y-CY)*s,CY+x*s+(y-CY)*c,z)
        check(max(abs(i-j) for i,j in zip(v,(a1,b1,c1)))<.009,"Bowl turn actually follows coaxial bearing seat")
    return len(a.data)

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Feet":4,"Bridge":2,"Glyphs":20}.get(k,1)
        e={"Seat":0,"Baffle":2-2*len(witnesses()),"Fascia":0}.get(k,2*n)
        check(s["euler"]==e and s["bodies"]==n,
              f"{k}: actual separate closed components {s['euler']} {s['bodies']}")
    C,B,Q,F,S,P,U=[D[k][0] for k in ("Case","Bowl","Seat","Baffle","Scraper","Probe","Fascia")]
    down,up=(0,0,-1),(0,0,1)
    lift=[]
    for z in (65.31,72.94,81.46,88.43,91.94,97.87,103.91,107.59):
        for a in (.24,1.91,2.63,4.33,5.36):
            u,v=math.cos(a),math.sin(a)
            case=hit(C,0.,CY,z,(u,v,0.))
            rb=105.0-hit(B,105.*u,CY+105.*v,z,(-u,-v,0.))
            check(case-rb>.61,"Lift-out bowl actually fits the full circumference of the housing")
            lift.append(case-rb)
    seat=62.-hit(Q,54.83,CY+.22,62.,down)
    pan=54.0+hit(B,54.83,CY+.22,54.0,up)
    check(.05<pan-seat<.23,"The bowl actually sits over the annular drive seat")
    bore=130.0-hit(B,.05,CY+.06,130.0,down)
    cap=0.
    for z in (63.54+(j+.5)*32.43/62 for j in range(62)):
        r=hit(B,.04,CY+.05,z,(1,0,0))
        cap+=math.pi*r*r*32.43/62/1000.
    check(550.<cap<665. and abs(bore-62.96)<.023,"Actual tempered chocolate chamber and open interior")
    holes=[]
    for i,j in witnesses():
        zz=.5*(ZROW[j]+ZROW[j+1]);uu=.5*(XROW[i]+XROW[i+1])*blend_width(zz)
        check(clear(F,(uu,YS-6.,zz),(0,1,0),12.),"Each exchange port crosses the fixed divider")
        x=hit(F,uu,YS,zz,(1,0,0));y=hit(F,uu,YS,zz,(0,0,1))
        check(3.25<x<3.50 and 3.27<y<3.51,"Perforations have actual flow clearance")
        holes.append((x,y))
    clearances=[]
    for key in ("Scraper","Baffle","Probe"):
        for x,y,z in points(part(sc,key))[::15]:
            if z<114.3:
                bore_at=hit(B,0.,CY,z,(0,1,0))
                d=bore_at-math.hypot(x,y-CY)
                check(d>2.89,"Fixed baffle, rounded wiper and probe all clear axially turned bowl")
                clearances.append(d)
    check(min(clearances)<11.0,"Wiper approaches bowl rather than floating far away from the chocolate")
    apex=D["Probe"][1]["lo_mm"][2]
    check(77.105<apex<77.115 and D["Probe"][1]["hi_mm"][2]>126.,"Distinct internal sensing tip lies below the nominal surface")
    xyz=local(-22.17,.11,-3.0)
    check(clear(U,xyz,(0,-.931,.365),10.),"The LCD has a true opening rather than a flat painted panel")
    state=bowl_turn(part(sc,"Bowl"))
    return dict(observed_bowl_cavity_ml=round(cap,4),bowl_floor_mm=round(bore,5),
                annular_seat_positive_clearance_mm=round(pan-seat,5),
                min_case_to_bowl_radial_clearance_mm=round(min(lift),5),flow_ports=len(holes),
                true_port_diameter_width_mm=[round(min(x for x,y in holes)*2,5),round(max(x for x,y in holes)*2,5)],
                min_stationary_parts_clear_of_turn_mm=round(min(clearances),5),
                probe_tip_floor_clearance_mm=round(apex-bore,5),
                displayed_visual_temperature_c=31.5,actual_turn_degrees=36.,
                editable_bowl_morph_vertices=state,parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.004,-.001,.064),(.210,-.318,.265),.373),
    "detail":((.095,-.019,.062),(.115,-.316,.256),.573),
    "control":((.000,-.096,.074),(.061,-.191,.082),.166),
    "use":((.028,-.016,.061),(.195,-.294,.267),.438),
}

def stage_pose(sc,view):
    if view=="detail":
        o=part(sc,"Bowl");o.matrix_world=Matrix.Translation((.230,-.034,-.05949))@o.matrix_world
        for k in ("Baffle","Scraper","Probe"):
            o=part(sc,k);o.matrix_world=Matrix.Translation((0.,.077,.043))@o.matrix_world
    elif view=="use":
        part(sc,"Bowl").data.shape_keys.key_blocks[1].value=1.
        presentation()

def liquid(mat):
    m=Mesh()
    P=((63.80,0.),(64.02,51.10),(65.28,58.51),(68.14,67.14),(72.31,72.45),(83.11,78.81),
       (88.75,80.21),(91.01,81.49),(91.81,81.99),(92.25,81.94),(91.07,79.27),
       (90.76,72.17),(90.94,62.17),(91.14,49.72),(90.97,37.21),(90.86,22.07),(90.82,0.))
    rows=[]
    for z,r in P:
        ra=[]
        if r:
            for t in (i*math.tau/220 for i in range(220)):
                w=min(1.,max(0.,(z-83.)/8.3))
                k=w*(1.04*math.cos(3*t-.12*r*.43)+.51*math.sin(7*t+r*.16)+.23*math.cos(17*t-.23*r))
                rr=r+w*.21*math.sin(9*t)
                ra.append((rr*math.cos(t),CY+rr*math.sin(t),z+k))
        else:ra=[(0.,CY,z)]
        rows.append(ra)
    m.add(rows)
    m.put("TMP flowing dark couverture in actual work bowl",mat)

def chocolate_table(mat,brd):
    m=Mesh()
    F=[]
    for z,r in ((.10,0.),(.10,.972),(.63,.982),(2.36,1.),(4.4,.998),(5.21,.985),(5.38,0.)):
        F.append([(176.+x,-65.+y,z) for t in (i*math.tau/144 for i in range(144))
                  for x,y in (soft(t,48.9*r,44.8*r,.59),)] if r else [(176.,-65.,z)])
    m.add(F);m.put("TMP small cocoa tasting board",brd)
    m=Mesh()
    for j,(x,y,z,w,h) in enumerate(((170.,-72.,5.39,10.87,10.96),(193.,-75.,5.39,9.32,9.85),
                                   (163.,-51.,5.39,10.49,9.96),(187.,-52.,5.39,9.91,11.58),
                                   (-20.,56.,91.22,8.94,10.4),(2.,59.,91.65,7.91,7.91),
                                   (22.,56.5,91.47,8.84,9.61),(34.,68.,91.46,9.13,8.92))):
        A=[]
        beta=.19*j+.42
        for q,r in ((0.,0.),(0.,.82),(.30,1.),(5.75,.989),(6.91,.87),(7.55,.71),(7.71,0.)):
            A.append([(x+c*math.cos(beta)-d*math.sin(beta),y+c*math.sin(beta)+d*math.cos(beta),z+q)
                      for t in (i*math.tau/104 for i in range(104)) for c,d in (soft(t,w*r,h*r,.31),)]
                     if r else [(x,y,z+q)])
        m.add(A)
    m.put("TMP chocolate tasting squares and seed pieces",mat)

def presentation():
    l=plain("TMP deeply reflective molten cocoa",(.124,.043,.021),.266)
    squares=plain("TMP cocoa squares with fine low sheen",(.142,.052,.028),.55)
    b=plain("TMP warm oak tasting board",(.247,.136,.067),.699)
    sh=l.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.18
    sh.inputs["Coat Roughness"].default_value=.20
    liquid(l);chocolate_table(squares,b)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h178-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H178 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark tan concrete counter",(.078,.062,.051),.81))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.241,-.310,.354),43.7,.251,.218,(1,.940,.865)),
        ((.221,.204,.329),25.1,.198,.173,(.913,.950,1)),
        ((.171,-.214,.185),7.9,.123,.178,(1,.955,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.008,-.017,.062))-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    camera.rotation_euler=orient.to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.19
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h178-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H178 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","control","use"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()


# END H178 RECIPE
