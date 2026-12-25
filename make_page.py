"""Generate a pure CSS sequence of native variable-font glyphs (no JS)."""
from pathlib import Path
root=Path(__file__).parent
scenes=[(0,4,0xe108),(4,9,0xe109),(9,57,0xe10f),(57,63,0xe10e)]
s=[];p=[]
for a,b,ch in scenes:
    start=a*100/63;end=b*100/63
    if ch==0xe10f:
        for k in range(24):s.append(f'{(a+(b-a)*k/24)*100/63:.7f}%{{content:"{chr(0xe120+k)}"}}')
    else:s.append(f'{start:.7f}%{{content:"{chr(ch)}"}}')
    p.append(f'{start:.7f}%{{font-variation-settings:"TIME" 0}}')
    p.append(f'{end-.000001:.7f}%{{font-variation-settings:"TIME" 1}}')
s.append('100%{content:"'+chr(0xe10e)+'"}');p.append('100%{font-variation-settings:"TIME" 1}')
keys='@keyframes sceneSelect{'+''.join(s)+'}@keyframes phase{'+''.join(p)+'}'
main=root/'dist'/'index.html';text=main.read_text()
# The same CSS fallback runs if the portable interpreter fails to initialize.
import re
text=re.sub(r'/\* NATIVE_TIMELINE_START \*/.*?/\* NATIVE_TIMELINE_END \*/','',text,flags=re.S)
# Remove any earlier unmarked generated keys from prototype builds.
text=re.sub(r'@keyframes sceneSelect\{.*?\}@keyframes phase\{.*?\}(?=</style>)','',text,flags=re.S)
text=text.replace('</style>','/* NATIVE_TIMELINE_START */'+keys+'/* NATIVE_TIMELINE_END */</style>');main.write_text(text)
native='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Special Font Edition — native hinting viewer</title><style>@font-face{font-family:Sadie;src:url(skyrim-cinematic.ttf?v=17) format("truetype")}body{background:#000;color:#c4d5e1;font:14px monospace;text-align:center;padding:1em}.glyph{font:normal min(92vw,80vh)/1 Sadie;animation:phase 63s linear 1 forwards}.glyph:before{content:"";animation:sceneSelect 63s step-end 1 forwards}a{color:#d4b47b}'''+keys+'''</style><h1>SKYRIM / SPECIAL FONT EDITION</h1><div>UNOFFICIAL PARODY — PURE NATIVE FONT VIEWER</div><div class=glyph></div><p>This viewer uses only CSS to select the scene glyph and supply its Time axis. Browser must execute native TrueType hints. <a href="index.html">Portable FreeType viewer</a></p>'''
(root/'dist'/'native.html').write_text(native)
