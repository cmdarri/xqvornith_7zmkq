"""Build models/couple_studio_outfits.glb : both characters, classic + new outfit each."""
import time, sys, os
t0 = time.time()
from build import *
import classic, wife_granny, husband_parka, husband_overcoat, wife_wintercoat
dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'models', 'couple_studio_outfits.glb')
chars = {}; allparts = []; reuse = []
for who in ('husband', 'wife'):
    ch, ps, keep = classic.parts(who); chars[who] = ch; allparts += ps; reuse.append((who, 'classic', f'Classic_{who}', keep))
_, ps = wife_granny.parts(); allparts += ps
_, ps = husband_parka.parts(); allparts += ps
_, ps = husband_overcoat.parts(); allparts += ps
_, ps = wife_wintercoat.parts(); allparts += ps
b = Builder(chars)
for who, o, name, keep in reuse: b.reuse_prims(who, o, name, keep)
for p in allparts: b.add_part(p)
ch = chars['husband']
b.reuse_prims('husband', 'parka', 'Parka_Hands', [p for p in g.j['meshes'][g.nodes[ch.body_mesh_node]['mesh']]['primitives'] if g.j['materials'][p['material']]['name'] == 'skin'])
b.clone_part('husband', 'overcoat', 'Classic_husband_trousers', 'Overcoat_Trousers')
b.clone_part('wife', 'wintercoat', 'Classic_wife_trousers', 'Wintercoat_Trousers')
b.finish(dst, drop_bones=('Cloth_Coat',))
print('%s  %.1f MB  %.0fs' % (dst, os.path.getsize(dst) / 1e6, time.time() - t0))
