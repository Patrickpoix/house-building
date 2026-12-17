"""Join a three-channel glTF clock animation without modifying any buffer data."""
from pathlib import Path
import json,struct,sys
def split(f):
    magic,ver,n,j,t=struct.unpack('<4sIIII',f[:20])
    if (magic,ver,n,t)!=(b'glTF',2,len(f),0x4e4f534a):raise ValueError('Not a plain GLB')
    return json.loads(f[20:20+j]),f[20+j:]
def join(raw):
    g,binchunk=split(raw);expected={'Independent '+x+' hand' for x in ['hour','minute','second']}
    nodes=g['nodes'];seen=set();samplers=[];channels=[];timefields=set()
    for a in g.get('animations',[]):
        if len(a['channels'])!=1 or len(a['samplers'])!=1:raise ValueError('Expected one channel per exported hand')
        c=a['channels'][0];s=a['samplers'][0];name=nodes[c['target']['node']]['name']
        if c['target']['path']!='rotation' or name not in expected or c['sampler']!=0:raise ValueError(c)
        seen.add(name);timefields.add(s['input']);channels.append({**c,'sampler':len(samplers)});samplers.append(s)
    if seen!=expected or len(channels)!=3 or len(timefields)!=1:raise ValueError('Missing portable clock hands or misaligned timebases')
    g['animations']=[dict(name='Linden | synchronized 60-second sweep',channels=channels,samplers=samplers)]
    prev,extra=split(raw)
    b=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode('utf8');b+=b" "*(-len(b)%4)
    dst=struct.pack('<4sIIII',b'glTF',2,20+len(b)+len(binchunk),len(b),0x4e4f534a)+b+binchunk
    post,chunk=split(dst);post['animations']=prev['animations']
    if post!=prev or chunk!=extra:raise ValueError('Non-animation payload changed')
    return dst
def join_new_file(path):
    p=Path(path);a=p.with_suffix('.candidate');data=join(p.read_bytes())
    with a.open('xb') as f:f.write(data)
    a.replace(p)
if __name__=='__main__':
    p,q=map(Path,sys.argv[1:])
    with q.open('xb') as f:f.write(join(p.read_bytes()))
