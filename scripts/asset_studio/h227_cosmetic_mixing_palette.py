"""H227 Drift: original hand-held cosmetic mixing tile and two-ended spatula.
Functional refs only; no vendor art, shape, or branding carried over:
https://www.mehron.com/stainless-steel-artist-mixing-palette-with-spatula/
https://www.kryolan.com.au/mixing-palette-and-spatula.html
A blank glazed work surface with two shallow reservoirs, thumb aperture and tool saddles.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np
ASSET="H227";STEM="h227-drift-cosmetic-mixing-kit";M=.001
XL=(-64.,-25.,8.,36.,64.)
YL=(-41.,0.,41.)
TH=(-44.,-17.2)
SM=(21.85,19.6)
BG=(48.10,15.18)
TC=34.50
N=112

def vol(v,f):
    zz=0.
    for n in sorted(set(map(len,f))):
        a=np.asarray([p for p in f if len(p)==n])
        for j in range(1,n-1):zz+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(zz/6.)

def data(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    if vol(v,f)<0:f=[a[::-1] for a in f]
    return v,f

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def ellipse(c,a,x,y,z):
    return stack(c[0]+x*np.cos(a),c[1]+y*np.sin(a),z+np.zeros_like(a))

def join(vs,weld=False):
    v=[];f=[];ix={}
    for p,ff in vs:
        ids=[]
        for q in p:
            k=tuple(np.round(q,7))
            if not weld or k not in ix:ix[k]=len(v);v.append(q)
            ids.append(ix[k])
        f.extend(tuple(ids[i] for i in a) for a in ff)
    return data(v,f)

def loft(L,loop=False):
    n=len(L[0]);v=np.concatenate(L);f=[]
    for i in range(len(L) if loop else len(L)-1):
        k=(i+1)%len(L)
        for j in range(n):
            l=(j+1)%n
            f.append((i*n+j,i*n+l,k*n+l,k*n+j))
    if not loop:
        f.extend((tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))))
    return data(v,f)

def work_height(x,y):
    return 7.76+.12*np.asarray(x)/64.+.16*(np.asarray(y)/41.)**14

def xy_edge(x,y):
    u=abs(x)/64.;v=abs(y)/41.
    k=u**10*v**8
    a=x-np.sign(x)*7.25*k
    b=y-np.sign(y)*6.84*k
    return a,b

def board():
    A=np.arange(N)*math.tau/N+math.pi/4.
    d=np.maximum(abs(np.cos(A)),abs(np.sin(A)))
    u=np.cos(A)/d;v=np.sin(A)/d
    solids=[]
    for row in range(2):
        y0,y1=YL[row:row+2]
        for col in range(4):
            x0,x1=XL[col:col+2];CX=.5*(x0+x1);CY=.5*(y0+y1)
            x=CX+.5*(x1-x0)*u;y=CY+.5*(y1-y0)*v
            X,Y=xy_edge(x,y)
            filterx=np.clip((abs(x)-62.8)/1.2,0.,1.)
            filtery=np.clip((abs(y)-39.8)/1.2,0.,1.)
            def border(z,tap,top=False):
                h=work_height(X,Y) if top else np.full_like(X,z)
                return stack(X-np.sign(X)*tap*filterx,Y-np.sign(Y)*tap*filtery,h)
            O=border(0.,.99,True);B=border(.56,.82)
            if (row,col)==(0,0):
                P=[O,ellipse(TH,A,10.15,11.07,7.69),ellipse(TH,A,9.74,10.67,7.50),
                   ellipse(TH,A,9.52,10.40,7.11),ellipse(TH,A,9.43,10.31,6.63),
                   ellipse(TH,A,9.43,10.31,1.34),ellipse(TH,A,9.56,10.48,.92),
                   ellipse(TH,A,9.83,10.67,.63),ellipse(TH,A,10.10,10.98,.56),B]
                f=[]
                for j in range(len(P)-1):
                    for i in range(N):
                        k=(i+1)%N;f.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
                solids.append((np.concatenate(P),f))
            else:
                L=[O]
                if row==1 and col in (2,3):
                    c=SM if col==2 else BG;R=9.86 if col==2 else 11.57
                    mid=5.84 if col==2 else 5.28
                    for r in np.linspace(1.,.026,33):
                        t=ellipse(c,A,R*r,R*r*(.93 if col==2 else .948),0.)
                        top=work_height(t[:,0],t[:,1])
                        t[:,2]=mid+(top-mid)*(2*r**2-r**4)
                        L.append(t)
                    cap=np.array([[c[0],c[1],mid]])
                else:
                    cap=np.array([[CX,CY,work_height(CX,CY)]])
                V=np.concatenate(L+[cap,B,np.array([[CX,CY,.56]])]);f=[]
                for j in range(len(L)-1):
                    for k in range(N):
                        l=(k+1)%N
                        f.append((j*N+k,j*N+l,(j+1)*N+l,(j+1)*N+k))
                n=len(L)*N
                f.extend((n-N+i,n-N+(i+1)%N,n) for i in range(N))
                f.extend((n+1+i,n+1+N,n+1+(i+1)%N) for i in range(N))
                solids.append((V,f))
            for i in range(N):
                j=(i+1)%N
                if not any(abs(a[i]-p)<1.e-6 and abs(a[j]-p)<1.e-6
                           for a,p in ((x,-64.),(x,64.),(y,-41.),(y,41.))):
                    continue
                top=work_height(X,Y)
                z=[O,stack(X-.41*np.sign(X)*filterx,Y-.39*np.sign(Y)*filtery,top-.20),
                   stack(X,Y,top-.73),stack(X,Y,np.full_like(X,1.34)),border(.79,.36),B]
                turns=np.concatenate([q[[i,j]] for q in z])
                solids.append((turns,[(2*n+1,2*n,2*n+2,2*n+3) for n in range(len(z)-1)]))
    return join(solids,weld=True)

def spaddle():
    t=np.arange(56)*math.tau/56
    q=[]
    P=((-59.02,.74,10.87,11.24),(-58.90,1.34,10.77,11.28),(-58.56,2.12,10.69,11.36),
       (-57.93,2.91,10.62,11.42),(-56.89,3.62,10.59,11.46),(-55.17,4.22,10.55,11.46),
       (-47.43,4.47,10.51,11.50),(-41.20,4.31,10.50,11.51),(-35.05,3.62,10.49,11.55),
       (-31.32,2.99,10.45,11.56),(-27.68,2.14,10.43,11.61),(-23.0,1.66,10.37,11.69),
       (-17.2,1.65,10.28,11.72),(16.87,1.65,10.28,11.72),(23.89,1.59,10.38,11.64),
       (30.1,1.38,10.49,11.42),(34.91,1.85,10.63,11.41),(41.17,2.56,10.75,11.46),
       (49.28,2.70,10.83,11.63),(54.91,2.32,11.00,11.71),(56.19,1.61,11.11,11.69),
       (56.77,.77,11.25,11.62))
    for x,w,l,h in P:
        a=np.cos(t);b=np.sin(t)
        y=TC+w*np.sign(a)*abs(a)**.71;z=(l+h)*.5+(h-l)*.5*np.sign(b)*abs(b)**.76
        q.append(stack(np.full(len(t),x),y,z))
    return loft(q)

def grip():
    t=np.arange(56)*math.tau/56
    q=[]
    P=((-25.12,1.91,10.27,11.75),(-24.87,2.30,10.13,11.92),
       (-24.20,2.52,9.98,12.05),(-23.25,2.60,9.92,12.09),(-22.3,2.58,9.92,12.11),
       (-19.03,2.58,9.92,12.11),(-12.88,2.60,9.92,12.15),
       (0.0,2.67,9.92,12.20),(12.88,2.60,9.92,12.15),(19.03,2.58,9.92,12.11),
       (22.3,2.58,9.92,12.11),(23.25,2.60,9.92,12.09),(24.20,2.52,9.98,12.05),
       (24.87,2.30,10.13,11.92),(25.12,1.91,10.27,11.75))
    for x,w,l,h in P:
        a=np.cos(t);b=np.sin(t)
        y=TC+w*np.sign(a)*abs(a)**.66;z=(l+h)*.5+(h-l)*.5*np.sign(b)*abs(b)**.61
        q.append(stack(np.full(len(t),x),y,z))
    return loft(q)

def seat(C):
    poly=((-4.72,7.48),(4.72,7.48),(4.94,7.74),(4.99,8.03),(4.96,11.46),(4.83,11.77),
          (4.56,12.08),(3.62,12.08),(3.26,11.91),(3.17,11.65),(3.15,10.59),(3.05,10.31),
          (2.89,10.05),(2.61,9.87),(-2.61,9.87),(-2.89,10.05),(-3.05,10.31),
          (-3.15,10.59),(-3.17,11.65),(-3.26,11.91),(-3.62,12.08),(-4.56,12.08),
          (-4.83,11.77),(-4.96,11.46),(-4.99,8.03),(-4.94,7.74))
    A=np.asarray(poly)
    q=[]
    for x,w in ((C-3.44,.89),(C-3.06,.97),(C-2.69,1.),(C+2.69,1.),(C+3.06,.97),(C+3.44,.89)):
        q.append(stack(np.full(len(A),x),TC+A[:,0]*w,9.75+(A[:,1]-9.75)*(.96+.04*w)))
    return loft(q)

def feet():
    A=np.arange(64)*math.tau/64
    P=((4.40,3.06,.05),(4.77,3.37,.13),(4.94,3.50,.28),(4.88,3.44,.64),(4.67,3.26,.72))
    return join([loft([ellipse(c,A,*q) for q in P]) for c in ((-37,14.),(43,19.4),(30,-26.))])

def design():
    return [("01 / Glazed two-well blending tile with real thumb aperture","glaze",board()),
            ("02 / Double-ended stainless mixing spatula","steel",spaddle()),
            ("03 / Soft terracotta spatula grip","grip",grip()),
            ("04 / Open support saddle left","support",seat(-20.43)),
            ("04 / Open support saddle right","support",seat(20.43)),
            ("05 / Three low non-marking feet","feet",feet())]

MATS={
 "glaze":("01 Warm alabaster oval-glazed tile",(.538,.389,.267),.39,.03),
 "steel":("02 Satin brushed tool steel",(.506,.489,.451),.28,.86),
 "grip":("03 Smoked terracotta ergonomic grip",(.227,.082,.047),.66,.0),
 "support":("04 Cocoa silicone saddle",(.176,.065,.042),.72,.0),
 "feet":("05 Pale non-marking underside feet",(.259,.179,.129),.82,.0),
}

def mat(n,c,r,m):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    b=a.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*c,1.)
    b.inputs["Metallic"].default_value=m;b.inputs["Roughness"].default_value=r
    if n.startswith("01"):
        b.inputs["Coat Weight"].default_value=.18
        b.inputs["Coat Roughness"].default_value=.44
    return a

def obj(n,d,m):
    v,f=d;p=bpy.data.meshes.new(n);p.from_pydata((v*M).tolist(),[],f);p.update()
    p.materials.append(m);uv=p.uv_layers.new(name="Portable UV")
    a=stack((v[:,0]+65)/130.,(v[:,1]+42)/84.)
    ids=np.empty(len(p.loops),dtype=np.int32);p.loops.foreach_get("vertex_index",ids)
    uv.data.foreach_set("uv",np.ascontiguousarray(a[ids],dtype=np.float32).ravel())
    p.polygons.foreach_set("use_smooth",np.ones(len(p.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,p);bpy.context.scene.collection.objects.link(o);return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=empty();s["asset_id"]=ASSET
    s["pose"]="Empty mixing kit on actual soft feet; separate two-ended spatula rests in its double cradle."
    m={k:mat(*a) for k,a in MATS.items()}
    for n,k,p in design():obj(n,p,m[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H227 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    keys={};ix=[]
    for q in v:
        a=tuple(np.round(q,4))
        if a not in keys:keys[a]=len(keys)
        ix.append(keys[a])
    e=Counter()
    for a in f:
        a=[ix[j] for j in a]
        for i,j in zip(a,a[1:]+a[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(x!=2 for x in e.values())

def audit(out,mode):
    s=load(out,mode);meshes=[x for x in s.objects if x.type=="MESH"]
    assert len(s.objects)==len(meshes)==6
    q={}
    for o in meshes:
        v=np.array([tuple(o.matrix_world@x.co) for x in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers and o.data.materials
        w=topology(v,f);z=vol(v,f);assert w==0 and z>0,(o.name,w,z)
        q[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def get(prefix):
        v=[n for k,n in q.items() if k.startswith(prefix)]
        assert len(v)==1,(prefix,len(v))
        return v[0]
    def ray(o,p,d,L=200.):
        v,_,_,w=o[1].ray_cast(p,d,L)
        return None if v is None else (tuple(float(t) for t in v),float(w))
    tile=get("01 /");blade=get("02 /");gr=get("03 /")
    h=[]
    for a in (np.arange(61)+.231)*math.tau/61:
        c,k=math.cos(a),math.sin(a)
        assert ray(tile,(TH[0]+9.17*c,TH[1]+10.05*k,-1.),(0.,0.,1.)) is None
        edge=ray(tile,(TH[0]+10.76*c,TH[1]+11.69*k,-1.),(0.,0.,1.))
        d=ray(tile,(TH[0],TH[1],4.27),(c,k,0.))
        assert edge and d
        h.append(d[1]*2)
    assert 18.78<min(h)<19.1 and 20.46<max(h)<20.73,(min(h),max(h))
    well=[]
    for c,expected,rear in ((SM,5.84,(22.,32.2)),(BG,5.28,(48.1,29.3))):
        floor=ray(tile,(c[0],c[1],15),(0,0,-1))
        base=ray(tile,(c[0],c[1],-1.),(0,0,1))
        rim=ray(tile,(rear[0],rear[1],15),(0,0,-1))
        assert floor and base and rim and abs(floor[0][2]-expected)<.047
        assert abs(base[0][2]-.56)<.024
        well.append(rim[0][2]-floor[0][2])
    assert 1.90<well[0]<2.18 and 2.50<well[1]<2.86,well
    mid_surface=[ray(tile,(x,y,15),(0,0,-1))[0][2] for x,y in ((-12,-18),(4,-5),(19,-13),(45,-17),(36,-26))]
    assert max(mid_surface)-min(mid_surface)<.19
    rest=[];center_side=[];slip=[]
    for side,c in (("left",-20.43),("right",20.43)):
        o=get("04 / Open support saddle "+side)
        for x in (c-1.7,c,c+1.66):
            tr=ray(o,(x,TC,19),(0,0,-1));under=ray(gr,(x,TC,7.8),(0,0,1))
            assert tr and under
            g=under[0][2]-tr[0][2]
            assert .033<g<.086,(x,tr,under);rest.append(g)
            for direction in (-1,1):
                wall=ray(o,(x,TC,11.1),(0,direction,0.))
                stick=ray(gr,(x,TC+direction*3.,11.1),(0,-direction,0.))
                assert wall and stick
                center_side.append(abs(wall[0][1]-TC)-abs(stick[0][1]-TC))
    assert min(center_side)>.52,center_side
    for v in np.linspace(-.20,.20,25):
        slip.append(min(center_side)-abs(float(v)))
    assert min(slip)>.31,min(slip)
    # End width differential is measured in loaded geometry above the paddle shank.
    end_w=[]
    for x in (-47.1,49.0):
        p=[ray(blade,(x,TC,10.98),(0,d,0)) for d in (-1,1)]
        assert all(p),p
        end_w.append(p[0][1]+p[1][1])
    assert end_w[0]-end_w[1]>3.33,end_w
    spans=np.ptp(np.concatenate([p[0] for p in q.values()]),axis=0)
    assert 127.8<spans[0]<128.1 and 81.8<spans[1]<82.15 and 12.0<spans[2]<12.3,spans
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,meshes=len(meshes),kit_mm=spans.tolist(),
           real_hand_hole_diameter_mm=[min(h),max(h)],through_opening_samples=61,
           blind_reservoir_depths_mm=well,level_surface_variation_mm=max(mid_surface)-min(mid_surface),
           spatula_rest_under_gap_mm=[min(rest),max(rest)],rest_rock_pose_count=len(slip),
           min_guide_gap_after_lateral_mm=min(slip),spatula_outer_end_widths_mm=end_w,
           note="Empty artist mixing surface and its detachable tool, no pressed colours or permanent cream swatches.")
    text=json.dumps(r,indent=2,allow_nan=False);path=out/f"audit-{mode}.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as f:f.write(text+"\n")
    print("H227 AUDIT PASS",text,flush=True)

def smear(T,rx,ry,a,peak,name,material):
    # Thin irregular isolated cosmetic sample for the optional staged photo.
    p=[]
    t=np.arange(128)*math.tau/128
    for f in (1.0,.94,.83,.67,.48,.25,.05):
        r=f*(1.+.117*np.cos(2*t-.4)+.059*np.sin(5*t+.3))
        x=rx*r*np.cos(t);y=ry*r*np.sin(t)*(1+.16*np.cos(t))
        X=T[0]+x*math.cos(a)-y*math.sin(a)
        Y=T[1]+x*math.sin(a)+y*math.cos(a)
        z=work_height(X,Y)+.026+peak*(1.-f*f)**1.6*(1+.20*np.sin(t)*f)
        p.append(stack(X,Y,z))
    p.insert(0,p[0]-np.array((0.,0.,.061)))
    o=obj(name,loft(p),material)
    return o

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    p=out/f"{mode}-{view}-{size}.png"
    if p.exists():raise FileExistsError(p)
    s=load(out,mode)
    if view=="use":
        delta=Matrix.Translation((-.001,-.067,-.00211))
        for o in s.objects:
            if o.name.startswith(("02 /","03 /")):o.matrix_world=delta@o.matrix_world
        smear((-5.,-13.1),10.3,5.63,.24,1.02,"Studio only / warm biscuit cream swatch",
              mat("Studio only / neutral warm cream",(.509,.271,.158),.65,0.))
        smear((24.6,-12.9),8.04,4.88,-.22,1.18,"Studio only / deeper clay cream swatch",
              mat("Studio only / deep terracotta swatch",(.303,.102,.060),.66,0.))
        smear((12.9,-18.89),7.13,3.34,.37,.612,"Studio only / blended middle swatch",
              mat("Studio only / medium bisque swatch",(.414,.185,.106),.67,0.))
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0.,0.,.000015))
    bg=mat("Studio only / smoked moss charcoal",(.028,.029,.024),.94,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    f=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1970;b.inputs["Strength"].default_value=.14;b.inputs["Distance"].default_value=.00009
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,q,e,a,d,col in (
        ("Softened side window carving the reservoirs",(-.139,-.111,.156),13.4,.072,.169,(1.,.923,.842)),
        ("Narrow brushed-metal return",(.092,.136,.138),11.6,.133,.059,(.906,.950,1.)),
        ("Low quiet warm fill",(.100,-.133,.112),5.3,.083,.129,(1.,.956,.909)),
    ):
        b=bpy.data.lights.new(name,"AREA");b.shape="RECTANGLE";b.energy=e;b.size=a;b.size_y=d;b.color=col
        o=bpy.data.objects.new(name,b);s.collection.objects.link(o);o.location=q;aim(o,(.0,.002,.008))
    w=bpy.data.worlds.new("Studio only / controlled warm loft")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.437,.426,.456,1.);b.inputs["Strength"].default_value=.118
    d=bpy.data.cameras.new("Blend kit record");o=bpy.data.objects.new("Blend kit record",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.00045;d.clip_end=4.
    if view=="hero":
        o.location=(.077,-.120,.235);aim(o,(0.,.0,.006));d.ortho_scale=.165
    elif view=="use":
        o.location=(.067,-.101,.221);aim(o,(0.,.0,.006));d.ortho_scale=.163
    else:
        o.location=(.063,-.134,.145);aim(o,(.009,.004,.008));d.ortho_scale=.154
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.47
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(p);bpy.ops.render.render(write_still=True)
    print("H227 RENDER COMPLETE",p,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file()
    d=a.project.resolve()/"assets"/"Studio"/ASSET/a.rev
    if a.task=="build":
        assert not a.mode and not a.view;build(d)
    elif a.task=="audit":
        assert a.mode and not a.view;audit(d,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(d,a.mode,a.view,a.size,a.samples)
