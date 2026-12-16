import json, struct, numpy as np
COMP={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NCOMP={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}
class GLB:
    def __init__(s,path):
        b=open(path,'rb').read()
        magic,ver,length=struct.unpack('<III',b[:12]); off=12
        s.bin=None
        while off<length:
            cl,ct=struct.unpack('<II',b[off:off+8]); data=b[off+8:off+8+cl]; off+=8+cl+0
            if ct==0x4E4F534A: s.j=json.loads(data)
            elif ct==0x004E4942: s.bin=bytearray(data)
        s.nodes=s.j['nodes']
        s.parent={}
        for i,n in enumerate(s.nodes):
            for c in n.get('children',[]): s.parent[c]=i
    def acc(s,i):
        a=s.j['accessors'][i]; bv=s.j['bufferViews'][a['bufferView']] if 'bufferView' in a else None
        dt=COMP[a['componentType']]; nc=NCOMP[a['type']]; cnt=a['count']
        if bv is None: arr=np.zeros((cnt,nc),dt)
        else:
            o=bv.get('byteOffset',0)+a.get('byteOffset',0); stride=bv.get('byteStride',0); isz=np.dtype(dt).itemsize*nc
            if stride and stride!=isz:
                raw=np.frombuffer(s.bin,dtype=np.uint8,count=stride*cnt,offset=o).reshape(cnt,stride)[:,:isz].copy()
                arr=raw.view(dt).reshape(cnt,nc)
            else: arr=np.frombuffer(s.bin,dtype=dt,count=cnt*nc,offset=o).reshape(cnt,nc).copy()
        if a.get('normalized'):
            if dt==np.uint8: arr=arr/255.0
            elif dt==np.uint16: arr=arr/65535.0
            elif dt==np.int16: arr=np.maximum(arr/32767.0,-1)
            elif dt==np.int8: arr=np.maximum(arr/127.0,-1)
        return arr
    def local_trs(s,i):
        n=s.nodes[i]
        t=np.array(n.get('translation',[0,0,0]),float); r=np.array(n.get('rotation',[0,0,0,1]),float); sc=np.array(n.get('scale',[1,1,1]),float)
        if 'matrix' in n:
            m=np.array(n['matrix'],float).reshape(4,4).T
            t=m[:3,3]; sx=np.linalg.norm(m[:3,0:3],axis=0); sc=sx; R=m[:3,:3]/sx; r=mat2quat(R)
        return t,r,sc
def quat2mat(q):
    x,y,z,w=q; 
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def mat2quat(R):
    t=np.trace(R)
    if t>0:
        s=np.sqrt(t+1)*2; w=s/4; x=(R[2,1]-R[1,2])/s; y=(R[0,2]-R[2,0])/s; z=(R[1,0]-R[0,1])/s
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]:
        s=np.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; w=(R[2,1]-R[1,2])/s; x=s/4; y=(R[0,1]+R[1,0])/s; z=(R[0,2]+R[2,0])/s
    elif R[1,1]>R[2,2]:
        s=np.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; w=(R[0,2]-R[2,0])/s; x=(R[0,1]+R[1,0])/s; y=s/4; z=(R[1,2]+R[2,1])/s
    else:
        s=np.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; w=(R[1,0]-R[0,1])/s; x=(R[0,2]+R[2,0])/s; y=(R[1,2]+R[2,1])/s; z=s/4
    q=np.array([x,y,z,w]); return q/np.linalg.norm(q)
def trs2mat(t,r,sc):
    M=np.eye(4); M[:3,:3]=quat2mat(r)*sc; M[:3,3]=t; return M

# ---------- animation / FK helpers ----------
def slerp(q0,q1,t):
    d=np.dot(q0,q1)
    if d<0: q1=-q1; d=-d
    if d>0.9995:
        q=q0+t*(q1-q0); return q/np.linalg.norm(q)
    th=np.arccos(d); s=np.sin(th)
    return (np.sin((1-t)*th)*q0+np.sin(t*th)*q1)/s
class Anim:
    """Sampled TRS tracks of one glTF animation, evaluated at time t -> dict node->(t,r,s)"""
    def __init__(s,g,ai):
        s.g=g; a=g.j['animations'][ai]; s.name=a['name']; s.tr={}
        for ch in a['channels']:
            sm=a['samplers'][ch['sampler']]
            inp=g.acc(sm['input']).ravel(); out=g.acc(sm['output'])
            s.tr[(ch['target']['node'],ch['target']['path'])]=(inp,out,sm.get('interpolation','LINEAR'))
        s.duration=max(v[0][-1] for v in s.tr.values())
    def sample(s,node,path,t,default):
        k=(node,path)
        if k not in s.tr: return default
        inp,out,mode=s.tr[k]
        if t<=inp[0]: return out[0]
        if t>=inp[-1]: return out[-1]
        i=np.searchsorted(inp,t,side='right')-1
        if mode=='STEP': return out[i]
        f=(t-inp[i])/(inp[i+1]-inp[i])
        if path=='rotation': return slerp(out[i],out[i+1],f)
        return out[i]*(1-f)+out[i+1]*f
def world_matrices(g,anim,t,nodes_subset=None,cache_local=None):
    """world matrix for every node (dict) at time t (anim may be None -> bind TRS)"""
    N=g.nodes; W={}
    def get(i):
        if i in W: return W[i]
        t0,r0,s0=g.local_trs(i)
        if anim is not None:
            t0=anim.sample(i,'translation',t,t0); r0=anim.sample(i,'rotation',t,r0); s0=anim.sample(i,'scale',t,s0)
        L=trs2mat(t0,r0,s0); p=g.parent.get(i)
        W[i]=(get(p)@L) if p is not None else L
        return W[i]
    for i in (nodes_subset if nodes_subset is not None else range(len(N))): get(i)
    return W

# ---------- writing ----------
import copy
class Writer:
    """Mutable copy of a GLB: add accessors/bufferViews/images, then save (append-only until repack)."""
    def __init__(s, g):
        s.j = copy.deepcopy(g.j); s.bin = bytearray(g.bin)
    def _align(s):
        while len(s.bin) % 4: s.bin.append(0)
    def add_bufferview(s, data: bytes, target=None):
        s._align(); off = len(s.bin); s.bin += data
        bv = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: bv['target'] = target
        s.j['bufferViews'].append(bv); return len(s.j['bufferViews']) - 1
    def add_accessor(s, arr, typ, comp, target=None, minmax=False, normalized=False):
        arr = np.ascontiguousarray(arr, dtype=COMP[comp])
        n = arr.shape[0]
        bvi = s.add_bufferview(arr.tobytes(), target)
        a = {'bufferView': bvi, 'componentType': comp, 'count': int(n), 'type': typ}
        if normalized: a['normalized'] = True
        if minmax:
            a['min'] = arr.reshape(n, -1).min(0).astype(float).tolist(); a['max'] = arr.reshape(n, -1).max(0).astype(float).tolist()
        s.j['accessors'].append(a); return len(s.j['accessors']) - 1
    def add_image(s, png_bytes, mime='image/png'):
        bvi = s.add_bufferview(png_bytes)
        s.j['images'].append({'bufferView': bvi, 'mimeType': mime}); return len(s.j['images']) - 1
    def save(s, path):
        s._align()
        j = s.j; j['buffers'] = [{'byteLength': len(s.bin)}]
        js = json.dumps(j, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        total = 12 + 8 + len(js) + 8 + len(s.bin)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, total))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(s.bin), 0x004E4942)); f.write(bytes(s.bin))
