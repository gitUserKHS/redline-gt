import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.io import wavfile; from scipy.signal import spectrogram, welch
fs=['engine0','engine1','engine2','passby','ambient','sfx','music_menu','music_race']; fig,ax=plt.subplots(4,2,figsize=(18,18))
for a,f in zip(ax.flat,fs):
    sr,d=wavfile.read(f+'.wav'); d=d.astype(float)/32768; m=d.mean(1)
    fr,t,S=spectrogram(m,sr,nperseg=4096,noverlap=3072); mx=4000 if 'engine' in f or f=='passby' else 12000; k=fr<mx
    a.pcolormesh(t,fr[k],10*np.log10(S[k]+1e-12),vmin=-95,vmax=-35,cmap='magma',shading='auto'); a.set_title(f)
fig.tight_layout(); fig.savefig('../shots/spec.png',dpi=60)
def bands(x,sr):
    f,p=welch(x,sr,nperseg=8192); e=[(20,120),(120,300),(300,800),(800,2000),(2000,5000),(5000,16000)]; tot=p.sum(); return ' '.join(f'{100*p[(f>=a)&(f<b)].sum()/tot:4.0f}' for a,b in e)
print('대역 비율(%) 20-120 120-300 300-800 800-2k 2k-5k 5k+')
for f in ('engine0','engine1','engine2'):
    sr,d=wavfile.read(f+'.wav'); m=d.mean(1)/32768; 
    for n,a,b in (('공회전',.3,1.9),('가속 고회전',7,9.8),('감속',10.5,13)): x=m[int(a*sr):int(b*sr)]; print(f,n,'rms %.3f'%np.sqrt((x**2).mean()),bands(x,sr))
sr,d=wavfile.read('ambient.wav'); m=d.mean(1)/32768
for i,n in enumerate(['바람+노면','스키드','연석','자갈','잔디','벽긁힘','비','관중']): x=m[int((i*3+.6)*sr):int((i*3+2.9)*sr)]; print(n,'rms %.3f'%np.sqrt((x**2).mean()),bands(x,sr))
sr,d=wavfile.read('sfx.wav'); m=d.mean(1)/32768
for i,n in enumerate('MOVE OK BACK BEEP GO HIT HITHARD SHIFT POP LAP BEST WIN REWIND SHUTTER'.split()): x=m[int(i*1.4*sr):int((i*1.4+1.4)*sr)]; print(n,'peak %.2f'%np.abs(x).max(),end=' | ')
for f in ('music_menu','music_race','music_result'): sr,d=wavfile.read(f+'.wav'); print('\n'+f,bands(d.mean(1)/32768,sr),end='')
