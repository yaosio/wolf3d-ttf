"""Measure native sound bank revisions from verifier-produced signed 16-bit PCM.
Usage: python experiments/compare_audio.py old_mix.pcm new_mix.pcm old_music.pcm new_music.pcm
Music-only v18: SADIE_MUSIC_ONLY=1 SADIE_SOUND_OUT=/tmp/music.ttf python make_soundtrack.py
For v17, build the historical make_soundtrack.py with its two effects' gains set to zero.
"""
import numpy as np,sys
old,new,m0,m1=[np.fromfile(p,dtype=np.int16).astype(float) for p in sys.argv[1:]]
assert len(old)==len(new)==len(m0)==len(m1)==63*22050
assert np.array_equal(m0,m1),'Music changed'
def stats(a):
 f=np.fft.rfftfreq(len(a),1/22050);s=abs(np.fft.rfft(a*np.hanning(len(a))))**2
 rms=lambda v: np.sqrt(np.mean(v*v))
 return tuple(round(float(x),1) for x in (rms(a),rms(np.diff(a)),100*s[f>2500].sum()/s.sum()))
print('Music-only PCM exactly matches.')
for lo,hi,label in [(9,29,'cart'),(30,39,'dragon'),(39,44,'fire'),(44,57,'footsteps')]:
 a=slice(lo*22050,hi*22050)
 print(label,'RMS, difference RMS, high-frequency energy %:',stats((old-m0)[a]),stats((new-m1)[a]))
