import sys,pickle; sys.path.insert(0,'/home/claude/work')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from simdrive import *
glb,who,clip,out=sys.argv[1:5]; kt=float(sys.argv[5]) if len(sys.argv)>5 else 2.0
g=GLB(glb); ch=Character(g,who)
ai=[i for i,a in enumerate(g.j['animations']) if a['name']==clip][0]; A=Anim(g,ai)
W=world_matrices(g,A,kt,ch.joint_nodes)
caps=body_caps(ch,W,who)
prims=read_prims(g,ch.body_mesh_node,('coat_vc','rib'))
fig,ax=plt.subplots(1,3,figsize=(18,6))
cols={'coat_vc':'tab:brown','rib':'tab:red'}
Hw=W[ch.jn('Hips')]
for d in prims:
    P=skin_vertices(ch,d['POSITION'],d['JOINTS_0'],d['WEIGHTS_0'],W)
    P=(P-Hw[:3,3])@Hw[:3,:3]   # hips-local
    for a,(ix,iy) in zip(ax,((0,1),(2,1),(0,2))):
        a.scatter(P[:,ix],P[:,iy],s=1.5,c=cols[d['matname']],alpha=0.6)
for a,(ix,iy,nx,ny) in zip(ax,((0,1,'x(local, right-left)','y'),(2,1,'z fwd','y'),(0,2,'x','z fwd (top view)'))):
    for A_,B_,r in caps:
        A_=(A_-Hw[:3,3])@Hw[:3,:3]; B_=(B_-Hw[:3,3])@Hw[:3,:3]
        for s in np.linspace(0,1,10):
            p=A_*(1-s)+B_*s; a.add_patch(plt.Circle((p[ix],p[iy]),r,fill=False,color='0.6',lw=0.5))
    a.set_aspect('equal'); a.set_xlabel(nx); a.set_ylabel(ny); a.grid(alpha=0.3)
ax[0].set_xlim(-0.6,0.6); ax[0].set_ylim(-0.7,0.4); ax[1].set_xlim(-0.4,0.8); ax[1].set_ylim(-0.7,0.4); ax[2].set_xlim(-0.6,0.6); ax[2].set_ylim(-0.4,0.8)
plt.tight_layout(); plt.savefig(out,dpi=70)
