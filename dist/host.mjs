// Minimal generic TrueType playback host. No meshes, projection, physics,
// effect math or generated images. Every frame is rendered from the TTF using
// the standard FreeType interpreter, then its raster is copied to the screen.
import initFreeType from 'https://cdn.jsdelivr.net/npm/@zkl2333/freetype-wasm@2.14.3/dist/index.mjs';
const stage=document.querySelector('.stage');
const display=document.querySelector('#raster');
const caption=document.querySelector('#renderer-status');
const input=document.querySelector('#try');
const ft=await initFreeType();
const face=ft.newFace(new Uint8Array(await (await fetch('./sadie-demo.ttf?v=3')).arrayBuffer()));
caption.textContent='FreeType '+ft.version().join('.')+' • native TTF bytecode • bitmap transport only';
const ctx=display.getContext('2d');
let size=0;
function resize(){
  size=Math.floor(Math.min(stage.clientWidth,stage.clientHeight)*.96);
  if(size<1)return;
  display.width=display.height=size;
  face.setPixelSize(size);
}
resize();
new ResizeObserver(resize).observe(stage);
function draw(ch){
  if(!size)return;
  // FT_LOAD_NO_AUTOHINT (32768), FT_LOAD_PEDANTIC (128), FT_LOAD_COLOR (1048576).
  const g=face.loadGlyph({char:ch.codePointAt(0),flags:32768|128|1048576});
  ctx.clearRect(0,0,size,size);
  if(!g.width||!g.rows)return;
  const pixels=ctx.createImageData(g.width,g.rows);
  const buf=g.buffer,dst=pixels.data;
  // Generic raster copy: grayscale -> fixed foreground; BGRA -> RGBA.
  for(let y=0;y<g.rows;y++)for(let x=0;x<g.width;x++){
    const src=(g.pitch>=0?y:g.rows-1-y)*Math.abs(g.pitch),j=(y*g.width+x)*4;
    if(g.pixelMode===7){
      const i=src+x*4,a=buf[i+3];dst[j]=a?Math.min(255,buf[i+2]*255/a):0;dst[j+1]=a?Math.min(255,buf[i+1]*255/a):0;dst[j+2]=a?Math.min(255,buf[i]*255/a):0;dst[j+3]=a;
    }else{
      const a=g.pixelMode===1?((buf[src+(x>>3)]&(128>>(x&7)))?255:0):buf[src+x];dst[j]=154;dst[j+1]=255;dst[j+2]=184;dst[j+3]=a;
    }
  }
  ctx.putImageData(pixels,g.bitmapLeft,size-g.bitmapTop);
}
let start=performance.now(),last='',manual='';
input.addEventListener('input',()=>{manual=[...input.value].at(-1)||'';last='';});
document.querySelector('#resume').addEventListener('click',()=>{manual='';start=performance.now();last='';});
document.querySelector('#native-mode').addEventListener('click',()=>{stage.classList.toggle('native');});
function tick(now){
  const t=(now-start)%17000;
  let ch=manual;
  if(!ch && t>=3000){
    if(t<8000)ch=String.fromCharCode(65+Math.min(25,Math.floor((t-3000)*26/5000)));
    else if(t<12000)ch=String.fromCharCode(97+Math.min(25,Math.floor((t-8000)*26/4000)));
    else ch=String.fromCharCode(0xE000+Math.min(31,Math.floor((t-12000)*32/5000)));
  }
  stage.classList.toggle('playing',!!ch);
  if(ch!==last){if(ch)draw(ch);else ctx.clearRect(0,0,size,size);last=ch;}
  requestAnimationFrame(tick);
}
stage.classList.add('loaded');
requestAnimationFrame(tick);
