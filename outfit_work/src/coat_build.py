import sys, os, pickle
sys.path.insert(0,'/home/claude/work')
from glbops import *
from coat_stage import build_coat, SRC
cachedir='/home/claude/work/cache'
g=GLB(SRC); Wr=Writer(g)
gars={}
for who in ('husband','wife'):
    ch=Character(g,who); gar=build_coat(g,ch)
    reuse={(c,r+1):ch.idx[f'{ch.pre}Cloth_Coat_c{c:02d}_r{r}'] for c in range(16) for r in range(7)}
    install_chain(Wr,ch,gar,reuse)
    # reweight coat prims
    prims=body_prims(Wr,ch)
    for p in prims:
        mat=Wr.j['materials'][p['material']]['name']
        if mat not in ('coat_vc','rib','button'): continue
        V=g.acc(p['attributes']['POSITION']); oJ=g.acc(p['attributes']['JOINTS_0']).astype(np.int64); oW=g.acc(p['attributes']['WEIGHTS_0'])
        J,Wt=gar.weights(V,oJ,oW,ramp=0.05)
        set_prim_skin(Wr,p,J,Wt)
    gars[who]=(ch,gar)
    # clips
    for clip in COUPLE_CLIPS:
        f=f'{cachedir}/coat_{who}_{clip}.pkl'
        if not os.path.exists(f): print('missing',f); continue
        pos,pinw,N=pickle.load(open(f,'rb'))
        q,tr=bake_garment(ch,gar,pos,pinw)
        patch_clip_channels(Wr,ch,clip,gar,q,tr,N)
Wr.save('/home/claude/work/test_coat.glb'); print('saved')
