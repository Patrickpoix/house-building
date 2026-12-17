"""Linden I06 dial geometry: independent calibrated hand lengths and warm printed chapter ring."""
from math import pi,sin,cos
import numpy as np
from instrument_face import Print,GLYPHS,FIELD
FIELD_MM=132.
MAJOR=59.31
MINOR=61.38
CHAPTER=48.1
LABELS=('12','1','2','3','4','5','6','7','8','9','10','11')
def faceprint():
    p=Print();k=FIELD/FIELD_MM
    def line(a,b,w):p.line(np.asarray(a)*k,np.asarray(b)*k,w*k,False)
    for i in range(60):
        a=(2*pi/60)*i;d=np.array((sin(a),cos(a)))
        outer=61.9 if i%5==0 else 62.5
        r=MAJOR if i%5==0 else MINOR
        line(d*r,d*outer,.51 if i%5==0 else .22)
    for i,l in enumerate(LABELS):
        a=2*pi*i/12.;xy=np.array((CHAPTER*sin(a),CHAPTER*cos(a)))
        units=[5.83 if c=='1' else 7.64 for c in l];h=10.2;tracking=.67
        run=-(sum(units)+tracking*(len(l)-1))*.5
        for c,w in zip(l,units):
            for stroke in GLYPHS[c]:
                for u,v in zip(stroke,stroke[1:]):
                    o=np.array((run+(u[0]-.5)*w/7.3,(u[1]-5.)*h*.10))
                    d=np.array((run+(v[0]-.5)*w/7.3,(v[1]-5.)*h*.10))
                    line(xy+o,xy+d,.445)
            run+=w+tracking
    return p
LENGTHS={'hour':42.8,'minute':56.4,'second':61.1}
def hands(value):
    # Input seconds on a physical clock cycle. The hand zero is at noon and is
    # measured in the model's local face plane without trusting renderer framing.
    return dict(hour=pi*2*(value%43200)/43200,minute=pi*2*(value%3600)/3600,
                second=pi*2*(value%60)/60)
