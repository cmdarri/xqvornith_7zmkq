import sys; sys.path.insert(0,'/home/claude/work')
from simdrive import *
def penetration(glbpath, who, clip, t, mats=('coat_vc','rib'), verbose=True, prim_nodes=None):
    g=GLB(glbpath); ch=Character(g,who)
    ai=[i for i,a in enumerate(g.j['animations']) if a['name']==clip][0]; A=Anim(g,ai)
    names=list(BODY_JOINTS)+EXTRA_JOINTS
    nodes=[ch.idx[ch.pre+n] for n in names]
    # include cloth bone nodes too (all skin joints)
    W=world_matrices(g,A,t,ch.joint_nodes)
    caps=body_caps(ch,W,who)
    prims=read_prims(g,ch.body_mesh_node,mats)
    res=[]
    for d in prims:
        P=skin_vertices(ch,d['POSITION'],d['JOINTS_0'],d['WEIGHTS_0'],W)
        worst=np.zeros(len(P))
        for (A_,B_,r) in caps[:2]+caps[4:6]:
            AB=B_-A_; tt=np.clip(((P-A_)@AB)/(AB@AB),0,1); q=A_+tt[:,None]*AB; dist=np.linalg.norm(P-q,axis=1)
            worst=np.maximum(worst,r-dist)
        res.append((d['matname'],P,worst))
        if verbose: print(' %-8s verts %5d  max depth %.3f  >5mm: %4d  >15mm: %4d'%(d['matname'],len(P),worst.max(),(worst>0.005).sum(),(worst>0.015).sum()))
    return res
if __name__=='__main__':
    penetration(sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]))
