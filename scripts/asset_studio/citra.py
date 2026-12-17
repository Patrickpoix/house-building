"""Citra F01: original transverse half of a pink-fleshed pummelo, not a cultivar measurement."""
from pathlib import Path
from math import pi,sin,cos
import sys,bpy,numpy as np
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from worsted import plain
from citrus_section import polygon_cells,signedarea,rough_skin,pith,skin_of_sac,pigment_field
ASSET='Citra-F01';ROOT=PROJECT/'assets'/'Studio'/ASSET
H=66.8;G=13
def R(a):return 78.1+1.39*np.cos(2*a+.4)+1.07*np.sin(3*a-.64)+.51*np.cos(7*a+.69)+.23*np.sin(13*a)
def rindw(a):return 10.15+1.84*np.sin(2*a+.57)+.72*np.cos(5*a+.65)+.44*np.sin(8*a+.92)
def cut(x,y):return H+.011*x-.016*y
def axes():
    rng=np.random.default_rng(550);w=1+rng.uniform(-.146,.146,G);return -.112+np.r_[0.,2*pi*np.cumsum(w)/w.sum()]
def boundary(a,t):return a+.036*np.sin(pi*t)*np.sin(3*a+.66)+.013*np.sin(2*pi*t)*np.cos(7*a-.22)
def inner(a):return 5.05+1.02*np.sin(3*a+.47)+.77*np.cos(7*a-.61)
def loc(a,t):
    h=boundary(a,t);rad=(1-t)*inner(h)+t*(R(h)-rindw(h))
    return np.stack([rad*np.cos(h),rad*np.sin(h)],axis=-1)
def axial_z(x,y):
    a=np.arctan2(y,x);q=np.hypot(x,y)/inner(a)
    return cut(x,y)-4.15*(np.maximum(0.,1.-q*q))**1.21+.22*np.cos(5*a+.52)*np.maximum(0.,1.-q)*q
def strands(white):
    from orbifolia import sweep
    for i in range(8):
        a=(i+.37)*2*pi/8+.11*sin(2*i);b=a+.73+.27*sin(.91*i);r=inner(a)*.892;r2=inner(b)*.886
        p=np.array([r*cos(a),r*sin(a)]);q=np.array([r2*cos(b),r2*sin(b)]);ss=np.linspace(0,1,18)
        x=(1-ss)*p[0]+ss*q[0]+.37*np.sin(pi*ss)*cos(a+.9);y=(1-ss)*p[1]+ss*q[1]+.37*np.sin(pi*ss)*sin(a+.9)
        z=axial_z(x,y)+.51*np.sin(pi*ss)-.12;cent=np.c_[x,y,z];rings=[]
        for j,t in enumerate(ss):
            tangent=cent[min(j+1,len(ss)-1)]-cent[max(j-1,0)];tangent/=np.linalg.norm(tangent)
            side=np.cross(tangent,[0,0,1]);side/=np.linalg.norm(side);up=np.cross(tangent,side)
            ra=(.17+.052*sin(i*1.77))*(.69+.31*sin(pi*t));ang=np.arange(8)*2*pi/8
            rings.append((cent[j]+ra*(np.cos(ang)[:,None]*side+np.sin(ang)[:,None]*up))*.001)
        sweep('Axis pith strand %02d'%i,rings,white)
def build_shell(skin,white):
    n=416;a=np.arange(n)*2*pi/n;v=[];f=[];uv=[];m=[];rings=[]
    def record(r,z):
        x=r*np.cos(a);y=r*np.sin(a);ids=np.arange(len(v),len(v)+n);v.extend(np.c_[x,y,z]);rings.append(ids)
    q=np.linspace(.005,pi/2,100)
    for ang in q:
        rr=R(a)*np.sin(ang);z=H*(1.-np.cos(ang));tilt=(.011*rr*np.cos(a)-.016*rr*np.sin(a))*np.sin(ang)**2
        record(rr,np.maximum(0.,z-.19)+tilt)
    # Lip between yellow flavedo and spongy white pith, both located on the genuine cut plane.
    rim=R(a)-rindw(a);ax=inner(a)
    for rad,drop in [(R(a)-.96,0.),(R(a)-2.1,0.),(R(a)-.78*rindw(a),0.),(rim+.09,0.),
                (rim-.87,2.72),((rim+ax)*.5,2.82),(ax+1.04,2.72),(ax+.14,0.),
                (ax*.85,0.),(ax*.64,0.),(ax*.42,0.),(ax*.20,0.),(np.full(n,.40),0.)]:
        x=rad*np.cos(a);y=rad*np.sin(a);record(rad,axial_z(x,y)-drop)
    v=np.array(v)
    def add(ids,mat,baseuv=None):
        f.append(ids);m.append(mat)
        uv.extend(v[list(ids),:2]/90.+.5 if baseuv is None else baseuv)
    for j in range(len(rings)-1):
        for i in range(n):
            k=(i+1)%n;face=[rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]]
            mi=0 if j<=len(q)-1 else 1
            a0=i/n;a1=(i+1)/n;b0=j/(len(q)-1);b1=(j+1)/(len(q)-1)
            lat=1.06;u0=a0*4;u1=a1*4
            add(face,mi,[(u0,b0*lat),(u1,b0*lat),(u1,b1*lat),(u0,b1*lat)] if mi==0 and j<len(q)-1 else None)
    for j,rev,mat in [(0,True,0),(len(rings)-1,False,1)]:
        # cap direction from outer surface up on cut and down on the flattened blossom end
        for i in range(1,n-1):
            tri=[rings[j][0],rings[j][i],rings[j][i+1]];add(tri[::-1] if rev else tri,mat)
    ob=surface('Flavedo and cut albedo',(.001*v).tolist(),f,uv,skin);ob.data.materials.append(white)
    ob.data.polygons.foreach_set('material_index',np.array(m,np.int32));return ob
def septum(i,ang,mat):
    t=np.linspace(-.006,1.013,95);cent=loc(ang,t);d=np.gradient(cent,axis=0);n=np.c_[-d[:,1],d[:,0]];n/=np.linalg.norm(n,axis=1)[:,None]
    sz=.31+.10*np.sin(2*pi*t+.55*i)**2+.21*np.maximum(1.-4.*t,0.)
    v=[];f=[];uv=[]
    for j,xy in enumerate(cent):
        z=cut(*xy);w=sz[j]
        for k,zz in [(-w,z-2.93),(w,z-2.93),(w,z+.035),(.53*w,z+.11),(-.53*w,z+.11),(-w,z+.035)]:
            xx=xy+n[j]*k;v.append((xx[0],xx[1],zz))
    vv=np.array(v);length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(cent,axis=0),axis=1))]
    cross=vv.reshape((-1,6,3));per=np.linalg.norm(np.roll(cross,-1,axis=1)-cross,axis=2)
    arcs=np.c_[np.zeros(len(t)),np.cumsum(per,axis=1)]
    for j in range(len(t)-1):
        for k in range(6):
            nxt=(k+1)%6;f.append([6*j+k,6*j+nxt,6*(j+1)+nxt,6*(j+1)+k])
            uv.extend([(length[j]/90.,arcs[j,k]/90.),(length[j]/90.,arcs[j,k+1]/90.),
                       (length[j+1]/90.,arcs[j+1,k+1]/90.),(length[j+1]/90.,arcs[j+1,k]/90.)])
    for j,ids in [(0,list(range(5,-1,-1))),(len(t)-1,list(range(6)))]:
        for k in range(1,5):
            face=[6*j+ids[m] for m in (0,k,k+1)];f.append(face)
            uv.extend(np.c_[((vv[face,:2]-cent[j])@n[j])/90.+.5,vv[face,2]/90.])
    return surface('White septum %02d'%i,(vv*.001).tolist(),f,uv,mat)
def facesector(idx,a,b,rng,bed,juice):
    # Erode both septum edges a little more near the central axis; fibres are pale,
    # not uniform white spokes running through the whole cut face.
    def at(a,t,offset):
        rr=np.linalg.norm(loc(a,t),axis=-1);return loc(a+offset/(rr+.5),t)
    t=np.linspace(0,1,14);ang=np.linspace(a,b,23)
    p=np.vstack([at(a,t,.31),np.array([loc(k,1.) for k in ang[1:-1]]),at(b,t[::-1],-.32),np.array([loc(k,0.) for k in ang[-2:0:-1]])])
    if signedarea(p)<0:p=p[::-1]
    nv=len(p);top=cut(p[:,0],p[:,1])-2.57;bottom=top-.38
    v=np.vstack([np.c_[p,bottom],np.c_[p,top]]);f=[list(range(nv-1,-1,-1)),list(range(nv,2*nv))]
    for j in range(nv):
        k=(j+1)%nv;f.append([j,k,nv+k,nv+j])
    uv=[list(v[i,:2]/80.+.5) for z in f for i in z]
    base=surface('Segment bed %02d'%idx,(v*.001).tolist(),f,uv,bed)
    bpy.context.view_layer.objects.active=base;tri=base.modifiers.new('Stable section tangents','TRIANGULATE');tri.min_vertices=5;bpy.ops.object.modifier_apply(modifier=tri.name)
    v=[];f=[];uv=[];mat=[];cells=polygon_cells(p,rng,(a+b)*.5);good=0
    for c,poly,area in cells:
        if len(poly)<4:continue
        n=len(poly);z=float(cut(*c));wet=rng.uniform(.095,.30) if rng.uniform()<.76 else rng.uniform(.31,.67)
        hue=.38*sin(c[0]*.082+c[1]*.059+.3*idx)+.24*cos(c[1]*.096-.33*idx)+.18*sin(1.7*idx)+rng.normal(0,.19)
        choice=int(np.searchsorted([-.33,-.04,.23,.41],hue));tint=5 if rng.uniform()<.19 else choice
        # A blade exposes much of the juice surface. Those sacs receive a real, nearly
        # level or shallowly recessed meniscus inside the cut membrane; not every sac
        # should be a convex jelly bead with an identical specular highlight.
        opened=rng.random()<.70;rimz=rng.uniform(.185,.290) if opened else .133+wet*.36
        fillz=rng.uniform(.104,.169) if opened else .170+wet
        topz=fillz-rng.uniform(.018,.051) if opened else .17+wet*1.04
        fm=choice+6 if opened else choice
        def ring(xy,zz):
            ids=np.arange(len(v),len(v)+len(xy));vv=np.broadcast_to(zz,(len(xy),));v.extend(np.c_[xy,vv]);return ids
        rootz=-1.54-.72*(.5+.5*sin(c[0]*.49+c[1]*.16))
        low=ring(c+(poly-c)*.789,cut(poly[:,0],poly[:,1])+rootz)
        base=ring(poly,cut(poly[:,0],poly[:,1])+.106)
        cap=ring(c+(poly-c)*.921,cut(poly[:,0],poly[:,1])+rimz)
        high=ring(c+(poly-c)*.51,cut(poly[:,0],poly[:,1])+fillz)
        center=len(v);v.append([c[0],c[1],z+topz]);bc=len(v);v.append([c[0],c[1],z+rootz-.043])
        for i in range(n):
            k=(i+1)%n
            for face,mi in [([bc,low[k],low[i]],choice),([low[i],low[k],base[k],base[i]],tint),
                    ([base[i],base[k],cap[k],cap[i]],tint),([cap[i],cap[k],high[k],high[i]],fm),([high[i],high[k],center],fm)]:
                f.append(face);mat.append(mi)
        good+=1
    v=np.array(v)
    # One disconnected solid per cut sac, in a single lightweight object per wedge.
    for face in f:uv.extend(v[face,:2]/175.+.5)
    o=surface('Cut juice mosaic %02d'%idx,(v*.001).tolist(),f,uv,juice[0])
    for m in juice[1:]:o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',np.asarray(mat,np.int32));o['visible_sac_sections']=good
    return good
def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local only")
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    skin=rough_skin(out);white=pith(out);build_shell(skin,white);strands(white)
    juice=[];ri,ni=skin_of_sac(out);cloud=pigment_field(out)
    for i,c in enumerate([(.602,.114,.107),(.735,.174,.138),(.828,.224,.163),(.879,.309,.204),(.914,.371,.240),(.928,.419,.297)]):
        m=plain('Blush vesicle %d'%i,c,.211+.015*(i%3));s=m.node_tree.nodes['Principled BSDF'];s.inputs['IOR'].default_value=1.365
        s.inputs['Transmission Weight'].default_value=.244 if i!=5 else .18;tree=m.node_tree
        base=tree.nodes.new('ShaderNodeTexImage');base.image=cloud;mix=tree.nodes.new('ShaderNodeMix')
        mix.data_type='RGBA';mix.blend_type='MULTIPLY';ins={v.identifier:v for v in mix.inputs};outs={v.identifier:v for v in mix.outputs}
        gain=[(.88,.81,.85),(.91,.85,.87),(.94,.89,.90),(.96,.925,.927),(.98,.953,.948),(1.,.997,.989)][i]
        ins['Factor_Float'].default_value=1.;ins['B_Color'].default_value=(*gain,1.);tree.links.new(base.outputs[0],ins['A_Color']);tree.links.new(outs['Result_Color'],s.inputs['Base Color'])
        rr=tree.nodes.new('ShaderNodeTexImage');rr.image=ri;tree.links.new(rr.outputs[0],s.inputs['Roughness'])
        nn=tree.nodes.new('ShaderNodeTexImage');nn.image=ni;norm=tree.nodes.new('ShaderNodeNormalMap');tree.links.new(nn.outputs[0],norm.inputs['Color']);tree.links.new(norm.outputs[0],s.inputs['Normal'])
        juice.append(m)
    for m in juice[:5]:
        wat=m.copy();wat.name='Exposed juice '+m.name[-1]
        tree=wat.node_tree;shader=tree.nodes['Principled BSDF'];pin=shader.inputs['Roughness']
        prev=pin.links[0].from_socket;mul=tree.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.55
        tree.links.new(prev,mul.inputs[0]);tree.links.new(mul.outputs[0],pin)
        shader.inputs['IOR'].default_value=1.339;shader.inputs['Transmission Weight'].default_value=.370;juice.append(wat)
    bed=plain('Translucent rose bed',(.655,.184,.132),.346)
    aa=axes();rng=np.random.default_rng(631);outcount=0
    for i in range(G):septum(i,float(aa[i]),white);outcount+=facesector(i,float(aa[i]),float(aa[i+1]),rng,bed,juice)
    print('CITRA visible sacs',outcount,flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_tangents=True,export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
