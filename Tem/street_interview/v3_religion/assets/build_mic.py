"""Handheld reporter microphone -> GLB.  Metres, origin = centre of the grip, +Y towards the mic head.
Parts: foam windscreen, chrome collar, 'CmDarri' flag cube, chrome neck, rubber handle with grip rings, chrome end cap + cable boot."""
import numpy as np, json, struct, io, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

rng=np.random.default_rng(7)
class Mesh:
    def __init__(s): s.P=[];s.N=[];s.U=[];s.I=[]
    def add(s,P,N,U,I):
        o=sum(len(p) for p in s.P); s.P.append(np.asarray(P,np.float32)); s.N.append(np.asarray(N,np.float32)); s.U.append(np.asarray(U,np.float32)); s.I.append(np.asarray(I,np.uint32)+o)
    def arr(s): return np.concatenate(s.P),np.concatenate(s.N),np.concatenate(s.U),np.concatenate(s.I)

def lathe(profile, seg=48, uscale=1.0, flip=False):
    """profile: list of (r,y) bottom->top. smooth normals from profile tangent."""
    pr=np.array(profile,float); n=len(pr)
    # profile tangent -> outward normal (dy,-dr) rotated
    t=np.zeros_like(pr)
    t[1:-1]=pr[2:]-pr[:-2]; t[0]=pr[1]-pr[0]; t[-1]=pr[-1]-pr[-2]
    nr=t[:,1]; ny=-t[:,0]; L=np.hypot(nr,ny)+1e-12; nr/=L; ny/=L
    arc=np.concatenate([[0],np.cumsum(np.hypot(*(pr[1:]-pr[:-1]).T))]); arc/=max(arc[-1],1e-9)
    P=[];N=[];U=[]
    for j in range(seg+1):
        a=2*math.pi*j/seg; c,s_=math.cos(a),math.sin(a)
        for i in range(n):
            P.append([pr[i,0]*c,pr[i,1],pr[i,0]*s_]); N.append([nr[i]*c,ny[i],nr[i]*s_]); U.append([j/seg*uscale,arc[i]])
    I=[]
    for j in range(seg):
        for i in range(n-1):
            a=j*n+i;b=(j+1)*n+i;c=(j+1)*n+i+1;d=j*n+i+1
            I+= [a,c,b,a,d,c] if not flip else [a,b,c,a,c,d]
    return P,N,U,I

def sharp(profile_pts):  # make hard edges by duplicating points (zero-length segment would break tangent) -> nudge
    return profile_pts

def box(cx,cy,cz,sx,sy,sz,uvs):
    """uvs: dict face->(u0,v0,u1,v1)"""
    hx,hy,hz=sx/2,sy/2,sz/2
    faces={'+x':([(hx,-hy,hz),(hx,-hy,-hz),(hx,hy,-hz),(hx,hy,hz)],(1,0,0)),
           '-x':([(-hx,-hy,-hz),(-hx,-hy,hz),(-hx,hy,hz),(-hx,hy,-hz)],(-1,0,0)),
           '+z':([(-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)],(0,0,1)),
           '-z':([(hx,-hy,-hz),(-hx,-hy,-hz),(-hx,hy,-hz),(hx,hy,-hz)],(0,0,-1)),
           '+y':([(-hx,hy,hz),(hx,hy,hz),(hx,hy,-hz),(-hx,hy,-hz)],(0,1,0)),
           '-y':([(-hx,-hy,-hz),(hx,-hy,-hz),(hx,-hy,hz),(-hx,-hy,hz)],(0,-1,0))}
    P=[];N=[];U=[];I=[]
    for k,(v,n) in faces.items():
        u0,v0,u1,v1=uvs[k]; o=len(P)
        for (x,y,z),(uu,vv) in zip(v,[(u0,v1),(u1,v1),(u1,v0),(u0,v0)]):
            P.append([cx+x,cy+y,cz+z]);N.append(n);U.append([uu,vv])
        I+=[o,o+1,o+2,o,o+2,o+3]
    return P,N,U,I

# ---------------- textures ----------------
def png(img):
    b=io.BytesIO(); img.save(b,'PNG'); return b.getvalue()
# foam: porous noise -> base colour + normal map
S=512
def noise(sz,scale):
    g=rng.random((sz//scale+2,sz//scale+2)).astype(np.float32)
    im=Image.fromarray((g*255).astype(np.uint8)).resize((sz,sz),Image.BICUBIC); return np.asarray(im,np.float32)/255
h=0.55*noise(S,16)+0.3*noise(S,6)+0.15*noise(S,2)
h=(h-h.min())/(h.max()-h.min())
base=np.stack([34+h*26,34+h*26,37+h*28],-1).clip(0,255).astype(np.uint8)
gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0)
nrm=np.stack([-gx*7,-gy*7,np.ones_like(h)],-1); nrm/=np.linalg.norm(nrm,axis=-1,keepdims=True)
nimg=((nrm*0.5+0.5)*255).astype(np.uint8)
foam_tex=png(Image.fromarray(base)); foam_nrm=png(Image.fromarray(nimg))
# flag label
F=512; im=Image.new('RGB',(F,F),(14,20,28)); d=ImageDraw.Draw(im)
d.rectangle([0,0,F,26],fill=(31,185,170)); d.rectangle([0,F-26,F,F],fill=(31,185,170))
d.rectangle([0,26,F,36],fill=(240,190,70))
try: fnt=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',100); sm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',46)
except Exception: fnt=sm=ImageFont.load_default()
def ctext(y,t,f,fill):
    w=d.textlength(t,font=f); d.text(((F-w)/2,y),t,font=f,fill=fill)
ctext(150,'CmDarri',fnt,(255,255,255)); ctext(310,'STREET INTERVIEW',sm,(240,190,70))
flag_tex=png(im)

# ---------------- geometry ----------------
parts={}   # name -> (Mesh, material)
def part(name,mat):
    parts[name]=(Mesh(),mat); return parts[name][0]

# handle (rubber): bottom -> top, with grip rings
h_prof=[(0.0,-0.098),(0.0100,-0.098),(0.0125,-0.095),(0.0135,-0.090),(0.0140,-0.080)]
y=-0.080
rings=[-0.070,-0.056,-0.042,-0.028,-0.014,0.000,0.014]
for ry in rings:
    h_prof+=[(0.0144,ry-0.0045),(0.0152,ry-0.0025),(0.0156,ry),(0.0152,ry+0.0025),(0.0144,ry+0.0045)]
h_prof+=[(0.0146,0.024),(0.0148,0.030)]
part('handle','rubber').add(*lathe(h_prof,40))
# end cap chrome + cable boot
cap=[(0.0,-0.108),(0.0122,-0.108),(0.0136,-0.1055),(0.0140,-0.100),(0.0138,-0.094),(0.0128,-0.0935)]
part('endcap','chrome').add(*lathe(cap,40))
boot=[(0.0,-0.134),(0.0042,-0.134),(0.0050,-0.130),(0.0058,-0.120),(0.0085,-0.112),(0.0100,-0.108)]
part('boot','rubber').add(*lathe(boot,24))
# chrome ring accents on handle
for ry,r in [(-0.088,0.0141),(0.0305,0.0150)]:
    part('ring','chrome').add(*lathe([(r-0.0006,ry-0.0030),(r+0.0004,ry-0.0030),(r+0.0010,ry-0.0020),(r+0.0010,ry+0.0020),(r+0.0004,ry+0.0030),(r-0.0006,ry+0.0030)],40))
# neck (chrome) through the flag
neck=[(0.0146,0.028),(0.0150,0.034),(0.0152,0.044),(0.0142,0.062),(0.0140,0.100)]
part('neck','chrome').add(*lathe(neck,36))
# flag cube (rounded by a shallow inset on the top/bottom)
cube=part('flag_cube','flag_black')
cube.add(*box(0,0.072,0,0.0500,0.0440,0.0500,{k:(0.97,0.97,0.99,0.99) for k in ['+x','-x','+z','-z','+y','-y']}))
side=part('flag_sides','flag')
# sides only (no top/bottom): reuse box faces for +x,-x,+z,-z with full texture
full=(0.0,0.0,1.0,1.0)
bx=box(0,0.072,0,0.0502,0.0442,0.0502,{k:full for k in ['+x','-x','+z','-z','+y','-y']})
# drop the +y/-y quads (last 8 verts / 12 idx)
Pb,Nb,Ub,Ib=bx; side.add(Pb[:16],Nb[:16],Ub[:16],Ib[:24])
# collar under the foam
collar=[(0.0150,0.092),(0.0205,0.094),(0.0222,0.0975),(0.0226,0.101),(0.0222,0.1045),(0.0205,0.1065),(0.0170,0.1070)]
part('collar','chrome').add(*lathe(collar,40))
# foam windscreen: oval ball, open at the bottom, fits over a metal grille (grille not visible)
ball=[];cy=0.134;R=0.0385;sy=1.12
for i in range(0,31):
    a=math.radians(-62+i*(62+90)/30)   # from below-front up to the pole
    ball.append((R*math.cos(a)+0.0001,cy+R*sy*math.sin(a)))
ball=[(0.0225,0.104)]+[b for b in ball if b[1]>0.1055]
ball[-1]=(0.0,ball[-1][1])
part('foam','foam').add(*lathe(ball,48,uscale=5.0))
# thin metal grille ring peeking out under the foam
part('grille','chrome').add(*lathe([(0.0200,0.1000),(0.0262,0.1040),(0.0285,0.1100),(0.0290,0.1130)],36))

# ---------------- glTF writer ----------------
mats=[
 dict(name='rubber',pbrMetallicRoughness=dict(baseColorFactor=[0.035,0.035,0.04,1],metallicFactor=0.0,roughnessFactor=0.62)),
 dict(name='chrome',pbrMetallicRoughness=dict(baseColorFactor=[0.78,0.80,0.83,1],metallicFactor=1.0,roughnessFactor=0.22)),
 dict(name='foam',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0.0,roughnessFactor=1.0),normalTexture=dict(index=1,scale=1.0)),
 dict(name='flag',pbrMetallicRoughness=dict(baseColorTexture=dict(index=2),metallicFactor=0.0,roughnessFactor=0.45)),
 dict(name='flag_black',pbrMetallicRoughness=dict(baseColorFactor=[0.03,0.04,0.05,1],metallicFactor=0.0,roughnessFactor=0.5)),
]
mi={m['name']:i for i,m in enumerate(mats)}
bin_=bytearray(); bvs=[];accs=[];meshes=[];nodes=[];images=[]
def bv(data,target=None):
    while len(bin_)%4: bin_.append(0)
    o=len(bin_); bin_.extend(data); d=dict(buffer=0,byteOffset=o,byteLength=len(data))
    if target: d['target']=target
    bvs.append(d); return len(bvs)-1
for name,(m,mat) in parts.items():
    P,N,U,I=m.arr()
    a=[]
    for arr,typ,comp,tgt in [(P,'VEC3',5126,34962),(N,'VEC3',5126,34962),(U,'VEC2',5126,34962)]:
        b=bv(arr.astype('<f4').tobytes(),tgt); acc=dict(bufferView=b,componentType=comp,count=len(arr),type=typ)
        if arr is P: acc['min']=P.min(0).tolist();acc['max']=P.max(0).tolist()
        accs.append(acc); a.append(len(accs)-1)
    b=bv(I.astype('<u4').tobytes(),34963); accs.append(dict(bufferView=b,componentType=5125,count=len(I),type='SCALAR')); ai=len(accs)-1
    meshes.append(dict(name=name,primitives=[dict(attributes=dict(POSITION=a[0],NORMAL=a[1],TEXCOORD_0=a[2]),indices=ai,material=mi[mat])]))
    nodes.append(dict(name=name,mesh=len(meshes)-1))
for d in (foam_tex,foam_nrm,flag_tex):
    images.append(dict(bufferView=bv(d),mimeType='image/png'))
root=dict(name='mic_reporter_handheld',children=list(range(len(nodes))),extras=dict(grip_centre='origin',head_centre_y=0.134,length_m=0.275))
nodes.append(root)
gl=dict(asset=dict(version='2.0',generator='fraz street interview mic builder'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=meshes,materials=mats,
        accessors=accs,bufferViews=bvs,buffers=[dict(byteLength=len(bin_))],images=images,
        textures=[dict(source=0,sampler=0),dict(source=1,sampler=0),dict(source=2,sampler=0)],
        samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)])
js=json.dumps(gl,separators=(',',':')).encode()
while len(js)%4: js+=b' '
while len(bin_)%4: bin_.append(0)
out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bin_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bin_),b'BIN\0')+bytes(bin_)
open('M151_props_handheld_reporter_microphone_foam_windscreen_cmdarri_flag.glb','wb').write(out)
tri=sum(len(m.arr()[3]) for m,_ in parts.values())//3
print('bytes',len(out),'tris',tri)
Image.open(io.BytesIO(flag_tex)).save('flag_preview.png')
