from pathlib import Path
from string import ascii_uppercase, ascii_lowercase
def keys(frames,start,end):
 return '\n'.join(f'{start+(end-start)*i/len(frames):.5f}%{{content:"{c}";}}' for i,c in enumerate(frames))
frames=ascii_uppercase+ascii_lowercase
p=Path(__file__).parent/'dist'/'native.html'
p.write_text('''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sadie Demoscene — a scene inside a font</title>
<style>
@font-face{font-family:Sadie;src:url(sadie-demo.ttf?v=3) format("truetype");font-display:block}
*{box-sizing:border-box}body{margin:0;background:#050a0e;color:#9affb8;font-family:ui-monospace,monospace}
main{max-width:960px;margin:auto;padding:16px}
header{display:flex;justify-content:space-between;align-items:center;color:#65c88b;font-size:12px;letter-spacing:.16em;padding:12px 0;border-bottom:1px solid #245242}
.stage{position:relative;width:100%;height:min(70vw,540px);min-height:280px;display:grid;place-items:center;background:radial-gradient(ellipse,#071b17,#020609 72%);border:1px solid #245242;border-radius:6px;overflow:hidden;margin-top:20px}
.stage:after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,transparent 0 3px,rgba(0,0,0,.1) 3px 4px)}
.intro,.glyph{position:absolute;text-align:center}
.intro{font-size:clamp(14px,3.2vw,29px);animation:intro 17s linear infinite}
.glyph{font:normal min(65vw,480px)/1 Sadie;animation:visible 17s step-end infinite}
.glyph:before{content:"A";animation:frames 17s step-end infinite}
@keyframes intro{0%,5%{opacity:0}14%,23%{opacity:1}18%,100%{opacity:0}}
@keyframes visible{0%,17%{opacity:0}18%,99%{opacity:1}100%{opacity:0}}
@keyframes frames{''' + keys(ascii_uppercase,18,47)+keys(ascii_lowercase,47,71)+keys("".join(chr(0xe000+i) for i in range(32)),71,100)+'''100%{content:"a"}}
.controls{display:flex;gap:12px;flex-wrap:wrap;padding:16px 0;font-size:12px}
a{color:#b7ffec}p{color:#94b6b5;font-size:13px;line-height:1.6}
input{display:block;width:100%;font:normal 80px/1 Sadie;background:#091519;color:#9affb8;border:1px solid #245242;border-radius:4px;padding:8px}
small{color:#79ab9d}
</style></head><body><main>
<header><span>SADIE / TTF DEMOSCENE</span><span>EXPERIMENT 001</span></header>
<section class="stage" aria-label="Autoplay 3D font demo"><div class="intro">IN THE BEGINNING,<br>THERE WAS TEXT...</div><div class="glyph" aria-hidden="true"></div></section>
<div class="controls"><a href="sadie-demo.ttf" download>DOWNLOAD TTF</a><a href="https://github.com/yaosio/wolf3d-ttf">SOURCE CODE</a><a href="preview.png">VERIFIED NATIVE RENDER</a></div>
<p>All 3D geometry is calculated by native TrueType bytecode. CSS only chooses which glyph to display and when. No JavaScript or WebAssembly. If your browser disables font hinting, you will see an intentional dot-grid placeholder instead of 3D geometry.</p>
<label for=try>TYPE GLYPHS MANUALLY (A–Z text, a–z torus, 1–9 city, 0 control)</label><input id=try value="Ad" autocapitalize=off spellcheck=false>
<small>Prototype 01 • independent FreeType verification passed.</small></main></body></html>''')
