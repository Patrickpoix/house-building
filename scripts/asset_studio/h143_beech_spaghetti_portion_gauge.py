"""H143 - "Sunday Measure": an original dry-spaghetti portion gauge.
Four real fitted throats with area ratios 1:2:3:4, waxed beech hand board,
satin honey-bronze fitting rings and raised cream service numerals.
Temporary dry strands and ceramic support only in use photography.
Official references for the general four-hole portion measuring function:
https://www.procook.co.uk/product/procook-spaghetti-measurer-stainless-steel
https://eu.lifetimebrandseurope.com/masterclass-stainless-steel-spaghetti-measurer/
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
"""
import argparse
import json
import math
from pathlib import Path
import re
import random
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H143"
XLO=-107.8
XHI=111.6
YHOLE=3.4
DIA1=26.6
C=( (-80.0,DIA1*.5),(-40.0,DIA1*.5*math.sqrt(2)),(9.0,DIA1*.5*math.sqrt(3)),(66.0,DIA1) )
CUTS=(XLO,-62.6,-17.5,35.7,XHI)
ROLES=("Core","Collars","Numerals")
MATS=("H143 oiled smoked beech","H143 satin honey bronze","H143 contrasting cream ceramic numerals")
BODY_COUNT={"Collars":4,"Numerals":4}
E={"Core":-6,"Collars":0,"Numerals":8}
RAISED=(
    ((.66,-1.),(.66,-.71),(.26,-.71),(.26,1.),(-.06,1.),(-.62,.64),(-.47,.36),(-.10,.59),(-.10,-.71),(-.49,-.71),(-.49,-1.)),
    ((-.67,.51),(-.61,.78),(-.35,.98),(.18,1.),(.47,.85),(.64,.58),(.58,.29),(.32,-.07),(-.29,-.70),(.64,-.70),(.64,-1.),(-.67,-1.),(-.67,-.71),(.02,.07),(.26,.33),(.29,.54),(.20,.67),(-.04,.71),(-.23,.65),(-.31,.51)),
    ((-.57,.70),(-.33,.93),(.08,1.),(.40,.88),(.60,.64),(.59,.35),(.46,.12),(.27,.01),(.49,-.07),(.66,-.30),(.66,-.60),(.48,-.86),(.11,-.99),(-.28,-.98),(-.62,-.80),(-.48,-.55),(-.22,-.67),(.06,-.69),(.27,-.58),(.31,-.39),(.22,-.23),(.02,-.18),(-.26,-.18),(-.26,.10),(0.,.10),(.17,.19),(.24,.34),(.23,.49),(.08,.64),(-.15,.68),(-.38,.53)),
    ((-.75,-.20),(-.13,.98),(.21,.98),(-.38,-.17),(.19,-.17),(.19,.51),(.51,.51),(.51,-.17),(.71,-.17),(.71,-.47),(.51,-.47),(.51,-1.),(.19,-1.),(.19,-.47),(-.75,-.47)),
)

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
    x,y=u[None,:],u[:,None]
    t=math.tau
    a=.45*np.sin(t*(2.75*x+11.1*y))+.34*np.cos(t*(4.13*x+25*y))
    flow=.53*np.sin(t*(2.6*x+53*y+.423*a))+.29*np.cos(t*(7*x+68*y-.11*a))
    fine=.49*np.sin(t*(2.5*x+169*y+.37*flow))+.25*np.cos(t*(9.93*x+271*y))
    pore=(.5+.5*np.sin(t*(2.37*x+227*y+.384*flow)))**13
    beech=material(out,MATS[0],np.array((.287,.126,.058),dtype=np.float32)*
                   (1+(.15*a+.164*flow+.081*fine-.191*pore)[...,None]),
                   .468+.052*flow+.046*pore,.013*(.42*flow+.23*fine-.29*pore),78.)
    beech.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.136
    swirl=.61*np.cos(t*(4.32*x+401*y+.11*a))+.27*np.sin(t*(2.7*x+603*y))
    bronze=material(out,MATS[1],np.array((.457,.289,.137),dtype=np.float32)*
                    (1+(.061*a+.039*swirl)[...,None]),.381+.036*swirl+.02*a,
                    .0027*(.41*swirl+.19*a),38.)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    porcelain=plain(MATS[2],(.690,.558,.360),.54)
    return beech,bronze,porcelain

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
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Smoked beech, bronze and service marks")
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









def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sides(x):
    v=(2*x-XLO-XHI)/(XHI-XLO)
    width=math.sqrt(max(0.,1.-v**8))*(33.3+6.60*v)
    y0=-.85+.79*v+.39*math.sin(2.1*v)
    return y0-width,y0+width

def xs(i):
    a,b=CUTS[i:i+2]
    return [a if j==0 else b if j==88 else a+(b-a)*(.5-.5*math.cos(math.pi*j/88))
            for j in range(89)]

def lip(x,y,s):
    c=.5*(XLO+XHI)
    return c+(x-c)*(1.-s/(.5*(XHI-XLO))),y*(1.-s/37.)

def wood(m):
    M=Mesh()
    cache={}
    def v(x,y,z,s):
        x,y=lip(x,y,s)
        q=(round(x,9),round(y,9),z)
        if q not in cache:
            cache[q]=M.loop([q])[0]
        return cache[q]
    def border(cut,z,s):
        return [v(x,y,z,s) for x,y in cut]
    for i,(cx,r) in enumerate(C):
        q=xs(i)
        xmin,xmax=q[0],q[-1]
        left_low,left_high=sides(xmin)
        right_low,right_high=sides(xmax)
        bottom=[(x,sides(x)[0]) for x in q]
        right=[(xmax,right_low+(right_high-right_low)*j/36.) for j in range(1,36)] if i<3 else []
        top=[(x,sides(x)[1]) for x in q[::-1]]
        left=[(xmin,left_low+(left_high-left_low)*j/36.) for j in range(35,0,-1)] if i else []
        perimeter=list(dict.fromkeys(bottom+right+top+left))
        top_ids=border(perimeter,6.80,.70)
        under_ids=border(perimeter,0.,.70)
        opening=[]
        for d,z in ((2.03,6.80),(1.70,6.53),(1.54,6.15),(1.54,.63),(1.68,.22),(1.88,0.)):
            hole=[]
            for x,y in perimeter:
                xx,yy=lip(x,y,.70)
                p,q=xx-cx,yy-YHOLE
                f=(r+d)/math.hypot(p,q)
                hole.append((cx+p*f,YHOLE+q*f,z))
            opening.append(M.loop(hole))
        M.join(top_ids,opening[0])
        for a,b in zip(opening,opening[1:]):
            M.join(a,b)
        M.join(opening[-1],under_ids)
    xv=[x for i in range(4) for x in (xs(i) if not i else xs(i)[1:])]
    bottom=[(x,sides(x)[0]) for x in xv]
    top=[(x,sides(x)[1]) for x in xv[::-1]]
    profile=list(dict.fromkeys(bottom+top))
    shell=[border(profile,z,s) for z,s in ((0.,.70),(.10,.38),(.33,.15),(.65,.03),(.98,0.),
            (5.87,0.),(6.20,.08),(6.56,.29),(6.72,.50),(6.80,.70))]
    for a,b in zip(shell,shell[1:]):
        M.join(a,b)
    def uv(index,x,y,z,p,mesh):
        return .5+x*4.19,.5+y*10.6+z*.61
    return M.put("Core | single walnut-dark beech board with four stepped bores",m,uv)

def collars(m):
    M=Mesh()
    n=192
    profile=((.18,6.91),(.31,7.12),(.55,7.22),(1.71,7.22),(1.94,7.17),(2.08,7.07),(2.13,6.89),
             (2.13,6.75),(2.08,6.62),(1.72,6.57),(1.52,6.42),(1.43,6.21),
             (1.43,.69),(1.37,.46),(1.16,.29),(.59,.29),(.27,.38),(.12,.57),(0.,.79),
             (0.,6.45),(.055,6.72))
    for x,r in C:
        M.add([[(x+(r+d)*math.cos(j*math.tau/n),YHOLE+(r+d)*math.sin(j*math.tau/n),z)
                for j in range(n)] for d,z in profile],close=True)
    def uv(index,x,y,z,p,mesh):
        rings=divmod(index,n)[0]
        k,j=divmod(index,n)
        if j==0 and any(mesh.loops[l].vertex_index%n==n-1 for l in p.loop_indices):
            j=n
        return j/n,.08+.84*(rings%len(profile))/(len(profile)-1)
    return M.put("Collars | four satin bronze measuring throats",m,uv)

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def cap_faces(poly):
    order=list(range(len(poly)))
    if sum(poly[x][0]*poly[y][1]-poly[y][0]*poly[x][1] for x,y in zip(order,order[1:]+order[:1]))<0.:
        order.reverse()
    faces=[]
    while len(order)>3:
        for i,b in enumerate(order):
            a=order[i-1]
            c=order[(i+1)%len(order)]
            if cross(poly[a],poly[b],poly[c])<=1.e-9:
                continue
            if any(min(cross(poly[l],poly[m],poly[j]) for l,m in ((a,b),(b,c),(c,a)))>=-1.e-10
                   for j in order if j not in (a,b,c)):
                continue
            faces.append((a,b,c))
            order.remove(b)
            break
        else:
            raise RuntimeError("Non-simple original service glyph")
    faces.append(tuple(order))
    return faces

def numerals(m):
    M=Mesh()
    for f,(x,r) in enumerate(C):
        poly=RAISED[f]
        count=len(poly)
        faces=cap_faces(poly)
        y=YHOLE-r-6.94
        coord=(1.68,2.46)
        L=[]
        for z,s in ((6.735,.98),(6.85,1.),(7.047,1.),(7.122,.969)):
            L.append(M.loop([(x+s*a*coord[0],y+s*b*coord[1],z) for a,b in poly]))
        # Use the forward boundary orientation of the ear-clipped cap.
        forward=sum(poly[k][0]*poly[(k+1)%count][1]-poly[(k+1)%count][0]*poly[k][1] for k in range(count))>0
        for a,b in zip(L,L[1:]):
            M.join(a,b) if forward else M.join(a[::-1],b[::-1])
        for face in faces:
            M.flat.add(len(M.f))
            M.f.append(tuple(L[0][k] for k in reversed(face)))
            M.flat.add(len(M.f))
            M.f.append(tuple(L[-1][k] for k in face))
    return M.put("Numerals | hand shaped raised cream serving glyphs one to four",m)

def product(root,out):
    beech,bronze,enamel=pbr(root,out)
    wood(beech)
    collars(bronze)
    numerals(enamel)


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
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H143 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed beech and bronze 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked beech and bronze PBR")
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




def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(219.38<dims[0]<219.43 and 70.<dims[1]<75.5 and 7.210<dims[2]<7.231 and abs(lo[2])<.009 and
          all(q["bodies"]==BODY_COUNT.get(k,1) and q["euler"]==E[k] for k,q in V.items()),
          f"Four-hole single beech gauge, inserts, readable labels {dims,lo,hi}")
    wood=T["Core"]; liner=T["Collars"]; glyph=T["Numerals"]
    widths=[]; areas=[]; clearance=[]; lip_hold=[]; marks=[]
    for j,(x,r) in enumerate(C):
        raw=[]
        for k in range(80):
            t=(k+.21)*math.tau/80
            dx,dy=polar(1.,t)
            v=(dx,dy,0)
            d=hit(liner,x,YHOLE,4.,v)
            f=hit(wood,x,YHOLE,3.62,v)
            g=d+.041+hit(liner,x+dx*(d+.041),YHOLE+dy*(d+.041),4.,v)
            throat=hit(wood,x,YHOLE,6.784,v)
            outer=hit(liner,x,YHOLE,6.784,v)
            flange=outer+.044+hit(liner,x+dx*(outer+.044),YHOLE+dy*(outer+.044),6.784,v)
            for R in (.0,r-.143):
                xx,yy=x+R*dx,YHOLE+R*dy
                check(clear(wood,(xx,yy,-1.),(0,0,1),10.) and clear(liner,(xx,yy,-1.),(0,0,1),10.),
                      "Every calibrated circular food passage is cut through both collar and wood")
            check(abs(r-d)<.021,"Ratiometric round inner throat")
            raw.append(d)
            clearance.append(f-g)
            lip_hold.append(flange-throat)
        widths.append(2.*sum(raw)/len(raw))
        areas.append(.5*math.sin(math.tau/len(raw))*sum(a*b for a,b in zip(raw,raw[1:]+raw[:1])))
        outline=RAISED[j]
        paths=cap_faces(outline)
        p=max(paths,key=lambda w:abs(cross(*(outline[t] for t in w))))
        cx=x+1.68*sum(outline[k][0] for k in p)/3
        cy=YHOLE-r-6.94+2.46*sum(outline[k][1] for k in p)/3
        on_g=8.5-hit(glyph,cx,cy,8.5,(0,0,-1))
        on_w=8.5-hit(wood,cx,cy,8.5,(0,0,-1))
        marks.append(on_g-on_w)
    ratio=[v/areas[0] for v in areas]
    check(max(abs(x-y) for x,y in zip(ratio,(1,2,3,4)))<.015 and .055<min(clearance) and
          max(clearance)<.139 and .094<min(lip_hold) and max(lip_hold)<.232 and
          all(.315<t<.326 for t in marks),
          f"True pastry-free bore ratio, fitted collar clearance and flanges, raised marks {ratio,min(clearance),max(clearance),min(lip_hold),max(lip_hold),marks}")
    bridges=[]
    for (x,r),(xx,rr) in zip(C,C[1:]):
        p=hit(wood,x,YHOLE,3.62,(1,0,0))
        q=hit(wood,xx,YHOLE,3.62,(-1,0,0))
        bridges.append(xx-x-p-q)
    check(3.9<min(bridges) and max(bridges)<5.51,"Continuous, independently measured wood webs between all openings")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(four_throats_mm=[round(d,4) for d in widths],scaled_open_area_ratios=[round(a,6) for a in ratio],
                           sampled_open_rays=640,measured_collar_radial_clearance_mm=[round(min(clearance),4),round(max(clearance),4)],
                           collar_flange_web_capture_mm=[round(min(lip_hold),4),round(max(lip_hold),4)],
                           beech_inter_bore_webs_mm=[round(t,4) for t in bridges],
                           actual_numeral_relief_mm=[round(t,4) for t in marks]),
                limitations="Geometric serving ratios, not guaranteed grams; dry pasta diameter, density and packing vary.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h143-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H143 QA",json.dumps(q),flush=True)
    return sc,q






def stage_bowl():
    blue=plain("Set mortar-blue clay support bowl | temporary",(.058,.105,.118),.47)
    blue.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.13
    Q=Mesh()
    profile=((0.,.04),(36.7,.04),(52.,.12),(56.9,.45),(61.38,1.67),(65.45,4.11),
             (68.18,8.42),(70.58,13.62),(73.5,20.90),(74.35,26.39),(74.28,27.48),(73.80,28.),
             (72.39,28.),(71.77,27.32),(71.32,25.91),(70.40,22.38),(69.08,18.43),
             (67.15,13.31),(65.23,9.23),(63.04,6.62),(60.30,5.41),(51.08,5.41),(34.73,5.41),(0.,5.41))
    Q.add([[(0.,0.,z)] if r==0. else [(r*math.cos(j*math.tau/192),r*math.sin(j*math.tau/192),z)
             for j in range(192)] for r,z in profile])
    Q.put("Set bowl supporting the measuring board | temporary",blue)

def noodle_centers():
    g=random.Random(14374)
    points=[]
    x0,r=C[1]
    spacing=1.936
    for j in range(-10,11):
        for i in range(-10,11):
            x=spacing*(i+.5*(j%2))+g.uniform(-.059,.059)
            y=spacing*j*math.sqrt(3)/2+g.uniform(-.059,.059)
            if math.hypot(x,y)>r-1.32:
                continue
            z=5.43
            rr=g.uniform(.724,.800)
            span=g.uniform(118.,140.)+2.9*math.sin(x*.184+y*.97)
            points.append((x0+x,YHOLE+y,z,rr,span,(i+j*2)%3))
    return points

def stage_pasta():
    M=[Mesh() for i in range(3)]
    specs=(("golden semolina",(.676,.386,.138)),("wheat amber",(.566,.301,.097)),("warm straw",(.794,.475,.177)))
    for x,y,z,r,length,index in noodle_centers():
        rings=[]
        for h,d in ((z,.88),(z+.19,1.),(z+length-.23,1.),(z+length,.915)):
            rings.append([(x+d*r*math.cos(j*math.tau/10),y+d*r*math.sin(j*math.tau/10),h)
                          for j in range(10)])
        M[index].add(rings)
    for j,(name,col) in enumerate(specs):
        m=plain("Set dry strand | "+name,col,.58)
        M[j].put("Set roughly sectioned realistic dry strand bundle "+str(j)+" | temporary",m)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        stage_bowl()
        stage_pasta()
        for k in ROLES:
            part(scene,k).location.z+=.028

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary damp warm taupe tabletop",(.141,.104,.088),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.158,-.163,.278),32,.331,.171,(1,.951,.895)),
        ((.125,.135,.215),22,.252,.131,(.905,.952,1)),
        ((.104,-.177,.097),5.1,.150,.082,(1,.944,.884))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.001,0.,.007),(.102,-.168,.277),.276),
        "detail": ((.045,-.011,.007),(.054,-.113,.117),.133),
        "use": ((-.006,.004,.067),(.132,-.252,.220),.330),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    if view=="hero":
        orient=orient @ Quaternion((0,0,1),math.radians(8.2))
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
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.08
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h143-render-",dir=out) as tmpdir:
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
    print("H143 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?",default="hero")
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





# END H143 RECIPE
