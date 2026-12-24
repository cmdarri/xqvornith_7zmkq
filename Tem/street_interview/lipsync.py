import numpy as np, wave, json, base64
from scipy.signal import lfilter
from scipy.linalg import solve_toeplitz
w=wave.open('/tmp/work/a.wav'); sr=w.getframerate()
x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float)/32768
FPS=50; hop=sr//FPS; win=int(sr*0.030)
n=int(len(x)/hop)
xp=lfilter([1,-0.97],[1],x)
def formants(fr):
    fr=fr*np.hanning(len(fr))
    r=np.correlate(fr,fr,'full')[len(fr)-1:len(fr)+13]
    if r[0]<1e-9: return None
    try: a=solve_toeplitz(r[:12],r[1:13])
    except Exception: return None
    A=np.concatenate([[1],-a])
    rts=np.roots(A); rts=[z for z in rts if np.imag(z)>0.01]
    fs=[]
    for z in rts:
        f=np.angle(z)*sr/(2*np.pi); bw=-np.log(abs(z))*sr/np.pi
        if 250<f<3600 and bw<450: fs.append(f)
    fs.sort()
    return fs
rms=np.zeros(n);hf=np.zeros(n);voiced=np.zeros(n);F1=np.zeros(n);F2=np.zeros(n)
for i in range(n):
    s=i*hop; fr=x[s:s+win]
    if len(fr)<win: fr=np.pad(fr,(0,win-len(fr)))
    rms[i]=np.sqrt(np.mean(fr**2))
    spec=np.abs(np.fft.rfft(fr*np.hanning(win)))**2; fq=np.fft.rfftfreq(win,1/sr)
    tot=spec.sum()+1e-12; hf[i]=spec[fq>3500].sum()/tot
    d=fr-fr.mean(); ac=np.correlate(d,d,'full')[win-1:]
    lo,hi=int(sr/380),int(sr/70)
    k=np.argmax(ac[lo:hi])+lo
    voiced[i]=1.0 if (ac[0]>1e-7 and ac[k]/ac[0]>0.38) else 0.0
    if rms[i]>0.012:
        f=formants(xp[s:s+win] if len(xp[s:s+win])==win else np.pad(xp[s:s+win],(0,win-len(xp[s:s+win]))))
        if f and len(f)>=2: F1[i],F2[i]=f[0],f[1]
        elif f and len(f)==1: F1[i]=f[0]
db=20*np.log10(rms+1e-6)
ref=np.percentile(db[db>-50],92)
amp=np.clip((db-(ref-32))/32,0,1)           # 0..1 loudness above gate
protos={'aa':(750,1250),'E':(520,1900),'I':(330,2250),'O':(500,900),'U':(340,800)}
out=np.zeros((n,8))  # jaw aa E I O U SS close
for i in range(n):
    a=amp[i]
    if a<0.04: out[i,7]=1; continue
    if voiced[i] and F1[i]>0 and F2[i]>0:
        ws={}
        for k,(f1,f2) in protos.items():
            d=((np.log(F1[i]/f1))/0.28)**2+((np.log(F2[i]/f2))/0.30)**2
            ws[k]=np.exp(-0.5*d)
        tot=sum(ws.values())+1e-9
        for j,k in enumerate(['aa','E','I','O','U']): out[i,1+j]=ws[k]/tot*min(1,a*1.6)
        jaw=np.clip((F1[i]-280)/520,0.12,1.0)
        out[i,0]=a**0.7*(0.35+0.65*jaw)
    elif hf[i]>0.45:
        out[i,6]=min(1,a*2.2); out[i,0]=0.12*a
    else:
        out[i,0]=a**0.8*0.45; out[i,1]=a*0.5
# smoothing: fast attack, slower release
sm=np.zeros_like(out)
for c in range(8):
    v=0
    for i in range(n):
        t=out[i,c]
        v = v+(t-v)*(0.65 if t>v else 0.35)
        sm[i,c]=v
q=np.clip(np.round(sm*255),0,255).astype(np.uint8)
json.dump({'fps':FPS,'n':int(n),'ch':8,'b64':base64.b64encode(q.tobytes()).decode()},open('lip.json','w'))
print(n,'frames; mean jaw',sm[:,0].mean().round(3),'max',sm[:,0].max().round(2))
# quick look at a few times
for t in [0.5,1.5,3.5,4.2,7.5,9.2,10,12,14.5,18,21]:
    i=int(t*FPS); print(t,np.round(sm[i],2),'F',int(F1[i]),int(F2[i]))
