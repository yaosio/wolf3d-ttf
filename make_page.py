"""Build the optional CSS-only native browser renderer, no JavaScript."""
from pathlib import Path
root=Path(__file__).parent
scenes=[(0,4,0xE108),(4,9,0xE109),(9,18,0xE107),(18,23,0xE100),(23,27,0xE101),(27,32,0xE102),(32,36,0xE105),(36,40,0xE104),(40,44,0xE103),(44,49,0xE106)]
selection=[];phase=[]
for a,b,ch in scenes:
    start=a*100/49;end=b*100/49
    selection.append(f'{start:.5f}%{{content:"{chr(ch) if ch else ""}"}}')
    phase.append(f'{start:.5f}%{{font-variation-settings:"TIME" 0}}')
    phase.append(f'{end-.00001:.5f}%{{font-variation-settings:"TIME" {1 if ch else 0}}}')
selection.append('100%{content:"'+chr(0xE107)+'"}')
phase.append('100%{font-variation-settings:"TIME" 1}')
src='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sadie Demoscene — pure font viewer</title>
<style>@font-face{font-family:Sadie;src:url(sadie-demo.ttf?v=9) format("truetype")}*{box-sizing:border-box}body{background:#050a0e;color:#9affb8;font-family:monospace;margin:auto;max-width:960px;padding:16px}
.stage{position:relative;width:100%;height:min(65vw,540px);min-height:280px;display:grid;place-items:center;border:1px solid #245242;background:#070d11}
.intro,.glyph{position:absolute;text-align:center}.intro{animation:intro 49s linear infinite;font-size:clamp(16px,3vw,29px)}
.glyph{font:normal min(65vw,480px)/1 Sadie;animation:phase 49s linear infinite}
.glyph:before{content:"";animation:sceneSelect 49s step-end infinite}
@keyframes intro{0%,21.42856%{opacity:0}21.42857%,26.19046%{opacity:1}26.19048%,100%{opacity:0}}
@keyframes sceneSelect{''' + ''.join(selection)+'''}
@keyframes phase{'''+''.join(phase)+'''}</style><h1>SPECIAL FONT EDITION / PURE FONT VIEWER</h1>
<div class="stage"><div class=intro></div><div class=glyph></div></div>
<p>CSS supplies the time axis and selects the glyph. All effect geometry is native TrueType code. If your browser ignores native hinting, use the portable FreeType viewer instead.</p><p><a href="index.html">Portable viewer</a> • <a href="sadie-demo.ttf?v=9" download="sadie-demo.ttf">Download font</a></p></html>'''
(root/'dist'/'native.html').write_text(src)
# Keep built-in/native mode in the main viewer on the same clock.
p=root/'dist'/'index.html';s=p.read_text()
a=s.index('@keyframes intro');b=s.index('.controls{',a)
n=src.index('@keyframes intro');m=src.index('</style>',n)
s=s[:a]+src[n:m]+'\n'+s[b:]
s=s.replace('.intro{font-size:clamp(14px,3.2vw,29px);animation:intro 17s linear infinite}', '.intro{font-size:clamp(14px,3.2vw,29px);animation:intro 49s linear infinite}')
s=s.replace('.glyph{font:normal min(65vw,480px)/1 Sadie;animation:visible 17s step-end infinite}', '.glyph{font:normal min(65vw,480px)/1 Sadie;animation:phase 49s linear infinite}')
s=s.replace('.glyph:before{content:"A";animation:frames 17s step-end infinite}', '.glyph:before{content:"'+chr(0xE107)+'";animation:sceneSelect 49s step-end infinite}')
s=s.replace('animation:intro 17s linear infinite','animation:intro 49s linear infinite')
p.write_text(s)
