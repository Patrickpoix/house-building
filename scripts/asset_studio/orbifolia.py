"""Silver round-leaf calathea. Metric surfaces, radial petioles and two-sided vascular maps."""
from math import pi, radians, sin, cos
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
PROJECT = Path.cwd()
sys.path[:0] = [str(HERE), str(PROJECT / "scripts")]
from worsted import plain
from texture_a019_study import RESOLUTION, save_image
from lune import surface

ASSET = "Orbifolia-B01"
ROOT = PROJECT / "assets" / "Studio" / ASSET
TAU = 2*pi
Z = np.array([0.,0.,1.])


def venation(u,t):
    """Alternating arc origins and bowed bands; shared by mesh fluting and vein texture."""
    x = np.abs(u)
    reach = np.maximum(np.sin(pi*t),0)**.54
    return (t - (.29*x-.101*x*x)*reach + .014*u + .021*np.sin(8*t+u)*x
            + .008*np.tanh(10*u)*reach + .007*np.sin(9*t-2*u))


def leaf_shaders(out):
    coord = np.linspace(0,1,RESOLUTION,dtype=np.float32)
    u = (2*coord-1)[None,:]
    t = coord[:,None]
    x = np.abs(u)
    fan = venation(u,t)
    margin = np.clip((1-x)*29,0,1)
    phase = TAU*(6.65*fan+.15*np.sin(4.5*fan))
    # Short longitudinal feathering breaks up stripe margins, not the vein trajectories.
    feather = (.087*np.sin(184*u+3.9*phase)+.044*np.sin(317*u+1.8*phase)
               +.037*np.sin(610*u+2*phase)) * np.sqrt(x)
    band = np.clip(.35+.54*np.cos(phase+.56*x+feather)+.12*x,0,1)
    rib = np.exp(-(u/(.014-.009*t))**2)*(1-t**7)
    secondary = np.exp(-(np.sin(phase*.5)/.067)**2)*margin
    capillaries = np.exp(-(np.sin(phase*3.5+.13*np.sin(9*u))/.20)**2)*margin
    vascular = .5+.5*np.sin(phase*7 + .36*np.sin(17*u))
    micro = (np.cos(452*u+204*t)+np.sin(378*t-54*u)+np.cos(255*t+80*u))/3
    # Fine intercostal pigmentation: irregular patches bounded by the vascular field.
    rng = np.random.default_rng(1931)
    grain = np.zeros_like(fan)
    for frequency in (23,57,113,221,487):
        lattice = rng.normal(size=(frequency+1,frequency+1)).astype(np.float32)
        p = coord*frequency
        i = np.minimum(p.astype(np.int32),frequency-1)
        a = p-i
        a = (a*a*(3-2*a)).astype(np.float32)
        row = lattice[:,i]*(1-a)+lattice[:,i+1]*a
        grain += (row[i]*(1-a[:,None])+row[i+1]*a[:,None])*.38
    raised = (.00025*rib+.000107*secondary+.000038*capillaries
              +.000011*vascular+.000003*micro+.000012*grain)
    dy,dx = np.gradient(raised,.235/RESOLUTION,.18/RESOLUTION)
    normal = np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal /= np.linalg.norm(normal,axis=-1,keepdims=True)
    imgs = {"Normal":save_image("Ribs",normal*.5+.5,True,output=out,pack=True),
            "Roughness":save_image("Cuticle",.475-.034*band+.019*grain-.021*secondary,
                                    True,output=out,pack=True)}
    result=[]
    for underside,dark,light in ((False,(.131,.301,.171),(.368,.519,.341)),
                                  (True,(.282,.443,.32),(.461,.601,.44))):
        fac = (band*margin*(.76-.08*x)+.15*secondary+.66*rib+.036*vascular+.119*capillaries)
        fac = np.clip(fac+.014*micro+.064*grain+.022*np.sin(54*fan+6*x),0,1)
        if underside:
            fac = .22+.71*fac
        color = np.array(dark,np.float32) + fac[:,:,None]*np.subtract(light,dark,dtype=np.float32)
        name = "Abaxial" if underside else "Adaxial"
        mat = plain(name, dark, .47)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader=nodes["Principled BSDF"]
        shader.inputs["IOR"].default_value=1.41
        shader.inputs["Subsurface Weight"].default_value=.045
        shader.inputs["Subsurface Scale"].default_value=.001
        shader.inputs["Specular IOR Level"].default_value=.26
        maps = {"Base Color":save_image(name,color,False,output=out,pack=True),**imgs}
        for j,(input_name,img) in enumerate(maps.items()):
            tex=nodes.new("ShaderNodeTexImage")
            tex.location=(-800,480-340*j)
            tex.image=img
            tex.extension="EXTEND"
            socket=tex.outputs["Color"]
            if input_name=="Normal":
                bump=nodes.new("ShaderNodeNormalMap")
                bump.location=(-460,125)
                bump.inputs["Strength"].default_value=.74 if underside else .56
                links.new(socket,bump.inputs["Color"])
                socket=bump.outputs["Normal"]
            links.new(socket,shader.inputs[input_name])
        result.append(mat)
    return result


def turned(name,profile,mat,n=112):
    """Continuous section from base to rim and back to inner floor; no coincident poles."""
    a = np.arange(n)*TAU/n
    unit = np.column_stack((np.cos(a),np.sin(a)))
    rings = [np.column_stack((unit*r,np.full(n,z))) for r,z in profile]
    return sweep(name,rings,mat)


def sweep(name,rings,mat):
    n = len(rings[0])
    vertices = np.vstack(rings).tolist()
    faces,uv=[],[]
    for k in range(len(rings)-1):
        for i in range(n):
            j=(i+1)%n
            a,b = k*n+i,k*n+j
            faces.append((a,b,b+n,a+n))
            uv.extend(((i/n,k),(i/n+1/n,k),((i+1)/n,k+1),(i/n,k+1)))
    for k in (0,len(rings)-1):
        center=len(vertices)
        vertices.append(rings[k].mean(0).tolist())
        for i in range(n):
            face = center,k*n+i,k*n+(i+1)%n
            if k==0:
                face=face[::-1]
            faces.append(face)
            for idx in face:
                uv.append((0,0) if idx==center else (cos(TAU*idx/n),sin(TAU*idx/n)))
    return surface(name,vertices,faces,uv,mat)


def planter():
    glaze = plain("Chalk / porcelain",(.568,.526,.441),.345)
    clay = plain("Chalk / exposed foot",(.284,.218,.155),.76)
    soil = plain("Bark / loam",(.044,.021,.009),.96)
    turned("Foot",[(.067,0),(.073,0),(.075,.0015),(.075,.006),(.074,.0075),(.067,.008)],clay)
    turned("Thrown vessel",[(.068,.0078),(.075,.0078),(.079,.0085),(.083,.0105),
            (.086,.015),(.0875,.021),(.097,.151),(.098,.167),
            (.0976,.169),(.0965,.1703),(.094,.1709),(.092,.1705),
            (.0909,.169),(.0904,.166),(.080,.027),(.079,.024),(.075,.022),(.067,.022)],glaze)
    turned("Substrate",[(.061,.022),(.074,.022),(.0785,.024),(.0798,.027),
            (.0896,.149),(.078,.150),(.057,.151),(.017,.1515)],soil)
    # Scatter textured potting components in a single mesh, never at the leaf tips.
    rng=np.random.default_rng(107)
    vertices,faces,uv=[],[],[]
    for k in range(510):
        t=rng.uniform(0,TAU)
        r=.083*np.sqrt(rng.random())
        center=np.array((r*cos(t),r*sin(t),.1513-.0015*(r/.083)**2))
        radius=rng.uniform(.0015,.0053)
        shape=np.array([1,.6,.49])*radius
        a=rng.uniform(0,TAU)
        rot=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
        first=len(vertices)
        for h in range(6):
            p=np.array((cos(h*TAU/6),sin(h*TAU/6),0))*rng.uniform(.76,1.17)
            vertices.append(tuple(center+(p*shape)@rot))
        vertices.extend((tuple(center+Z*shape[2]),tuple(center-Z*shape[2])))
        for h in range(6):
            i,j=first+h,first+(h+1)%6
            faces.extend(((first+6,i,j),(first+7,j,i)))
            uv.extend([(0,0),(1,0),(0,1)]*2)
    pieces=surface("Bark grit",vertices,faces,uv,soil)
    for name,rgb in (("Coconut husk",(.101,.046,.018)),("Pumice",(.289,.251,.192))):
        pieces.data.materials.append(plain(name,rgb,.97))
    for p in pieces.data.polygons:
        p.use_smooth=False
        p.material_index=2 if p.index//12%23==0 else (p.index//12)%2


def petiole(name,base,end,facing,pigment):
    t=np.linspace(0,1,26)[:,None]
    off=end-base
    curve=base+off*t+facing*(.019*(t*t-t))
    rings=[]
    lateral=np.cross(Z,facing)
    for p,along,s in zip(curve,np.gradient(curve,axis=0),t[:,0]):
        direction=along/np.linalg.norm(along)
        normal=np.cross(direction,lateral)
        radius=.00365-.00136*s+.00092*np.exp(-((s-.95)/.058)**2)
        rings.append(np.stack([p+radius*(lateral*cos(a)+normal*sin(a))
                               for a in TAU*np.arange(14)/14]))
    return sweep(name,rings,pigment)


def blade_data(spec,m=144,n=82):
    degrees,radius,z,length,width,pitch,drop,twist,*roll = spec
    a=radians(degrees)
    along=np.array((cos(a),sin(a),0.))
    side=np.cross(Z,along)
    origin=along*radius+Z*z
    t=np.linspace(.001,.999,m+1)[:,None]
    u=np.linspace(-1,1,n+1)[None,:]
    x=np.abs(u)
    fan=venation(u,t)
    angle=radians(pitch)-radians(drop)*t
    # Integrate tangent angle, so bending redistributes rather than stretches blade length.
    arc=length/radians(drop)
    center=origin + arc*(np.sin(radians(pitch))-np.sin(angle))*along
    center+=arc*(np.cos(angle)-cos(radians(pitch)))*Z
    flat_normal=Z*np.cos(angle)-along*np.sin(angle)
    spin=radians(twist)*(.3+t*.7)
    transverse=side*np.cos(spin)+flat_normal*np.sin(spin)
    normal=flat_normal*np.cos(spin)-side*np.sin(spin)
    outline=np.sin(pi*t)**.57*(1.102-.242*t)
    half_span=width*.5*outline*(1+.052*u*np.sin(t*pi))
    flute=.00138*np.cos(TAU*(6.65*fan+.15*np.sin(4.5*fan)))
    scallop=.0032*np.sin(26*t+2.3*u+2*a)*x**4
    bulge=.008*x**1.28+.0056*np.sin(pi*t)*x-.019*x**4*t
    surface_height=outline*(bulge+scallop+flute*x**.72)
    if roll:
        # A young blade unrolls from the midrib. Integrate its cross section as an arc.
        bend = u*outline*roll[0]
        curvature = half_span/(outline*roll[0])
        reach = curvature*np.sin(bend)
        surface_height = curvature*(1-np.cos(bend))+.13*surface_height
    else:
        reach = u*half_span
    mid=center[:,None,:]+reach[:,:,None]*transverse[:,None,:]
    mid+=surface_height[:,:,None]*normal[:,None,:]
    facing = normal[:,None,:]
    if roll:
        facing = facing*np.cos(bend)[:,:,None] - transverse[:,None,:]*np.sin(bend)[:,:,None]
    thick=.00013+.00065*(1-t)**.7*np.exp(-(u/.049)**2)
    # Raised primary vein on the abaxial face; shallow channel on the adaxial side.
    dorsal=mid+(.00013-.28*(thick-.00013))[:,:,None]*facing
    ventral=mid-thick[:,:,None]*facing
    return along,origin,dorsal,ventral


def blade(name,spec,materials,pigment):
    along,origin,top,back=blade_data(spec)
    r,c=top.shape[:2]
    count=r*c
    verts=np.vstack((top.reshape(-1,3),back.reshape(-1,3))).tolist()
    faces,uv=[],[]
    for z in (0,count):
        for i in range(r-1):
            for j in range(c-1):
                a=z+i*c+j
                q=(a,a+c,a+c+1,a+1)
                if z:
                    q=q[::-1]
                faces.append(q)
                uv.extend(((idx%c)/(c-1),((idx%count)//c)/(r-1)) for idx in q)
    boundary=[*range(c),*(i*c+c-1 for i in range(1,r)),
              *range(count-2,count-c-1,-1),*(i*c for i in range(r-2,0,-1))]
    for i,j in zip(boundary,boundary[1:]+boundary[:1]):
        faces.append((i,j,j+count,i+count))
        uv.extend(((0,0),(1,0),(1,.01),(0,.01)))
    obj=surface(name,verts,faces,uv,materials[0])
    obj.data.materials.append(materials[1])
    for poly in obj.data.polygons:
        poly.material_index=int(poly.index>=(r-1)*(c-1))
    # Offsetting the lower and upper rings radially keeps petiole roots separate.
    root_radius = .008 if len(spec)>8 else (.021 if spec[2]>.34 else .043)
    endpoint = origin + (.0038*Z if len(spec)>8 else .001*along)
    petiole(name+" / pulvinus",along*root_radius+Z*.144,endpoint,along,pigment)



# Azimuth, petiole reach and height, blade length and width, pitch, arc deflection and roll.
PLANT = [
    (-95,.11,.278,.205,.162,27,78,15),
    (-29,.118,.302,.223,.174,32,78,-17),
    (36,.090,.326,.217,.177,33,61,15),
    (112,.097,.308,.245,.184,40,76,9),
    (179,.099,.295,.221,.174,32,67,-14),
    (234,.077,.365,.188,.158,55,56,19),
    (330,.052,.409,.211,.162,60,47,-24),
    (61,.051,.445,.201,.173,66,44,-9),
    (153,.065,.398,.193,.154,58,58,24),
    (-136,.070,.234,.137,.117,31,79,20),
    (-61,.079,.225,.151,.128,32,94,-28),
    (11,.073,.235,.161,.128,31,82,12),
    (96,.076,.222,.148,.113,27,69,-20),
    (-77,.022,.327,.204,.106,84,19,19,2.45),
]


def audit_contacts(scene):
    """Check blade, petiole, substrate links without altering the imported geometry."""
    deps = bpy.context.evaluated_depsgraph_get()
    trees = {obj.name:BVHTree.FromObject(obj,deps) for obj in scene.objects
             if obj.type == "MESH" and obj.name.startswith("Frond")}
    substrate = BVHTree.FromObject(scene.objects["Substrate"],deps)
    blades = [name for name in trees if not name.endswith(" / pulvinus")]
    if len(blades) != len(PLANT):
        raise ValueError("Incomplete leaf set")
    stems = [name + " / pulvinus" for name in blades]
    for i,stem in enumerate(stems):
        if not trees[stem].overlap(substrate):
            raise ValueError("Petiole missing soil contact: "+stem)
        for j,other in enumerate(stems):
            if j < i and trees[stem].overlap(trees[other]):
                raise ValueError("Intersecting petioles: "+stem+", "+other)
            if bool(trees[stem].overlap(trees[blades[j]])) != (i==j):
                raise ValueError("Petiole attachment mismatch: "+stem+", "+blades[j])
            if j < i and trees[blades[i]].overlap(trees[blades[j]]):
                raise ValueError("Intersecting blades")
    print("CONTACT QA", len(blades), "attached, no cross contacts", flush=True)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    planter()
    mats=leaf_shaders(out)
    stem=plain("Celery petioles",(.119,.224,.051),.52)
    for i,spec in enumerate(PLANT):
        blade(f"Frond {i+1:02}",spec,mats,stem)
    audit_contacts(bpy.context.scene)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",out,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file(), "Run from repository root"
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
