"""Draws both wall pictures as flat coloured shapes (no image files)."""
import struct,json,math,random,io
from PIL import Image
f=open('podcast_room_plants.glb','rb');f.read(12)
n,_=struct.unpack('<II',f.read(8));j=json.loads(f.read(n));L,_=struct.unpack('<II',f.read(8));b=f.read(L)
random.seed(7);layers=[]
# ---------- tiny drawing toolkit (coordinates = picture pixels, y down) ----------
def poly(c,pts):layers.append((c,pts))
def ellipse(c,x,y,rx,ry,s=32):poly(c,[(x+rx*math.cos(i*6.2832/s),y+ry*math.sin(i*6.2832/s)) for i in range(s)])
def rect(c,x,y,w,h):poly(c,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)])
def line(c,x1,y1,x2,y2,w):
    d=math.hypot(x2-x1,y2-y1) or 1;a,bb=-(y2-y1)/d*w/2,(x2-x1)/d*w/2
    poly(c,[(x1+a,y1+bb),(x2+a,y2+bb),(x2-a,y2-bb),(x1-a,y1-bb)])
def pts(s):return [tuple(map(float,p.split(','))) for p in s.split()]
def shape(c,s):poly(c,pts(s))
def clump(c,x,y,rx,ry,k,sz):
    for _ in range(k):
        a=random.random()*6.28;r=random.random()**.5
        ellipse(c,x+rx*r*math.cos(a),y+ry*r*math.sin(a),sz*random.uniform(.6,1.3),sz*random.uniform(.4,.9),8)

# ---------- picture 1: two veiled figures by a moonlit river ----------
def moonlight():
    for i,c in enumerate(['#0b1130','#0e1638','#121c43','#17244f','#1d2c5a','#243562']):rect(c,0,i*112,1312,112)
    for _ in range(60):ellipse('#c9d4f5',random.uniform(0,1312),random.uniform(0,420),1.6,1.6,6)
    for r,c in [(120,'#1b2857'),(100,'#2b3b70'),(88,'#4a5c96'),(79,'#e8efff')]:ellipse(c,1106,112,r,r,48)
    for x,y,r in [(1085,85,20),(1125,75,13),(1140,125,24),(1085,140,11)]:ellipse('#b9c6e8',x,y,r,r*.8)
    for x,y in [(850,215),(985,240),(1150,285),(1080,360),(900,420),(1240,400),(820,150)]:clump('#2c3b6b',x,y,85,22,14,30)
    for x,y in [(790,570),(880,590),(960,610),(1050,560),(1140,540),(1220,520),(1290,500)]:clump('#0e1734',x,y,70,65,40,22)
    rect('#0e1734',690,590,622,80)
    rect('#16244d',0,660,1312,539)
    for i in range(170):
        y=random.uniform(685,1190);t=(y-660)/539
        line('#2a3c70',(x:=random.uniform(560,1300)),y,x+random.uniform(20,70),y,2+2*t)
    for i in range(230):
        y=random.uniform(678,1185);t=(y-660)/539;w=random.uniform(10,40+60*t)
        x=1045+random.gauss(0,18+40*t)
        line(random.choice(['#8fa5dc','#c3d1f7','#f2f6ff']),x-w/2,y,x+w/2,y,2+3*t)
    for x,y,rx,ry in [(840,732,36,9),(1180,682,62,24),(1270,680,50,18),(795,945,90,30),(1110,1150,90,40),(1260,1162,40,15)]:
        ellipse('#0c1128',x,y,rx,ry);ellipse('#27335c',x-rx*.1,y-ry*.35,rx*.65,ry*.4)
    # left forest and overhanging tree
    for x,y in [(60,480),(170,430),(250,520),(90,600),(220,610)]:clump('#0a1230',x,y,110,110,70,24)
    shape('#05081a','0,330 60,250 200,90 260,0 300,0 225,100 90,260 0,390')
    line('#05081a',150,140,420,90,10);line('#05081a',210,110,330,200,8)
    for x,y in [(80,60),(220,50),(370,60),(500,40),(600,80),(330,170),(120,170),(30,250),(450,95)]:
        clump('#102333',x,y,95,45,30,16);clump('#2b4a55',x,y-8,80,35,10,10)
    # bank
    shape('#0a0e22','0,690 140,700 260,880 500,1050 720,1070 900,1130 960,1199 0,1199')
    for x,y,rx,ry in [(60,760,95,62),(180,750,70,50),(80,860,80,55),(730,1035,55,45),(870,1100,95,40),(520,1105,140,42),(650,1150,100,40)]:
        ellipse('#10152c',x,y,rx,ry);ellipse('#232c4e',x-rx*.12,y-ry*.4,rx*.6,ry*.35)
    # right figure, staff and hand
    shape('#aab1d2','640,168 668,190 684,240 684,300 660,320 700,420 724,500 718,560 704,640 712,760 692,900 697,1088 600,1100 480,1075 440,900 450,600 500,420 545,330 570,290 590,210 612,178')
    for s in ['590,300 570,440 520,620 470,900 540,700 600,470','640,300 650,520 610,800 620,1090 660,780 672,500','690,480 660,640 668,900 692,760 700,600']:shape('#7c84ac',s)
    shape('#c9cfea','612,178 640,170 668,192 682,245 678,290 660,240 640,205 605,200')
    line('#171321',757,310,703,1092,12)
    ellipse('#d9b7ae',740,497,19,17)
    # left figure
    shape('#9ea5c8','428,156 462,170 480,205 470,318 545,300 556,330 500,420 470,520 448,640 428,830 440,1060 360,1065 260,1010 40,985 180,930 262,760 296,560 308,360 330,300 360,240 390,180')
    for s in ['360,300 340,480 300,700 190,930 330,760 385,500','410,320 440,480 400,700 385,1040 430,800 465,520','470,350 540,310 500,400 455,480']:shape('#737ba3',s)
    shape('#c3c9e6','390,180 428,158 462,172 478,210 473,300 460,240 438,190 405,190 370,260')
    # raven and resting hand
    shape('#07060d','482,320 505,285 520,245 548,228 552,212 566,204 580,207 590,216 575,222 572,250 560,285 530,305')
    ellipse('#8b93c0',570,213,3,3,8)
    shape('#d9b7ae','540,305 562,270 590,264 600,272 578,283 598,290 575,300 558,318')
    # grasses
    for _ in range(520):
        x=random.uniform(0,760);y=random.uniform(1060,1199) if x>330 else random.uniform(900,1199)
        line(random.choice(['#0c1a22','#152b30','#22414a']),x,y+30,x+random.uniform(-35,35),y-random.uniform(25,85),4)
    for x,y in [(40,620),(90,560)]:clump('#1d3640',x,y,60,110,45,13)

# ---------- picture 2: portrait in a wheat field (2212 x 1656) ----------
def portrait():
    for i,c in enumerate(['#efeef0','#e8e5e7','#ded9dc']):rect(c,0,i*260,2212,260)
    rect('#d8d3d6',0,700,2212,60)
    # houses
    for x,y,w,h,c in [(0,320,250,340,'#e9e9e6'),(0,545,418,150,'#dedfdb'),(1420,510,400,140,'#c9a27c'),(1880,592,330,150,'#8b6658'),(0,600,440,165,'#d5d4ce'),(1450,645,445,100,'#d8d3c4')]:rect(c,x,y,w,h)
    for x,y,w,h in [(100,445,40,72),(1580,535,110,55),(1620,610,30,30)]:rect('#6f6a6c',x,y,w,h)
    for x,y,w in [(1405,510,420),(1420,585,500),(0,545,418)]:rect('#bfbab5',x,y,w,16)
    for x in range(40,420,66):rect('#c2c1bb',x,630,6,120)
    for x in range(1460,1890,88):rect('#bab4a4',x,655,6,80)
    ellipse('#ffe7a0',1770,603,13,13)
    for x,y in [(320,540),(470,640),(1350,610),(2140,590)]:clump('#7d8074',x,y,55,55,40,14)
    # fields
    rect('#86a356',0,745,2212,911)
    shape('#a58d70','0,990 300,960 340,1060 250,1240 0,1330')
    shape('#9c8467','1500,1230 1800,1360 2080,1520 2000,1656 1550,1500')
    for _ in range(1500):
        x=random.uniform(0,2212);y=random.uniform(770,1650);t=(y-700)/900
        if x<340 and 970<y<1300:continue
        line(random.choice(['#5f8a3a','#76a046','#94b35e','#4f7a35']),x,y,x+random.uniform(-25,25)*t,y-20-70*t,3+5*t)
    for _ in range(150):
        x=random.gauss(470,95);y=random.gauss(905,50)
        line('#6b8c48',x,y,470,1080,3);ellipse('#f4f4ec',x,y,9,8,8)
    # shoulders: light blue kameez
    shape('#a5c3df','0,1425 300,1340 340,1270 500,1185 780,1135 900,1190 1120,1200 1230,1140 1500,1215 1640,1310 1740,1455 2100,1656 1420,1656 1340,1500 1320,1656 560,1656 590,1540 520,1656 0,1656')
    shape('#a5c3df','400,1250 1640,1280 1560,1656 500,1656')
    for s in ['560,1330 640,1480 540,1656 600,1656 690,1490','1400,1330 1320,1470 1350,1656 1385,1656 1380,1480','700,1250 800,1420 940,1520 790,1360','0,1440 420,1500 520,1600 250,1500 0,1480']:shape('#8eaecd',s)
    shape('#c49079','885,1290 1085,1310 965,1478')
    line('#7f9fc0',862,1290,965,1485,14);line('#7f9fc0',1085,1315,965,1485,14);line('#8eaecd',965,1480,930,1656,8)
    for x,y in [(962,1528),(945,1618),(880,1345)]:ellipse('#d7e6f4',x,y,17,19,14)
    # hair behind
    shape('#35211e','720,520 800,440 960,400 1130,420 1240,510 1300,620 1405,725 1340,800 1330,890 1345,940 1270,990 1300,1030 1190,1060 830,1060 730,960 690,960 700,880 640,840 660,780 610,740 650,660 640,590 700,560')
    # ears, face, shading
    ellipse('#b9806a',808,920,34,70);ellipse('#b9806a',1225,915,28,70)
    shape('#d29e85','838,660 1000,600 1170,660 1228,800 1215,960 1170,1080 1080,1170 1000,1195 920,1170 835,1070 800,930 805,780')
    ellipse('#dca98f',1010,760,120,80);ellipse('#dca98f',900,975,55,40);ellipse('#dca98f',1125,970,55,40)
    # eyes and brows
    for x in (912,1108):
        ellipse('#b9826d',x,862,66,34);ellipse('#ece3dd',x,864,45,17);ellipse('#5a4a2c',x,863,19,17);ellipse('#120c0a',x,863,9,9);line('#2b1a16',x-50,856,x,843,9);line('#2b1a16',x,843,x+50,856,9)
    shape('#2b1a16','832,822 885,800 975,826 992,848 900,835 838,832')
    shape('#2b1a16','1035,845 1060,822 1140,808 1190,828 1110,832 1040,856')
    # nose and mouth
    shape('#c08872','990,860 965,960 955,985 990,1002 1005,990 985,975 1000,900')
    ellipse('#dca98f',1015,965,36,30);ellipse('#8e574b',978,990,13,8);ellipse('#8e574b',1045,990,13,8)
    shape('#b87068','935,1060 990,1042 1012,1052 1038,1042 1095,1062 1050,1098 975,1096')
    line('#70403c',940,1063,1090,1065,6)
    # beard and moustache
    shape('#35211e','803,885 835,975 872,1030 915,1100 965,1105 1010,1118 1060,1105 1120,1085 1160,1020 1225,900 1270,990 1235,1090 1190,1170 1105,1240 1060,1310 990,1325 930,1300 860,1230 780,1130 740,1000 795,950')
    ellipse('#35211e',1000,1112,48,17)
    shape('#2b1a16','890,1062 940,1015 1000,1000 1055,1012 1130,1052 1070,1050 1012,1036 950,1045')
    for _ in range(700):
        x=random.uniform(770,1240);y=random.uniform(1120,1300)
        if ((x-1005)/240)**2+((y-1130)/190)**2<1:ellipse(random.choice(['#2b1a16','#46302a']),x,y,10,9,7)
    # front fringe
    shape('#35211e','700,840 660,780 690,640 700,500 790,440 870,420 960,385 1000,410 1100,420 1210,490 1270,590 1400,720 1330,780 1290,800 1250,825 1140,810 1075,780 1070,690 990,685 840,660 815,750 795,870 760,900')
    for _ in range(150):
        x=random.uniform(690,1270);y=random.uniform(440,660);d=random.uniform(50,130)
        mx,my=x+d*.6,y-d*.18
        c=random.choice(['#4b302a','#5b3a30','#2b1a16']);line(c,x,y,mx,my,7);line(c,mx,my,x+d,y+d*.2,5)
    for x,y,a,bb in [(720,520,850,335),(850,440,960,335),(900,420,1010,380),(700,600,630,560),(760,470,700,430),(1180,480,1240,465),(830,400,880,325)]:
        mx,my=(x+a)/2+25,(y+bb)/2-30;line('#35211e',x,y,mx,my,6);line('#35211e',mx,my,a,bb,3)

# ---------- shapes -> 3D triangles ----------
def earclip(p):
    area=sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p)))
    idx=list(range(len(p)));s=1 if area>0 else -1;out=[]
    cr=lambda a,b_,c:s*((b_[0]-a[0])*(c[1]-a[1])-(b_[1]-a[1])*(c[0]-a[0]))
    while len(idx)>3:
        for k in range(len(idx)):
            a,m,c=idx[k-1],idx[k],idx[(k+1)%len(idx)]
            if cr(p[a],p[m],p[c])>0 and not any(min(cr(p[a],p[m],p[q]),cr(p[m],p[c],p[q]),cr(p[c],p[a],p[q]))>=0 for q in idx if q not in(a,m,c)):
                out.append((p[a],p[m],p[c]));del idx[k];break
        else:del idx[0]
    out.append(tuple(p[i] for i in idx));return out
def clip(p,W,H):
    for ax,lim,keep in [(0,0,1),(0,W,-1),(1,0,1),(1,H,-1)]:
        o=[]
        for i,c in enumerate(p):
            a=p[i-1];ia=(a[ax]-lim)*keep>=0;ic=(c[ax]-lim)*keep>=0
            if ia!=ic:
                t=(lim-a[ax])/(c[ax]-a[ax]);o.append((a[0]+t*(c[0]-a[0]),a[1]+t*(c[1]-a[1])))
            if ic:o.append(c)
        p=o
        if not p:break
    return p
data=bytearray(b);mats={}
def mat(h):
    if h not in mats:
        lin=lambda v:v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
        j['materials'].append({'name':'paint_'+h[1:],'doubleSided':True,'extensions':{'KHR_materials_unlit':{}},'pbrMetallicRoughness':{'baseColorFactor':[lin(int(h[i:i+2],16)/255) for i in (1,3,5)]+[1]}})
        mats[h]=len(j['materials'])-1
    return mats[h]
def acc(v):
    while len(data)%4:data.append(0)
    o=len(data)
    for q in v:data.extend(struct.pack('<3f',*q))
    j['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(data)-o,'target':34962})
    j['accessors'].append({'bufferView':len(j['bufferViews'])-1,'componentType':5126,'count':len(v),'type':'VEC3','min':[min(c) for c in zip(*v)],'max':[max(c) for c in zip(*v)]})
    return len(j['accessors'])-1
def build(node,draw,W,H,w,h,name):
    layers.clear();draw()
    done=[];V=[];C=[];top=0
    lin=lambda v:v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    for c,p in layers:
        p=clip(p,W,H)
        if len(p)<3:continue
        xs,ys=zip(*p);bx=(min(xs),min(ys),max(xs),max(ys))
        # a shape only needs to sit above earlier, overlapping shapes of another colour
        lv=max([l+(c2!=c) for l,c2,q in done if q[0]<bx[2] and bx[0]<q[2] and q[1]<bx[3] and bx[1]<q[3]],default=0)
        done.append((lv,c,bx));top=max(top,lv)
        rgb=tuple(lin(int(c[i:i+2],16)/255) for i in (1,3,5))
        for t in earclip(p):
            for x,y in (t[0],t[2],t[1]):V.append((x,y,lv));C.append(rgb)
    V=[(x/W*w-w/2,h/2-y/H*h,lv*min(.0002,.015/max(top,1))) for x,y,lv in V]
    j['meshes'].append({'name':name,'primitives':[{'attributes':{'POSITION':acc(V),'COLOR_0':acc(C)},'material':mat('#ffffff')}]});j['nodes'][node]['mesh']=len(j['meshes'])-1
    print(name,len(done),'shapes',top,'levels')
build(269,moonlight,1312,1199,1.34,1.225,'Drawn_Moonlight')
build(274,portrait,2212,1656,1.2,.9,'Drawn_Portrait')
# ---------- strip the two old photos out of the file ----------
tiny=io.BytesIO();Image.new('RGB',(1,1)).save(tiny,'PNG');tiny=tiny.getvalue()
drop={j['images'][j['textures'][t]['source']]['bufferView']:j['textures'][t]['source'] for t in (1,3)}
out=bytearray()
for i,v in enumerate(j['bufferViews']):
    d=data[v.get('byteOffset',0):][:v['byteLength']]
    if i in drop:d=tiny;j['images'][drop[i]]['mimeType']='image/png'
    while len(out)%4:out.append(0)
    v['byteOffset']=len(out);v['byteLength']=len(d);out.extend(d)
while len(out)%4:out.append(0)
j['buffers'][0]['byteLength']=len(out)
# old unused meshes/materials keep indices valid; point their textures at the 1px image
s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
open('podcast_room_drawn.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(s)+len(out))+struct.pack('<II',len(s),0x4E4F534A)+s+struct.pack('<II',len(out),0x004E4942)+out)
