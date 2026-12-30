"""The sound of the video: the same few sine tones as in the browser."""
import json,wave,numpy as np
d=json.load(open('/tmp/opvf/au.json'));R=44100;o=np.zeros(int((d['T']+1)*R))
for t,ks,l,v in d['A']:
    for k in ks:
        f=440*2**((36+12*(k//7)+[0,2,4,5,7,9,11][k%7]-69)/12);n=int((l+.16)*R);x=np.arange(n)/R;e=np.minimum(1,x/.05)*np.minimum(1,(l+.16-x)/.16)
        o[int(t*R):int(t*R)+n]+=v*e*sum(a/2*np.sin(2*np.pi*f*h*(1+(h%3)*.0006)*x) for h,a in((1,1),(2,.45),(3,.22),(4,.2),(6,.07),(8,.06)) if f*h<9000)
for s,g in((.043,.22),(.071,.16),(.113,.11),(.19,.06)):o[int(s*R):]+=g*o[:-int(s*R)]
o*=.55/abs(o).max();w=wave.open('/tmp/opvf/au.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(R);w.writeframes((o*32767).astype('<i2').tobytes())
