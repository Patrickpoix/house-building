"""Dual-window leather H web and actually drilled side attachment tunnels for the glove."""
from math import pi,cos,sin
from functools import lru_cache
import numpy as np,bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from fielder_field import guide,KW
from lune import surface
from worsted import plain
PORTV=[.082,.208,.342,.656,.792,.916]
def centres(v):
    traces=[]
    for i,s in [(0,.49+.47*v),(1,.42+.50*v)]:
        p=guide(i,s);q=guide(1-i,(.42+.50*v) if i==0 else (.49+.47*v));t=guide(i,s+.001)-guide(i,s-.001);t/=np.linalg.norm(t)
        n=q-p;n-=np.dot(n,t)*t;n/=np.linalg.norm(n);r=KW[i][0]+(KW[i][1]-KW[i][0])*s
        traces.append(p+n*(r*.785))
    return traces
def xy(u,v):
    a,b=centres(v);s=(u-.068)/.864
    return (1-s)*a+s*b
def source_bvh(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world);bb=BVHTree.FromBMesh(bm);bm.free();return bb
def webbing(shell,leather):
    bb=source_bvh(shell)
    @lru_cache(None)
    def tops(x,y):
        a=bb.ray_cast(Vector((x*.001,y*.001,.175)),Vector((0,0,-1)),.2)[0]
        b=bb.ray_cast(Vector((x*.001,y*.001,-.010)),Vector((0,0,1)),.2)[0]
        return (a.z*1000. if a else -999.,b.z*1000. if b else 999.)
    @lru_cache(None)
    def point(u,v):
        a,b=centres(v);s=(u-.068)/.864;x,y=(1-s)*a+s*b
        ht=[tops(*p)[0] for p in (a,b)];sg=np.clip(s,0,1);h=ht[0]*(1-s)+ht[1]*s-6.8*sin(pi*sg)*(.72+.28*sin(pi*v))
        surface_z=tops(x,y)[0];z=max(h,surface_z)+.076
        return np.array([x,y,z])
    @lru_cache(None)
    def th(u,v):return 1.78+.19*cos(2*pi*v)+.08*sin(pi*u)
    # Curved patch cut from one piece of leather. Two windows plus twelve smaller
    # sewing eyes are modelled in the top, underside and exposed raw edge.
    voids=[(.315,.50,.132,.305,'panel'),(.686,.50,.132,.305,'panel')]
    for u in [.068,.932]:
        for v in PORTV:voids.append((u,v,.047,.048,'eye'))
    uu=set(np.linspace(0,1,39));vv=set(np.linspace(0,1,52))
    for u,v,a,b,t in voids:
        uu.update(np.linspace(u-a,u+a,11));vv.update(np.linspace(v-b,v+b,13))
    U=np.array(sorted(set(round(float(x),7) for x in uu)));V=np.array(sorted(set(round(float(x),7) for x in vv)))
    pts=[];F=[];UV=[];mat=[];lut={};edges={}
    def vid(u,v,up):
        key=(round(float(u),7),round(float(v),7),up)
        if key not in lut:
            u,v,_=key;p=point(u,v).copy();p[2]+=th(u,v) if up else 0.;lut[key]=len(pts);pts.append(p)
        return lut[key]
    def face(cs):
        data=[(vid(u,v,1),vid(u,v,0)) for u,v in cs];f=[a for a,b in data];g=[b for a,b in data[::-1]]
        F.extend([f,g]);mat.extend([0,1])
        for pairs in (cs,cs[::-1]):
            for u,v in pairs:p=point(round(u,7),round(v,7));UV.append(((p[0]+150)/252.,p[1]/292.))
        for j,(x,X) in enumerate(data):
            y,Y=data[(j+1)%len(data)];k=(min(x,y),max(x,y))
            if k in edges:del edges[k]
            else:edges[k]=(x,y,Y,X)
    for u,w in zip(U,U[1:]):
        for v,b in zip(V,V[1:]):
            midu=(w+u)*.5;midv=(v+b)*.5
            if any(abs(midu-i)<a and abs(midv-j)<h for i,j,a,h,t in voids):continue
            face([(u,v),(w,v),(w,b),(u,b)])
    for u,v,a,b,type_ in voids:
        us=U[(U>=u-a-1e-7)&(U<=u+a+1e-7)];vs=V[(V>=v-b-1e-7)&(V<=v+b+1e-7)]
        peri=[(x,vs[0]) for x in us]+[(us[-1],y) for y in vs[1:]]+[(x,vs[-1]) for x in us[-2::-1]]+[(us[0],y) for y in vs[-2:0:-1]]
        inner=[]
        J=np.column_stack(((xy(u+.0001,v)-xy(u-.0001,v))/.0002,(xy(u,v+.0001)-xy(u,v-.0001))/.0002))
        for x,y in peri:
            ang=np.arctan2((y-v)/b,(x-u)/a);c=cos(ang);s=sin(ang)
            if type_=='panel':
                d=(abs(c)**5.4+abs(s)**5.4)**(1./5.4);inner.append((u+a*.92*c/d,v+b*.95*s/d))
            else:
                # Intersect a vertical circular punch, not a distorted ellipse in web UVs.
                dv=J@np.array([a*c,b*s]);dv*=1.78/np.linalg.norm(dv);off=np.linalg.solve(J,dv);inner.append((u+off[0],v+off[1]))
        for j,p in enumerate(peri):
            k=(j+1)%len(peri);face([p,peri[k],inner[k],inner[j]])
    for a,b,B,A in edges.values():
        F.append([b,a,A,B]);mat.append(2);d=np.linalg.norm(pts[b]-pts[a])*.1;UV.extend([(d,1.),(0.,1.),(0.,0.),(d,0.)])
    p=np.asarray(pts);ob=surface('Two open windows in single web panel',(p*.001).tolist(),F,UV,leather[1])
    ob.data.materials.append(leather[0]);ob.data.materials.append(leather[2]);ob.data.polygons.foreach_set('material_index',np.asarray(mat,np.int32))
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    # Adjacent flanges are perforated in one boolean call, keeping the original
    # dense hand cavity and the well-defined, fine circular apertures independent.
    vert=[];fac=[];N=42
    for u in [.068,.932]:
        for v in PORTV:
            x,y=xy(u,v);n=len(vert)
            for z in [-.020,.180]:
                for a in np.arange(N)*2*pi/N:vert.append(((x+1.91*cos(a))*.001,(y+1.91*sin(a))*.001,z))
            fac.extend([[n+j,n+(j+1)%N,n+N+(j+1)%N,n+N+j] for j in range(N)])
            fac.extend([list(range(n+N-1,n-1,-1)),list(range(n+N,n+2*N))])
    m=bpy.data.meshes.new('Twelve disposable lace bores');m.from_pydata(vert,[],fac);m.update()
    punch=bpy.data.objects.new('Lace punch fixture',m);bpy.context.scene.collection.objects.link(punch)
    mod=shell.modifiers.new('Cut actual flange lace tunnels','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=punch
    bpy.context.view_layer.objects.active=shell;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(punch,do_unlink=True)
    return point,tops,th

def laces(shell,point,tops,th,mat):
    skin=source_bvh(shell);web=source_bvh(bpy.context.scene.objects['Two open windows in single web panel'])
    for k,u in enumerate([.068,.932]):
        ps=[];sg=1 if k==0 else -1;up=True
        centers=[point(u,v)[:2] for v in PORTV]
        # Sample the uncut hull as a continuous envelope underneath the bore.
        def roof(xy):
            d=np.linalg.norm(np.array(centers)-xy,axis=1);n=int(np.argmin(d));v=PORTV[n]
            if d[n]<1.85:return point(u,v)[2]+th(u,v)
            ins=web.ray_cast(Vector((*tuple(xy*.001),.175)),Vector((0,0,-1)),.20)[0]
            return max(tops(*xy)[0],ins.z*1000. if ins else -999.)
        def floor(xy):
            return tops(*xy)[1]
        def shoulder(c,d,above):
            d=d/np.linalg.norm(d);R=1.22
            z0=roof(c) if above else floor(c);sign=1 if above else -1
            a=np.linspace(0,pi/2.,16)
            coords=np.column_stack((c+(1.-np.cos(a))[:,None]*R*d,z0+sign*(.92-R+R*np.sin(a))))
            return coords
        def connect(a,b,above):
            sgn=1 if above else -1;find=roof if above else floor
            dist=np.linalg.norm(b[:2]-a[:2]);line=np.linspace(a[:2],b[:2],max(4,int(dist/.4)+1));ds=(b[:2]-a[:2])/dist
            normal=np.array([-ds[1],ds[0]]);vals=[]
            for xy in line:
                probes=[find(xy+j*normal) for j in [-.51,0,.51]];val=max(probes) if above else min(probes);vals.append(val+sgn*.84)
            # Ramp into the bend and apply a non-cutting local smoothing envelope.
            values=np.array(vals);end=np.linspace(a[2],b[2],len(values))
            clip=np.maximum(values,end) if above else np.minimum(values,end);z=clip.copy();ee=np.linspace(0.,1.,len(z))
            for j in range(1,len(z)-1):
                avg=.25*clip[j-1]+.50*clip[j]+.25*clip[j+1]
                z[j]=max(clip[j],avg) if above else min(clip[j],avg)
            for j in range(len(z)):
                q=min(1.,min(j,len(z)-1-j)/3.)
                z[j]=q*z[j]+(1.-q)*end[j]
            return np.column_stack((line,z))
        lead=point(u+sg*.08,PORTV[0]-.041)[:2];last=np.r_[lead,roof(lead)+.93]
        for i,c in enumerate(centers):
            prev=lead if i==0 else centers[i-1]
            next_point=centers[i+1] if i+1<len(centers) else point(u+sg*.082,PORTV[-1]+.040)[:2]
            first=shoulder(c,prev-c,up);last_shoulder=shoulder(c,next_point-c,not up)
            ps.extend(connect(last,first[-1],up)[:-1]);ps.extend(first[::-1]);delta=last_shoulder[0]-first[0]
            ps.extend(first[0]+delta*t for t in np.linspace(0,1,max(10,int(abs(delta[2])/.65)))[1:-1]);ps.extend(last_shoulder)
            last=last_shoulder[-1];up=not up
        tip=np.r_[next_point,roof(next_point)+.93];ps.extend(connect(last,tip,True)[1:])
        p=np.array(ps);sel=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1.e-4];p=p[sel]
        for j in range(5):p[1:-1]=.21*p[:-2]+.58*p[1:-1]+.21*p[2:]
        V=[];F=[];UV=[];last=None;N=12;ss=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        for i,pos in enumerate(p):
            t=p[min(i+1,len(p)-1)]-p[max(0,i-1)];t/=np.linalg.norm(t)
            if last is None:last=np.array([0.,0.,1.]) if abs(t[2])<.94 else np.array([1.,0.,0.])
            n=last-np.dot(t,last)*t;n/=np.linalg.norm(n);last=n;e=np.cross(n,t)
            angle=np.arange(N)*2*pi/N;uw=np.sign(np.cos(angle))*np.abs(np.cos(angle))**.75;vh=np.sign(np.sin(angle))*np.abs(np.sin(angle))**.75
            V.extend(pos+uw[:,None]*e*.51+vh[:,None]*n*.29)
        for i in range(len(p)-1):
            for j in range(N):
                h=(j+1)%N;F.append([i*N+j,i*N+h,(i+1)*N+h,(i+1)*N+j])
                UV.extend([(ss[i]/86,j/N),(ss[i]/86,(j+1)/N),(ss[i+1]/86,(j+1)/N),(ss[i+1]/86,j/N)])
        for i,reverse in [(0,True),(len(p)-1,False)]:
            for j in range(1,N-1):
                zz=[i*N,i*N+j,i*N+j+1];ff=zz[::-1] if reverse else zz;F.append(ff);UV.extend([(.5+.5*cos(2*pi*(h%N)/N),.5+.5*sin(2*pi*(h%N)/N)) for h in ff])
        surface('Continuous rawhide web lace '+('thumb' if k==0 else 'index'),(np.array(V)*.001).tolist(),F,UV,mat)
