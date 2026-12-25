"""Bundle the exact TTF and unmodified pinned FreeType artifacts into one HTML.
Run npm install first, or point to an already unpacked freetype-wasm package.
This bundler changes import URLs only; no interpretation or rendering code.
"""
import base64, json, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).parent
DIST=ROOT/'dist'
VENDOR=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'node_modules/@zkl2333/freetype-wasm'
def b64(path):return base64.b64encode(path.read_bytes()).decode()
def literal(path):return json.dumps(path.read_text())
font=b64(DIST/'sadie-demo.ttf')
js=(DIST/'host.mjs').read_text()
start=js.index('import initFreeType')
end=js.index('\n',start)
bootstrap=f'''const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const moduleURL=s=>URL.createObjectURL(new Blob([s],{{type:'text/javascript'}}));
const vmURL=moduleURL({literal(VENDOR/'dist/freetype.mjs')});
const offsetsURL=moduleURL({literal(VENDOR/'dist/offsets.mjs')});
const wrapper={literal(VENDOR/'dist/index.mjs')}.replace('"./offsets.mjs"',JSON.stringify(offsetsURL)).replace('"./freetype.mjs"',JSON.stringify(vmURL));
const initFreeType=(await import(moduleURL(wrapper))).default;
const embeddedWasm=bytes({json.dumps(b64(VENDOR/'dist/freetype.wasm'))});
const embeddedFont=bytes({json.dumps(font)});
'''
js=js[:start]+bootstrap+js[end:]
js=js.replace('await initFreeType()','await initFreeType({wasmBinary:embeddedWasm})')
js=js.replace("new Uint8Array(await (await fetch('./sadie-demo.ttf?v=6')).arrayBuffer())","embeddedFont")
html=(DIST/'index.html').read_text()
html=html.replace("url(sadie-demo.ttf?v=6)",f"url(data:font/ttf;base64,{font})")
html=html.replace('href="sadie-demo.ttf" download',f'href="data:font/ttf;base64,{font}" download="sadie-demo.ttf"')
html=html.replace('<script type="module" src="host.mjs?v=6"></script>',f'<script type="module">{js}</script>')
html=html.replace('href="preview.png"','href="https://github.com/yaosio/wolf3d-ttf/blob/main/dist/preview.png"').replace('href="native.html"','href="https://yaosio.github.io/wolf3d-ttf/dist/native.html"')
html=html.replace('EXPERIMENT 005','OFFLINE EDITION').replace('<a href="sadie-demo-offline.zip" download>OFFLINE ZIP</a>','')
html=html.replace('</body>','<p>Bundled font renderer: FreeType 2.14.3. Portions of this software are copyright © The FreeType Project (www.freetype.org). All rights reserved.</p></body>')
out=ROOT/'offline';out.mkdir(exist_ok=True)
(out/'sadie-demo.html').write_text(html)
with zipfile.ZipFile(DIST/'sadie-demo-offline.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    z.write(out/'sadie-demo.html','sadie-demo.html')
    z.write(DIST/'sadie-demo.ttf','sadie-demo.ttf')
    z.write(VENDOR/'LICENSE','licenses/FreeType-WASM-wrapper-MIT.txt')
    for p in (VENDOR/'dist/licenses').glob('*'):z.write(p,'licenses/'+p.name)
    z.writestr('README.txt','Open sadie-demo.html in your browser. No server or internet required for playback. The original native program is sadie-demo.ttf. The bundled FreeType interpreter rasterizes the font. Source: https://github.com/yaosio/wolf3d-ttf\n')
print("Offline HTML:",(out/'sadie-demo.html').stat().st_size,"ZIP:",(DIST/'sadie-demo-offline.zip').stat().st_size)
