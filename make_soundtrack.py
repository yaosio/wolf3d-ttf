"""Original score and procedural effects for Special Font Edition.

The compiler authors note/control events, oscillator tables and initial states.
It never produces PCM. Native TT FDEFs synthesize each sample by advancing
fixed-point phase accumulators, looking up oscillator shapes, interpolating
amplitude envelopes and mixing the voices. A second TTF is an audio bank so
changing the audio clock doesn't rerun the much larger graphics prep program.
"""
from math import sin,cos,pi,tau,exp
from pathlib import Path
import os
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program

RATE=22050
BLOCK=512
SECONDS=63
TOTAL=RATE*SECONDS
BLOCKS=(TOTAL+BLOCK-1)//BLOCK
CYCLE=16384
# Bass, two strings, horn melody, plucked ostinato, low percussion, two ambience effects.
WAVES=(0,1,1,3,2,0,0,0)
VOICES=len(WAVES)
def push(*v):return ['NPUSHW[ ]' if len(v)>8 else 'PUSHW[ ]',*map(str,v)]
def op(s):return [s+'[ ]']
def rd(i):return push(i)+op('RS')
def wr(i):return push(i)+op('SWAP')+op('WS')
def set_(i,e):return e+wr(i)
def add(a,b):return a+b+op('ADD')
def mul(a,b):return a+b+op('MUL')
def program(a):
 p=Program();p.fromAssembly(a);return p
def freq(n):return 440*2**((n-69)/12)
def clamp(x):return max(0,min(1,x))
def fade(t,a,b,attack=.1,release=.25):
 return min(clamp((t-a)/attack),clamp((b-t)/release)) if a<=t<=b else 0
# Original heroic modal adventure theme in compound meter, with a 
# deliberate change in tempo and orchestration at the dragon's entrance.
# Note events are written here; all wave generation and mixing is native.
# Each bar contains six eighth notes; None extends the preceding note.
PROGRESSION=[
 (43,58,62),(48,60,63),(41,57,65),(45,60,64),
 (39,55,63),(43,58,62),(41,57,65),(38,57,66)]
INTRO=[
 (67,None,70,74,None,72),(75,None,72,70,None,67),(69,72,None,65,67,None)]
TRAVEL=[
 (70,None,74,72,None,67),(67,75,None,74,72,None),
 (69,None,72,69,None,67),(65,69,None,72,74,None),
 (75,None,70,67,None,65),(67,70,None,74,72,None),
 (69,None,72,77,None,72),(69,66,None,62,67,None)]
ATTACK_CHORDS=[
 (43,58,62),(46,58,65),(41,57,65),(48,60,63),
 (39,55,63),(38,57,66),(43,58,62),(48,55,64),
 (38,57,66),(43,58,62)]
ATTACK=[
 (74,None,79,77,75,72),(70,74,77,74,None,72),
 (69,72,77,76,72,69),(75,None,79,77,72,None),
 (75,70,72,67,70,75),(74,69,66,69,74,78),
 (79,None,74,77,75,70),(72,76,79,76,72,67),
 (69,74,78,74,69,66),(67,None,70,74,None,67)]
ESCAPE=[
 (67,70,74,72,67,70),(75,None,72,70,67,63),
 (65,69,72,77,72,69),(74,69,66,69,74,None),
 (75,72,70,67,70,75),(74,None,72,70,67,65),
 (69,72,66,62,67,None),(67,None,70,74,72,None)]
OUTRO=[(70,None,74,72,None,67),(75,None,72,70,67,None)]
# A cart travel march, then a galloping 6/8 battle and escape, then reprise.
SECTIONS=[
 (0,9,.5,PROGRESSION,INTRO,'intro'),
 (9,30.6,.45,PROGRESSION,TRAVEL,'travel'),
 (30.6,44,.28,ATTACK_CHORDS,ATTACK,'battle'),
 (44,57,.315,ATTACK_CHORDS,ESCAPE,'escape'),
 (57,63,.5,[(43,58,62),(43,55,67)],OUTRO,'outro')]
def note_gate(age,length,attack=.055,release=.095):
 return min(clamp(age/attack),clamp((length-age)/release)) if 0<=age<length else 0
def control(t):
 if t>=SECONDS or t<0:return [(0,0)]*VOICES
 start,end,eighth,chords,theme,mode=next(q for q in SECTIONS if q[0]<=t<q[1])
 beat=(t-start)/eighth;bar=int(beat//6);slot=int(beat%6);fraction=beat%1
 phase=(beat%6)*eighth;age=fraction*eighth
 root,third,fifth=chords[bar%len(chords)]
 active=mode in ('battle','escape')
 master=fade(t,0,63,.45,1.5)
 edge=min(1,(end-t)/.15,(t-start)/.12)
 barenv=note_gate(phase,min(6*eighth,end-(start+bar*6*eighth)),.08,.12)
 # Strong accented bass and chord stabs during the attack; a quiet 
 # compound-meter pulse while the wagon travels.
 accent=1 if slot in (0,3) else .66 if slot in (2,5) else .44
 basspulse=(.40+.60*note_gate(age,eighth,.021,.1)*accent) if active else .83+.17*sin(phase/eighth*tau/3)
 harmony=(.33+.67*note_gate(age,eighth,.03,.12)*accent) if active else .95
 bassamp=(.16 if active else .11)*barenv*basspulse
 padamp=(.108 if active else .091)*barenv*harmony
 out=[(freq(root),bassamp*master),(freq(third)*(1+.0018*sin(t*tau*4.7)),padamp*master),
      (freq(fifth)*(1+.0024*sin(t*tau*5.1)),padamp*.85*master)]
 notes=theme[bar%len(theme)];k=slot
 while k>0 and notes[k] is None:k-=1
 n=notes[k];tail=k+1
 while tail<6 and notes[tail] is None:tail+=1
 melody_age=(beat%6-k)*eighth
 lead_gate=note_gate(melody_age,(tail-k)*eighth,.035 if active else .06,.065 if active else .13)
 lead=(freq(n or 67),(.182 if active else .135)*lead_gate*edge*master)
 out.append(lead)
 # Moving string/pluck ostinato, varying chord spelling rather than a drone.
 arp=[root+12,fifth,third,fifth,root+24,third] if active else [root+12,fifth,third,root+12,third,fifth]
 pluck=note_gate(age,eighth,.014,.10 if active else .15)*exp(-age/(.17 if active else .24))
 arpamp=.122 if active else .068 if mode=='travel' else .035
 out.append((freq(arp[slot]),arpamp*pluck*edge*master))
 # Low toms play the accents; the pitched percussion is part of the score,
 # separate from the softer environmental effects. No recorded samples.
 drumenv=0
 if active and slot in (0,2,3,5):
  drumenv=min(1,age/.018)*exp(-age/.105)*(1 if slot in (0,3) else .62)
 elif mode in ('travel','intro') and slot in (0,3):
  drumenv=.38*min(1,age/.03)*exp(-age/.13)
 out.append((46+37*exp(-age/.052),.17*drumenv*edge*master))
 # Preserve the softened environmental mix. Instead of a pitched pulse and
 # repeating noise-table tone, effects are envelopes controlling two filtered
 # pseudorandom signals: a low, resonant impact bed and a softer mid-band texture.
 def pulse(age,attack,decay):
  return min(1,age/attack)*exp(-age/decay) if age>=0 else 0
 hit=air=0
 if 9.2<=t<29.5:
  # Irregular paired hoof clops and soft wooden rattle over continuous rolling.
  x=t-9.2+.018*sin(t*tau*.83)
  u=x%.76;v=(x-.18)%.76
  strikes=pulse(u,.025,.090)+.72*pulse(v,.022,.077)
  hit=.032+.105*strikes
  air=.021+.073*strikes
 if 30.4<=t<38.7:
  a=fade(t,30.4,38.7,.55,1.4)
  rasp=.8+.12*sin((t-30.4)*tau*.63)+.08*sin(t*tau*2.3)
  hit=.168*a*rasp
  air=.082*a*rasp
 # Fire is the sound of rushing air and fluttering crackle, not an oscillator.
 if 34<=t<47:
  a=fade(t,34,47,.65,2)
  gust=.78+.15*sin(t*tau*.83)+.07*sin(t*tau*3.1)
  hit=max(hit,.062*a*gust)
  air=max(air,.091*a*gust)
 if 44<=t<57:
  x=t-44+.022*sin(t*tau*.71);u=x%.365
  envelope=pulse(u,.024,.074)
  hit=max(hit,.108*envelope)
  air=max(air,.062*envelope)
 if os.environ.get('SADIE_MUSIC_ONLY'):hit=air=0
 out.extend(((0,hit*master),(0,air*master)))
 return out
# Only the music oscillator shapes remain in the lookup table. Sound
# effects are generated sample by sample, using two independently advancing
# native modular pseudorandom states and low-pass filters.
def shape(i,which):
 a=tau*i/256
 if which==0:return sin(a)
 if which==1:return .79*sin(a)+.14*sin(2*a)+.07*sin(3*a)
 if which==2:return .64*sin(a)+.20*sin(2*a)+.11*sin(3*a)+.05*sin(5*a)
 return .62*sin(a)+.24*sin(2*a)+.10*sin(3*a)+.04*sin(4*a)
prep=[]
for j in range(4):
 for i in range(256):prep+=set_(64+j*256+i,push(round(4096*shape(i,j))))
# Metadata registers 0=point index, 1=mix, 2=block index; voice slots 8+4*v.
# gain is in Q20 so even long low-volume envelope ramps stay smooth.
def voice(v):
 p=8+4*v;d=p+1;g=p+2;dg=p+3
 # sample = table[phase//64] * gainQ20 / 2^20
 # Simplify explicitly: gain>>6 -> Q14; MUL /64, MUL /64, MUL /4.
 lookup=add(mul(rd(p)+op('FLOOR'),push(1)),push(64+WAVES[v]*256))+op('RS')
 sample=mul(mul(mul(lookup,mul(rd(g),push(1))),push(1)),push(16))
 a=set_(1,add(rd(1),sample))
 a+=set_(p,add(rd(p),rd(d)))
 a+=rd(p)+push(CYCLE)+op('GTEQ')+op('IF')+set_(p,rd(p)+push(CYCLE)+op('SUB'))+op('EIF')
 a+=set_(g,add(rd(g),rd(dg)))
 return a

# Native noise register layout: two 14/13-bit PRNG lanes, white, low-band,
# additional low-pass, mid-band, temporary quotient. None touch music state.
S1,S2,WHITE,LOW,BASS,MID,TMP=40,41,42,43,44,45,46
WARM=256
NOISE_FN=0;WARM_FN=1
def mod_update(reg,a,c,m):
 # TT DIV uses fixed-point rounding: correct a possible negative remainder.
 code=set_(reg,add(mul(rd(reg),push(a*64)),push(c)))
 code+=set_(TMP,mul(rd(reg)+push(m)+op('DIV')+op('FLOOR'),push(m)))
 code+=set_(reg,rd(reg)+rd(TMP)+op('SUB'))
 code+=rd(reg)+push(0)+op('LT')+op('IF')+set_(reg,add(rd(reg),push(m)))+op('EIF')
 return code
def filt(reg,source,alpha):
 return set_(reg,add(rd(reg),mul(rd(source)+rd(reg)+op('SUB'),push(alpha))))
noise=mod_update(S1,109,1021,16384)+mod_update(S2,75,0,8191)
# Sum two centered independent random states, normalized to about +/-4096.
noise+=set_(WHITE,mul(rd(S1)+mul(rd(S2),push(128))+op('ADD')+push(16382)+op('SUB'),push(16)))
noise+=filt(LOW,WHITE,5)+filt(BASS,LOW,4)+filt(MID,WHITE,20)
def effect(v):
 g=8+4*v+2;dg=g+1
 if v==6:
  # Three-dimensional woody impact: soft low-pass body plus a little texture.
  lookup=add(mul(rd(BASS),push(320)),mul(rd(MID),push(45)))
 else:
  # Filtered air/grit: no pitched oscillator or abrupt white-noise square tone.
  lookup=mul(rd(MID)+rd(BASS)+op('SUB'),push(165))
 sample=mul(mul(mul(lookup,mul(rd(g),push(1))),push(1)),push(16))
 return set_(1,add(rd(1),sample))+set_(g,add(rd(g),rd(dg)))
def affine_jump(a,c,m,x,n):
 # The compiler jumps PRNG state; it never calculates or stores samples.
 # Inverse jumping seeds the warmup before absolute sample zero.
 if n<0:
  a=pow(a,-1,m);c=(-a*c)%m;n=-n
 aa,cc=1,0
 while n:
  if n&1:aa,cc=(aa*a)%m,(cc*a+c)%m
  a,c=(a*a)%m,(a*c+c)%m;n>>=1
 return (aa*x+cc)%m

# Native sample procedures specialized for active voice masks.
f=push(NOISE_FN)+op('FDEF')+noise+op('ENDF')
f+=push(WARM_FN)+op('FDEF')+(push(NOISE_FN)+op('CALL'))*WARM+op('ENDF')
mask_fn={};block_init=[];phases=[0]*VOICES
for b in range(BLOCKS):
 t=b*BLOCK/RATE;t1=min(SECONDS,(b+1)*BLOCK/RATE)
 c0=control(t);c1=control(t1)
 # Midpoint note frequency and continuous phase, even over block transitions.
 cm=control((t+t1)/2)
 asm=[];mask=0
 for v in range(VOICES):
  p=8+4*v;step=max(0,min(CYCLE-1,round(cm[v][0]*CYCLE/RATE)))
  g0=round(c0[v][1]*1048576);g1=round(c1[v][1]*1048576)
  if max(g0,g1)>0:
   mask|=1<<v
   # Push Q14 and convert to Q20 in the native program.
   asm+=set_(p,push(phases[v]))+set_(p+1,push(step))
   asm+=set_(p+2,mul(push(round(g0/64)),push(4096)))+set_(p+3,push(round((g1-g0)/BLOCK)))
  phases[v]=(phases[v]+step*BLOCK)%CYCLE
 if mask&192:
  first=b*BLOCK-WARM
  asm+=set_(S1,push(affine_jump(109,1021,16384,6179,first)))
  asm+=set_(S2,push(affine_jump(75,0,8191,3511,first)))
  for reg in (LOW,BASS,MID):asm+=set_(reg,push(0))
  asm+=push(WARM_FN)+op('CALL')
 if mask not in mask_fn:
  fn=2+len(mask_fn);mask_fn[mask]=fn
  f+=push(fn)+op('FDEF')+set_(1,push(0))
  if mask&192:f+=push(NOISE_FN)+op('CALL')
  for v in range(VOICES):
   if mask>>v&1:f+=(voice(v) if v<6 else effect(v))
  f+=rd(0)+rd(1)+push(-4096)+op('MAX')+push(4096)+op('MIN')+op('SCFS')
  f+=set_(0,add(rd(0),push(1)))+op('ENDF')
 block_init.append((asm,mask_fn[mask]))
base=2+len(mask_fn)
for b,(asm,sample_fn) in enumerate(block_init):
 f+=push(base+b)+op('FDEF')+asm+set_(3,push(sample_fn))+op('ENDF')
pen=TTGlyphPen(None)
for i in range(BLOCK//4):
 x=(i%16)*40;y=i//16*40
 pen.moveTo((x,y));pen.lineTo((x+2,y));pen.lineTo((x+2,y+2));pen.lineTo((x,y+2));pen.closePath()
g=pen.glyph()
g.program=program(['SVTCA[0]']+set_(0,push(0))+op('GETVARIATION')+push(0)+op('MAX')+push(BLOCKS-1)+op('MIN')+push(base)+op('ADD')+op('CALL')+(rd(3)+op('CALL'))*BLOCK)
fb=FontBuilder(1024,isTTF=True)
fb.setupGlyphOrder(['.notdef','pcm']);fb.setupCharacterMap({0xe200:'pcm'})
fb.setupGlyf({'.notdef':TTGlyphPen(None).glyph(),'pcm':g})
fb.setupHorizontalMetrics({'.notdef':(1024,0),'pcm':(1024,0)})
fb.setupHorizontalHeader(ascent=1024,descent=0)
fb.setupNameTable({'familyName':'Sadie Cinematic Native Sound Bank','styleName':'Regular'})
fb.setupOS2();fb.setupPost();fb.setupFvar(axes=[('TIME',0,0,1,'PCM block')],instances=[]);fb.setupGvar({})
for tag,asm in [('fpgm',f),('prep',prep)]:
 table=newTable(tag);table.program=program(asm);fb.font[tag]=table
fb.font['maxp'].maxStackElements=32;fb.font['maxp'].maxStorage=64+4*256;fb.font['maxp'].maxFunctionDefs=base+BLOCKS
fb.font['maxp'].maxSizeOfInstructions=8192
fb.font.recalcTimestamp=False;fb.font['head'].created=fb.font['head'].modified=3880992000
out=Path(os.environ.get('SADIE_SOUND_OUT',str(Path(__file__).parent/'dist'/'soundtrack.ttf')));fb.save(out)
print(f'{out}: {out.stat().st_size} bytes, {BLOCKS} blocks, {base} native mixer functions, {TOTAL} samples')
