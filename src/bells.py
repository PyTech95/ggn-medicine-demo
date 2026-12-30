"""The same sine-wave bells as in the page, for the video."""
import json,numpy as np,wave
d=json.load(open('/tmp/mbvg/str.json'));R=44100;N=int((d['T']+.2)*R);o=np.zeros(N+R*6)
NOTE=[1975.5,1760,1568,1480,1318.5,1174.7];PART=[[.5,.5,3.2],[1,.8,2.1],[1.19,.55,1.5],[1.5,.28,1.1],[2,1,1.25],[2.51,.28,.6],[3.01,.32,.5],[4.17,.2,.28]]
for b,t in d['S']:
    i=int(t*R)
    if i<0 or i>=N:continue
    for k,a,l in PART:
        n=int(l*1.25*R);x=np.arange(n)/R;o[i:i+n]+=np.sin(2*np.pi*NOTE[b]/2*k*(1+(b*7%5-2)*.0006)*x)*a*.5*np.exp(-x/(l*1.25)*np.log(a*.5/.0004))*np.minimum(1,x/.004)
o=o[:N];f=int(.6*R);o[-f:]*=np.linspace(1,0,f);o=np.tanh(o/np.abs(o).max()*1.1)*.55
w=wave.open('/tmp/mbvg/b.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(R);w.writeframes((o*32767).astype('<i2').tobytes());print(len(d['S']),'strikes')
