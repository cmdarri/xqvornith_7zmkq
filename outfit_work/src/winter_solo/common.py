import os
import sys, numpy as np
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,REPO+'/outfit_work/src')
from gltfkit import GLB
SRC=REPO+'/models/Narator studio 2026-12-19 04-02 PM v3.glb'
def mesh_tris(g, node, mats=None):
    j=g.j; n=[x for x in j['nodes'] if x.get('name')==node][0]
    V=[];T=[];o=0
    for p in j['meshes'][n['mesh']]['primitives']:
        if mats and j['materials'][p['material']]['name'] not in mats: continue
        P=g.acc(p['attributes']['POSITION']); I=g.acc(p['indices']).ravel().astype(int).reshape(-1,3)
        V.append(P);T.append(I+o);o+=len(P)
    return np.concatenate(V),np.concatenate(T)
def raycast(V,T,o,d):
    """first hit distance along d from each origin o (n,3)"""
    A=V[T[:,0]];E1=V[T[:,1]]-A;E2=V[T[:,2]]-A
    out=np.full(len(o),np.inf)
    h=np.cross(d,E2); det=np.sum(E1*h,1); ok=np.abs(det)>1e-15; f=np.where(ok,1/np.where(ok,det,1),0)
    for i,oo in enumerate(o):
        s=oo-A; u=f*np.sum(s*h,1); q=np.cross(s,E1); v=f*(q@d); t=f*np.sum(E2*q,1)
        hit=ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>0)
        if hit.any(): out[i]=t[hit].min()
    return out
def depth_front(V,T,xs,ys,z0=-1.5):
    X,Y=np.meshgrid(xs,ys,indexing='ij'); o=np.stack([X.ravel(),Y.ravel(),np.full(X.size,z0)],1)
    t=raycast(V,T,o,np.array([0,0,-1.0])); return (z0-t).reshape(X.shape)
