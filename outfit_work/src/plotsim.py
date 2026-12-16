import sys,pickle; sys.path.insert(0,'/home/claude/work')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from simdrive import *
g=GLB('/home/claude/fraz-narrator-studio/models/couple_studio.glb')
anims={a['name']:Anim(g,i) for i,a in enumerate(g.j['animations'])}
who,clip,cache,out=sys.argv[1:5]; kt=float(sys.argv[5]) if len(sys.argv)>5 else 2.0
ch=Character(g,who); pos,hips,N=pickle.load(open(cache,'rb'))
k=int(kt*24); P=pos[k]; C=P.shape[0]
W=pose_worlds(ch,anims[clip],kt,1.0); caps=body_caps(ch,W,who)
fig,ax=plt.subplots(1,2,figsize=(14,6))
for a,(ix,iy,xl) in zip(ax,((2,1,'z'),(0,1,'x'))):
    for A,B,r in caps:
        t=np.linspace(0,1,2); 
        for s in np.linspace(0,1,12):
            p=A*(1-s)+B*s; a.add_patch(plt.Circle((p[ix],p[iy]),r,fill=False,color='0.7',lw=0.5))
    for c in range(C):
        col=plt.cm.hsv(c/C); a.plot(P[c,:,ix],P[c,:,iy],'-o',ms=3,color=col,lw=1)
        a.text(P[c,0,ix],P[c,0,iy],str(c),fontsize=6)
    # seat
    sh=0.0 if who=='husband' else 0.98
    if ix==2: a.plot([-2.372,-1.908,-1.908,-2.372,-2.372],[0.53,0.53,0,0,0.53],'k-'); a.plot([-2.41,-2.262,-2.262,-2.41],[1.02,1.02,0.53,0.53],'k-')
    a.axhline(0.012,color='k'); a.set_aspect('equal'); a.set_xlim((-2.6,-1.4) if ix==2 else ((-0.9,0.3) if who=='husband' else (0.1,1.2))); a.set_ylim(-0.02,1.3); a.set_xlabel(xl)
plt.tight_layout(); plt.savefig(out,dpi=80)
