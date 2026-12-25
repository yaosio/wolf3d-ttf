"""Bundle the exact TTF and pinned stock FreeType assets into one offline HTML.
Run npm install first, or pass the unpacked freetype-wasm package directory.
Only imports/data delivery are changed, not the interpreter or graphics.
"""
import base64, gzip, json, sys, zipfile, re
from pathlib import Path
ROOT=Path(__file__).parent
DIST=ROOT/'dist'
VENDOR=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'node_modules/@zkl2333/freetype-wasm'
def packed(path):return base64.b64encode(gzip.compress(path.read_bytes(),mtime=0)).decode()
def literal(path):return json.dumps(path.read_text())
font=packed(DIST/'skyrim-cinematic.ttf')
sound=packed(DIST/'soundtrack.ttf')
js=(DIST/'host.mjs').read_text()
start=js.index('import initFreeType')
end=js.index('\n',start)
bootstrap=f'''const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const unpack=async s=>new Uint8Array(await new Response(new Blob([bytes(s)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
const moduleURL=s=>URL.createObjectURL(new Blob([s],{{type:'text/javascript'}}));
const vmURL=moduleURL({literal(VENDOR/'dist/freetype.mjs')});
const offsetsURL=moduleURL({literal(VENDOR/'dist/offsets.mjs')});
const wrapper={literal(VENDOR/'dist/index.mjs')}.replace('"./offsets.mjs"',JSON.stringify(offsetsURL)).replace('"./freetype.mjs"',JSON.stringify(vmURL));
const initFreeType=(await import(moduleURL(wrapper))).default;
const embeddedWasm=await unpack({json.dumps(packed(VENDOR/'dist/freetype.wasm'))});
const embeddedFont=await unpack({json.dumps(font)});
const embeddedSound=await unpack({json.dumps(sound)});
const soundURL=URL.createObjectURL(new Blob([embeddedSound],{{type:'font/ttf'}}));
document.querySelector('#sound-download').href=soundURL;
const fontURL=URL.createObjectURL(new Blob([embeddedFont],{{type:'font/ttf'}}));
const fontStyle=document.createElement('style');fontStyle.textContent='@font-face{{font-family:Sadie;src:url('+fontURL+')}}';document.head.append(fontStyle);
document.querySelector('#offline-font').href=fontURL;
'''
js=js[:start]+bootstrap+js[end:]
js=js.replace('await initFreeType()','await initFreeType({wasmBinary:embeddedWasm,locateFile:()=>URL.createObjectURL(new Blob([embeddedWasm],{type:"application/wasm"}))})')
js=re.sub(r"new Uint8Array\(await \(await fetch\('\./skyrim-cinematic\.ttf\?v=\d+'\)\)\.arrayBuffer\(\)\)","embeddedFont",js)
js=re.sub(r"async function fetchSoundBank\(\)\{.*?\n\}","async function fetchSoundBank(){return embeddedSound;}",js,flags=re.S)
html=(DIST/'index.html').read_text()
html=re.sub(r'@font-face\{font-family:Sadie;src:url\(skyrim-cinematic\.ttf\?v=\d+\) format\("truetype"\);font-display:block\}', '',html)
html=html.replace('href="skyrim-cinematic.ttf?v=19" download="skyrim-cinematic.ttf"','id="offline-font" href="#" download="skyrim-cinematic.ttf"')
html=re.sub(r'<script type="module" src="host\.mjs\?v=\d+"></script>',lambda _:f'<script type="module">{js}</script>',html)
html=html.replace('href="preview.png"','href="https://github.com/yaosio/wolf3d-ttf/blob/main/dist/preview.png"').replace('href="native.html"','href="https://yaosio.github.io/wolf3d-ttf/dist/native.html"')
html=re.sub(r'EXPERIMENT \d+','OFFLINE EDITION',html).replace('<a href="sadie-demo-offline.zip" download>OFFLINE ZIP</a>','')
html=html.replace('UNOFFICIAL PARODY</span>','UNOFFICIAL PARODY · OFFLINE</span>').replace('href="audio-probe.html"','href="https://yaosio.github.io/wolf3d-ttf/dist/audio-probe.html"')
html=html.replace('</body>','<p>Bundled font renderer: FreeType 2.14.3. Portions of this software are copyright © The FreeType Project (www.freetype.org). All rights reserved.</p></body>')
out=ROOT/'offline';out.mkdir(exist_ok=True)
(out/'sadie-demo.html').write_text(html)
(DIST/'sadie-demo-offline.html').write_text(html)
with zipfile.ZipFile(DIST/'sadie-demo-offline.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    z.write(out/'sadie-demo.html','sadie-demo.html')
    z.write(DIST/'skyrim-cinematic.ttf','skyrim-cinematic.ttf')
    z.write(DIST/'soundtrack.ttf','soundtrack.ttf')
    z.write(ROOT/'HOW-IT-WORKS.md','HOW-IT-WORKS.md')
    z.write(ROOT/'assets'/'DEJAVU-LICENSE.txt','licenses/DEJAVU-LICENSE.txt')
    z.write(VENDOR/'LICENSE','licenses/FreeType-WASM-wrapper-MIT.txt')
    for p in (VENDOR/'dist/licenses').glob('*'):z.write(p,'licenses/'+p.name)
    z.writestr('README.txt','Open sadie-demo.html in your browser. No server or internet required for playback. The graphics program is skyrim-cinematic.ttf and the native audio program is soundtrack.ttf. Click Play with sound to synthesize the original score and effects. The bundled FreeType interpreter executes both fonts. Source: https://github.com/yaosio/wolf3d-ttf\n')
print("Offline HTML:",(out/'sadie-demo.html').stat().st_size,"ZIP:",(DIST/'sadie-demo-offline.zip').stat().st_size)
