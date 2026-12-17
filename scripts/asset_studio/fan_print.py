"""Original two-colour ginkgo block print; mask edges and fibres are generated, not borrowed."""
import numpy as np
from hide import lattice
from camera_finish import material

def pulp(rng,n=2048):
    # Irregular fibres with sub-mm widths and physical coordinates; not a woven grid.
    grain=np.zeros((n,n),np.float32)
    for k in range(6600):
        cx,cy=rng.random(2)*[365.,111.];phi=rng.uniform(0.,np.pi)
        L=rng.uniform(.46,2.85);W=rng.uniform(.057,.153);bend=rng.uniform(-.19,.19)
        vx,vy=np.cos(phi),np.sin(phi);sx=abs(vx)*L+abs(vy)*(.36+W)+.4;sy=abs(vy)*L+abs(vx)*(.36+W)+.4
        i0=max(0,int((cx-sx)*n/365.));i1=min(n,int((cx+sx)*n/365.)+1)
        j0=max(0,int((cy-sy)*n/111.));j1=min(n,int((cy+sy)*n/111.)+1)
        if i0>=i1 or j0>=j1:continue
        x=(np.arange(i0,i1)[None,:]+.5)*365./n-cx;y=(np.arange(j0,j1)[:,None]+.5)*111./n-cy
        a=(vx*x+vy*y)/L;off=-vy*x+vx*y-bend*(1.-a*a)
        tap=np.clip(1.-a*a,0.,1.);coverage=np.exp(-(off/(.055+W*np.sqrt(tap)))**2)*tap
        grain[j0:j1,i0:i1]+=rng.uniform(.41,1.)*coverage
    return np.clip(grain,0.,1.4)

def reverse_sheet(out,grain):
    rng=np.random.default_rng(9403);haze=lattice(rng,37);frit=lattice(rng,799)
    base=np.array([.783,.727,.605],np.float32)*(1.+.029*haze+.016*frit-.035*grain)[...,None]
    return material(out,"Unprinted fibre paper",base,.811+.021*frit+.028*grain,.0034*frit+.011*grain,117.)

def print_sheet(out,grain):
    n=2048;rng=np.random.default_rng(88342)
    a=(np.arange(n,dtype=np.float32)+.5)/n
    x=(a[None,:]-.5)*365.;y=(a[:,None]-.5)*111.
    # Physical paper coordinates across the developed leaf, not a top-view photograph.
    haze=lattice(rng,31);dent=lattice(rng,477);fibre=lattice(rng,911)
    longf=.50*lattice(rng,159)+.50*fibre
    cloud=np.clip(.48+haze*.39+.17*dent,0.,1.)
    ink=np.array([.125,.222,.261],np.float32)
    shade=np.array([.218,.352,.372],np.float32)
    base=(ink+(shade-ink)*cloud[...,None])*(1.+.025*fibre[...,None]+.062*grain[...,None])
    tooth=np.zeros((n,n),np.float32)
    def paint(m,c):
        nonlocal base,tooth
        m=np.clip(m,0.,1.).astype(np.float32)
        base=base+(np.asarray(c,np.float32)-base)*m[...,None]
        tooth=np.maximum(tooth,m)
    # Two thin swept stems. The slender secondary veins of each ginkgo bifurcate;
    # no external illustration is sampled.
    def twig(ax,ay,bx,by,cx,cy,rad,col):
        for k in range(70):
            a0=k/70.;a1=(k+1)/70.
            def pt(t):return np.array([(1-t)**2*ax+2*(1-t)*t*bx+t*t*cx,(1-t)**2*ay+2*(1-t)*t*by+t*t*cy])
            p,q=pt(a0),pt(a1);d=q-p
            i0=max(0,int((min(p[0],q[0])-2.2+182.5)/365*n));i1=min(n,int((max(p[0],q[0])+2.2+182.5)/365*n)+1)
            j0=max(0,int((min(p[1],q[1])-2.2+55.5)/111*n));j1=min(n,int((max(p[1],q[1])+2.2+55.5)/111*n)+1)
            if i0>=i1 or j0>=j1:continue
            xs=x[:,i0:i1]-p[0];ys=y[j0:j1,:]-p[1]
            u=np.clip((xs*d[0]+ys*d[1])/(np.dot(d,d)+1e-8),0.,1.)
            dist=np.hypot(xs-u*d[0],ys-u*d[1]);m=np.clip((rad*(1.-.55*a0)-dist)*5.+.5,0.,1.)
            sl=base[j0:j1,i0:i1];sl+= (np.asarray(col)-sl)*m[...,None]
    gold=[.745,.600,.329];sage=[.665,.726,.616];bone=[.867,.813,.666]
    twig(-193,-48,-69,-37,98,29,1.07,gold);twig(-148,-40,-100,2,-72,44,.70,sage)
    def leaf(bx,by,angle,L,c,phase):
        ca,sa=np.cos(angle),np.sin(angle);dx=x-bx;dy=y-by
        u=ca*dx+sa*dy;v=-sa*dx+ca*dy;r=np.hypot(u,v)/L
        q=np.arctan2(u,v);z=np.abs(q)
        wav=.019*np.sin(18*q+phase)+.011*np.sin(31*q-phase)
        notch=.23*np.exp(-((q-.082*np.sin(phase))/.171)**2)
        outer=.967+.08*np.cos(2*q)+wav-notch
        ex=np.clip((1.12+.053*np.sin(3*r+phase)-z)*45*r,0.,1.)
        m=ex*np.clip((outer-r)*50+.5+.22*dent,0.,1.)*np.clip((r-.008)*70,0.,1.)
        # Branching veins: a small offset splits continuously from the parent.
        spread=np.clip((r-.28)*2.8,0.,1.)*.069
        spread2=np.clip((r-.61)*4.3,0.,1.)*.037
        dist=np.full_like(r,1.)
        for shift in (-spread,spread):
            for split in (-spread2,spread2):
                e=np.abs(np.sin((q+.036*np.sin(3*r+phase)-shift-split)*10.6))
                dist=np.minimum(dist,e*r)
        veins=np.exp(-(dist/.047)**2)*np.clip((r-.12)*7,0.,1.)
        cc=np.asarray(c,np.float32)*(1+.044*haze+.025*longf)[...,None]
        # Dry brush leaves irregular pinholes at the very edge.
        grit=np.clip((dent+.21)*.15,0.,.13)
        paint(m*(.91-grit),cc*(1.-.19*veins[...,None]))
    leaves=[(-147,-38,1.07,29,sage,.4),(-123,-36,-.31,32,gold,.7),(-103,-31,-1.0,23,bone,1.4),
            (-86,-22,.53,28,sage,2.5),(-69,-16,-.55,29,gold,2.1),(-42,-7,-.94,24,bone,4.2),
            (-17,1.,-.35,17.1,sage,1.7),(4,7.,-.83,21.4,gold,3.9),(38,16.,-.72,15.2,bone,.4),
            (66,22.,-.43,16.7,sage,2.9),(-108,-11,.78,18.,bone,3.2),(-91,14,.74,20.,gold,.3),
            (103,-25,-.73,15.6,gold,1.8),(144,4,.32,10.8,bone,3.4)]
    for bx,by,ang,L,c,ph in leaves:leaf(bx,by,ang,L,c,ph)
    # Printing guides are a pair of narrow ochre dry-brushed lines inside the edges.
    for yy in (-52.8,-51.7,51.5):
        paint(np.exp(-((y-yy)/(.14 if yy!=-52.8 else .28))**2)*(.76+.10*dent),gold)
    return material(out,"River shadow block print",base,.772+.049*haze+.021*dent-.021*tooth,
        .0022*fibre+.0027*longf+.011*grain+.0038*tooth,117.)

def bamboo(out,guard=False):
    n=2048;rng=np.random.default_rng(3032)
    a=(np.arange(n,dtype=np.float32)+.5)/n;x=a[None,:];y=a[:,None]
    haze=lattice(rng,12);noise=lattice(rng,672)
    phase=x+.006*np.sin(2*np.pi*(x+y))+.0024*haze
    bundles=np.clip((np.sin(2*np.pi*58*phase)*.50+.50)**10,0.,1.)
    grain=(np.sin(2*np.pi*(163*phase+.19*np.sin(6*np.pi*y)))+1.)*.5
    val=1.+.096*haze-.204*bundles-.068*grain+.032*noise
    rgb=np.array([.485,.302,.148] if guard else [.718,.554,.326],np.float32)*val[...,None]
    return material(out,"Roasted bamboo guard" if guard else "Satin split bamboo",rgb,(.356 if guard else .46)+.046*noise+.025*bundles,
                    .0053*bundles+.0018*noise+.0013*grain,23.)
