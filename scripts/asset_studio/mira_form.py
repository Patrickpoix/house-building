"""Metric cross-sections for Mira C05. Pure NumPy so fit can be checked without Blender."""
from math import pi
import numpy as np

ASSET = "Mira-C05"
N = 288
A = np.arange(N) * (2.0 * pi / N)
# Wheel-thrown chamberstick, a single continuous clay profile from the
# underside recess to the floor of the raised real candle socket.
CLAY = np.array([
    (1.6,4.22),(11.,4.06),(20.,3.69),(23.9,3.22),(25.4,2.15),(25.89,.72),
    (26.28,.23),(27.06,.055),(29.13,0.),(31.16,0.),(32.02,.23),(32.57,.57),
    (33.1,1.54),(35.8,2.59),(40.0,3.06),(49.4,3.44),(59.0,4.52),
    (66.2,6.09),(71.45,8.46),(74.4,11.18),(75.69,14.39),(75.65,16.35),
    (74.98,17.74),(73.96,18.13),(72.97,17.66),(72.15,16.85),(71.27,15.13),
    (69.6,12.94),(65.12,10.57),(56.34,8.82),(47.83,8.13),(38.64,8.39),
    (30.25,9.27),(26.28,10.47),(23.29,12.55),(21.14,16.40),(20.25,21.64),
    (19.35,29.12),(18.03,34.82),(17.73,37.13),(17.93,38.24),(17.59,39.28),
    (16.39,39.99),(14.99,39.98),(13.96,39.53),(13.34,38.57),(13.22,37.41),
    (13.10,35.56),(12.91,31.54),(12.71,27.34),(12.49,23.72),(12.37,21.24),
    (12.22,19.88),(11.94,19.26),(11.25,18.96),(8.76,18.92),(4.9,18.92),(1.6,18.92)
],dtype=float)
# Future Blender scene may use these index bands for raw-foot/glazed-body material.
FOOT_LAST = 12
SOCKET_FIRST = 46
SOCKET_RIM = 38.57
WAX_FOOT = 18.957

def ease(x):
    t = np.clip(x, 0.0, 1.0)
    return t*t*(3.0-2.0*t)

def turn_sections(profile, steps=.76):
    """C1 interpolation in arc-length order; preserve the flat bearing band."""
    D = np.r_[0.0,np.linalg.norm(np.diff(profile,axis=0),axis=1).cumsum()]
    V = np.gradient(profile,D,axis=0,edge_order=2)
    V[abs(profile[:,1]) < .10,1] = 0.0
    T = []
    labels = []
    for i, (P,Q) in enumerate(zip(profile,profile[1:])):
        d = D[i+1] - D[i]
        u = np.linspace(0.,1.,max(3,int(np.ceil(d/steps)+1)))[:-1,None]
        v = 1.-u
        seg = (1.+2*u)*v*v*P+u*v*v*d*V[i]+u*u*(3.-2*u)*Q-u*u*v*d*V[i+1]
        seg[:,1] = np.maximum(seg[:,1],0.0)
        T.extend(seg)
        labels.extend([i]*len(seg))
    return np.r_[T,profile[-1:]],np.r_[labels,len(profile)-2]

def clay_rings():
    section, labels = turn_sections(CLAY)
    r,z = section.T
    R = r[:,None]
    Z = z[:,None]
    outer = ease((R-22.)/42.)
    shake = ease((Z-.75)/8.)
    # The loaded socket itself stays circular; the exterior vessel has quiet tooling deviations.
    q = (0.65*np.cos(3*A+.19)+.31*np.sin(5*A+.87)) * outer * shake
    V = R+q+.11*np.sin(1.78*Z)*ease((R-19.)/8.)*ease((17.-Z)/5.)
    zshift = (.56*np.sin(2*A-.93)+.22*np.sin(5*A+.31))*outer*ease((Z-6.)/11.)
    # The candle seat is offset from the visual dish centre yet is part of the same clay shell.
    shift = 4.15*(1.-ease((R-18.)/19.))
    points = np.stack(np.broadcast_arrays(V*np.cos(A)+shift, V*np.sin(A), Z+zshift),axis=-1)
    return points,labels

def candle_radius(z):
    p = np.asarray(z,dtype=float)
    socket = np.interp(p,[18.957,19.3,23.72,27.34,31.54,35.56,37.41,39.55],
        [11.48,11.67,12.29,12.48,12.65,12.82,12.92,13.04])
    upper = 13.04-2.48*ease((p-39.55)/113.) + .14*np.sin((p-39.55)/23.2)*ease((p-39.55)/10.)
    return np.where(p<=39.55, socket, upper)

def cold_drips(height,angle=A):
    """Integrated cooled streaks only in the exposed upper body; not a fluid simulation."""
    z,a=np.broadcast_arrays(np.asarray(height),np.asarray(angle))
    out=np.zeros_like(z,dtype=float)
    for t,length,wide,peak in ((.46,39.,.123,.77),(2.78,27.,.074,.54),(4.73,48.,.102,.94)):
        u=np.clip((155.4-z)/length,0.,1.)
        xi=np.angle(np.exp(1j*(a-t-.14*u-.056*np.sin(2*pi*u))))
        cap=(1.-ease((u-.73)/.27)) * ease((z-96.)/11.)
        out+=peak*np.exp(-(xi/(wide*(.77+.22*np.sin(pi*u))))**2) * cap
    return out

def wax_rings():
    bot = np.array([[1.5,WAX_FOOT],[6.85,WAX_FOOT],[10.66,WAX_FOOT],[11.48,WAX_FOOT],
       [11.63,19.12],[11.67,19.30]])
    levels = np.r_[np.linspace(19.5,41.2,92), np.linspace(42.1,155.8,174)]
    profile=np.vstack((bot,np.c_[candle_radius(levels),levels]))
    rings=[]
    for r,z in profile:
        shake=ease((z-40.)/35.)
        dr=.11*np.cos(3*A+.83)*shake+.049*np.sin(7*A+.51)*shake+cold_drips(z)
        # Preserve the perfectly planar burned-down solid beneath the tangent collar.
        var=.84*np.sin(A+1.23)*ease((z-141.)/14.)+.54*np.sin(3*A-.41)*ease((z-149.)/7.)
        rings.append(np.c_[(r+dr)*np.cos(A)+4.15,(r+dr)*np.sin(A),z+var])
    for t in np.r_[.982,.95,.90,.82,np.linspace(.78,.026,35)]:
        rr=t*(10.66+.14*np.sin(3*A+.6)+.065*np.cos(5*A))
        k=152.08+3.72*ease((t-.39)/.61)+.84*np.sin(A+1.23)*ease(t)+.55*np.sin(3*A-.40)*ease(t)
        k-=.57*ease((.30-t)/.30)
        rings.append(np.c_[rr*np.cos(A)+4.15,rr*np.sin(A),k])
    return np.asarray(rings)

def ear_rings():
    # A flattened thumb ring has two roots in the outer wall in the side section.
    q=np.arange(172)*2*pi/172.
    center=np.c_[77.6+14.6*np.cos(q)-2.05*np.sin(q),
                 -3.60+1.92*np.sin(q)+.49*np.cos(2*q),
                 17.18+9.79*np.sin(q)+.65*np.sin(2*q)]
    D=np.roll(center,-1,axis=0)-np.roll(center,1,axis=0)
    D/=np.linalg.norm(D,axis=1)[:,None]
    X=np.cross(D,[0,1,0]);X/=np.linalg.norm(X,axis=1)[:,None]
    Y=np.cross(D,X)
    t=np.arange(24)*2*pi/24.
    r1=3.34+.60*np.cos(q-.34)**2
    r2=4.16+.33*np.cos(2*q+.31)
    return center[:,None,:]+X[:,None,:]*(r1[:,None]*np.cos(t))[...,None]+Y[:,None,:]*(r2[:,None]*np.sin(t))[...,None]

def wick_paths():
    """Three spatially distinct cotton sub-yarns extending into the solid wax."""
    t=np.linspace(0.,1.,97)
    center=np.c_[4.15+.53*t*t,-.023+.51*t**2.4,150.60+7.18*t]
    paths=[]
    for k in range(3):
        a=2*pi*k/3+5.2*pi*t
        r=.30-.025*t
        paths.append(center+np.c_[r*np.cos(a),r*np.sin(a),0.*a])
    return np.asarray(paths)

def plane_ray(s, z):
    hits=[]
    for p,q in zip(s,s[1:]):
        low=min(p[1],q[1])
        high=max(p[1],q[1])
        if low<=z<high:
            k=(z-p[1])/(q[1]-p[1])
            hits.append(p[0]+k*(q[0]-p[0]))
    return sorted(hits)

def draft_fit():
    """Section-only checks; not a certification, finished model audit or render."""
    clay,lab=clay_rings()
    base=clay[int(np.where(lab==8)[0][0]):int(np.where(lab==10)[0][0]),:,2]
    assert np.min(base)>=-1e-5
    W=wax_rings()
    wall_clear=[]
    for h in np.linspace(19.4,38.25,168):
        for j in range(0,N,8):
            geom=clay[:,j,:];dx=np.linalg.norm(geom[:,:2]-[4.15,0],axis=1)
            holes=plane_ray(np.c_[dx,geom[:,2]],h)
            assert holes, f"No collar in section {h:0.2f}"
            pts=W[:,j,:];wr=plane_ray(np.c_[np.linalg.norm(pts[:,:2]-[4.15,0],axis=1),pts[:,2]],h)
            assert len(wr)==1, f"Wax profile malformed at {h:0.2f}"
            wall_clear.append(holes[0]-wr[0])
    ear=ear_rings()
    # Verify that parts of the thumb loop penetrate the intended outer wall
    # and that its open hole has meaningful clearance before later mesh QA.
    engaged=0
    for X,Y,Z in ear.reshape(-1,3):
        a=int((np.arctan2(Y,X)%(2*pi))/(2*pi)*N)%N
        geom=clay[:,a,:]
        radii=plane_ray(np.c_[np.linalg.norm(geom[:,:2],axis=1),geom[:,2]],Z)
        r=np.hypot(X,Y)
        engaged+=len(radii)>=2 and any(lo<r<hi for lo,hi in zip(radii[::2],radii[1::2]))
    paths=wick_paths()
    assert np.min(paths[...,2])<151 and np.max(paths[...,2])>157
    assert min(wall_clear)>.072 and engaged>20
    return {'ceramic_extent_mm':(clay.reshape(-1,3).max(0)-clay.reshape(-1,3).min(0)).tolist(),
            'silhouette_sections':len(clay),'socket_clearance_samples':len(wall_clear),
            'radial_socket_gap_mm':[float(np.min(wall_clear)),float(np.max(wall_clear))],
            'minimum_wax_gap_to_seat_mm':WAX_FOOT-18.92,'ear_samples_in_same_clay_volume':int(engaged),
            'wick_strands':len(paths),'wick_top_mm':float(np.max(paths[...,2])),
            'status':'section prototype only, no Blender or optical check'}

if __name__=='__main__':
    import json
    print(json.dumps(draft_fit(),indent=2))
