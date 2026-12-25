// Minimal generic TrueType playback host. No meshes, projection, physics,
// effect math or generated images. Every frame is rendered from the TTF using
// the standard FreeType interpreter, then its raster is copied to the screen.
import initFreeType from 'https://cdn.jsdelivr.net/npm/@zkl2333/freetype-wasm@2.14.3/dist/index.mjs';
const stage=document.querySelector('.stage');
const display=document.querySelector('#raster');
const caption=document.querySelector('#renderer-status');
const input=document.querySelector('#try');
const ft=await initFreeType();
const face=ft.newFace(new Uint8Array(await (await fetch('./sadie-demo.ttf?v=9')).arrayBuffer()));
const rendererLabel='FreeType '+ft.version().join('.')+' • native TTF bytecode • bitmap transport only';
caption.textContent=rendererLabel;
const ctx=display.getContext('2d');
const m=ft.module,axis=m._malloc(4);
function setTime(phase){
  m.setValue(axis,Math.round(phase*65536),'i32');
  const error=m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[face.ptr,1,axis]);
  if(error)throw new Error('Cannot set font TIME axis: '+error);
}
let size=0;
function resize(){
  const screen=Math.floor(Math.min(stage.clientWidth,stage.clientHeight)*.96);
  const cap=Number(document.querySelector('#quality')?.value||256);
  size=Math.min(screen,cap);display.style.width=screen+'px';
  if(size<1)return;
  display.width=display.height=size;
  face.setPixelSize(size);
}
resize();
new ResizeObserver(resize).observe(stage);
document.querySelector('#quality').addEventListener('change',resize);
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
let start=performance.now(),last='',manual='',manualStart=0,manualLive=false;
input.addEventListener('input',()=>{manual=[...input.value].at(-1)||'';manualLive=false;last='';});
document.querySelector('#resume').addEventListener('click',()=>{manual='';manualLive=false;start=performance.now();last='';});
document.querySelector('#native-mode').addEventListener('click',()=>{stage.classList.toggle('native');});
document.querySelectorAll('[data-effect]').forEach(b=>b.addEventListener('click',()=>{manual=String.fromCharCode(Number(b.dataset.effect));manualLive=true;manualStart=performance.now();last='';}));
function tick(now){
  const t=(now-start)%49000;
  let ch=manual,phase=manualLive?((now-manualStart)%5000)/5000:0;
  if(!ch){
    if(t<4000){ch='\uE108';phase=t/4000;}
    else if(t<9000){ch='\uE109';phase=(t-4000)/5000;}
    else if(t<18000){ch='\uE107';phase=(t-9000)/9000;}
    else if(t<23000){ch='\uE100';phase=(t-18000)/5000;}
    else if(t<27000){ch='\uE101';phase=(t-23000)/4000;}
    else if(t<32000){ch='\uE102';phase=(t-27000)/5000;}
    else if(t<36000){ch='\uE105';phase=(t-32000)/4000;}
    else if(t<40000){ch='\uE104';phase=(t-36000)/4000;}
    else if(t<44000){ch='\uE103';phase=(t-40000)/4000;}
    else {ch='\uE106';phase=(t-44000)/5000;}
  }
  stage.classList.toggle('playing',!!ch);
  const key=ch+':'+Math.floor(phase*1024);
  if(key!==last){
    try {
      if(ch){setTime(phase);draw(ch);}else ctx.clearRect(0,0,size,size);
      caption.textContent=rendererLabel;
    } catch(error) {
      // A rejected frame must not halt the timeline or bypass pedantic checks.
      caption.textContent=rendererLabel+' • renderer rejected one frame; continuing';
      console.warn('Rejected native glyph',ch.codePointAt(0).toString(16),phase,size,error);
    }
    last=key;
  }
  requestAnimationFrame(tick);
}
stage.classList.add('loaded');
requestAnimationFrame(tick);
