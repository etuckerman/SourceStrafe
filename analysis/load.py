import json,sys,numpy as np
def load(path):
    parts={'ticks':[],'keys':[],'mouse':[]};strides={}
    for line in open(path):
        line=line.strip()
        i=line.find('{')
        if i<0: continue
        try: o=json.loads(line[i:])
        except Exception: continue
        d=o.get('data',o)
        if 'kind' not in d: continue
        parts[d['kind']].append((o['id'],d['data']));strides[d['kind']]=d['stride']
    out={}
    for k,v in parts.items():
        v.sort()
        arr=np.array([float(x) for _,s in v for x in s.split(',') if x!=''])
        out[k]=arr.reshape(-1,strides[k])
    return out
if __name__=='__main__':
    d=load(sys.argv[1])
    for k,v in d.items(): print(k,v.shape,v[:3].tolist())
