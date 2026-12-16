import sys, os, time, pickle
sys.path.insert(0,'/home/claude/work')
from chains import *
from multiprocessing import Pool
SRC='/home/claude/fraz-narrator-studio/models/couple_studio.glb'
RISE=0.125

def build_coat(g, ch):
    C=16
    old=np.zeros((C,7,3))
    for c in range(C):
        for r in range(7): old[c,r]=ch.bind_pos[ch.jindex[f'{ch.pre}Cloth_Coat_c{c:02d}_r{r}']]
    top=old[:,0].copy(); top[:,1]=ch.hips_ibm[1]+RISE
    P=np.concatenate([top[:,None],old],1)
    cx,cz=ch.hips_ibm[0],ch.hips_ibm[2]
    a=abs(old[0,0,0]-cx); b=abs(old[4,0,2]-cz)
    return ChainGarment(ch,'CoatTop',P,'Spine',(cx,cz),(a,b),sim_kw=dict(bend_v=2e-5,bend_h=2e-5,h_ratio=1.35))

def job(args):
    who,clip,cachedir=args
    g=GLB(SRC); ch=Character(g,who); gar=build_coat(g,ch)
    anims={a['name']:Anim(g,i) for i,a in enumerate(g.j['animations'])}
    pos,pinw,N=simulate_garment(ch,who,gar,anims[clip],cycles=3)
    pickle.dump((pos,pinw,N),open(f'{cachedir}/coat_{who}_{clip}.pkl','wb'))
    return who,clip

if __name__=='__main__':
    cachedir='/home/claude/work/cache'; os.makedirs(cachedir,exist_ok=True)
    clips=sys.argv[1].split(',') if len(sys.argv)>1 else COUPLE_CLIPS
    jobs=[(w,c,cachedir) for w in ('husband','wife') for c in clips if not os.path.exists(f'{cachedir}/coat_{w}_{c}.pkl')]
    t0=time.time()
    if jobs:
        with Pool(min(len(jobs),os.cpu_count())) as p:
            for r in p.imap_unordered(job,jobs): print('sim done',r,'%.0fs'%(time.time()-t0),flush=True)
