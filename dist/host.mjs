// Generic cinematic playback: no geometry, camera math, or game logic.
// The character code and a normalized scene clock are the only font inputs.
import initFreeType from 'https://cdn.jsdelivr.net/npm/@zkl2333/freetype-wasm@2.14.3/dist/index.mjs';
const stage=document.querySelector('.stage'),display=document.querySelector('#raster'),caption=document.querySelector('#renderer-status');
const ft=await initFreeType(),face=ft.newFace(new Uint8Array(await (await fetch('./skyrim-cinematic.ttf?v=16')).arrayBuffer()));
const rendererLabel='FreeType '+ft.version().join('.')+' • native TrueType bytecode • bitmap transport only';
caption.textContent=rendererLabel;
const ctx=display.getContext('2d'),m=ft.module,axis=m._malloc(4);
const scenes=[[0xE108,4000],[0xE109,5000],[0xE10F,48000],[0xE10E,6000]];
const duration=scenes.reduce((sum,s)=>sum+s[1],0);
let start=performance.now(),last='',size=0,finished=false;
function resize(){
 const screen=Math.floor(Math.min(stage.clientWidth,stage.clientHeight)*.98);
 size=Math.min(screen,Number(document.querySelector('#quality').value));
 if(size<1)return;display.style.width=screen+'px';display.width=display.height=size;face.setPixelSize(size);last='';finished=false;
}
resize();new ResizeObserver(resize).observe(stage);
document.querySelector('#quality').addEventListener('change',resize);
document.querySelector('#resume').addEventListener('click',()=>{start=performance.now();last='';finished=false;});
function draw(code,phase){
 m.setValue(axis,Math.round(phase*65536),'i32');
 if(m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[face.ptr,1,axis]))throw Error('TIME axis rejected');
 let g=face.loadGlyph({char:code,flags:32768|128|1048576});
 if((!g.width||!g.rows||g.pixelMode!==7)&&code>=0xE120&&code<0xE138){g=face.loadGlyph({char:0xE10F,flags:32768|128|1048576});}
 if(!g.width||!g.rows||g.pixelMode!==7)throw Error('Native color glyph has no valid bitmap');
 ctx.clearRect(0,0,size,size);
 const pixels=ctx.createImageData(g.width,g.rows),buf=g.buffer,dst=pixels.data;
 for(let y=0;y<g.rows;y++)for(let x=0;x<g.width;x++){
   const row=(g.pitch>=0?y:g.rows-1-y)*Math.abs(g.pitch),j=(y*g.width+x)*4;
   if(g.pixelMode===7){const i=row+x*4,a=buf[i+3];dst[j]=a?Math.min(255,buf[i+2]*255/a):0;dst[j+1]=a?Math.min(255,buf[i+1]*255/a):0;dst[j+2]=a?Math.min(255,buf[i]*255/a):0;dst[j+3]=a;}
   else{const a=g.pixelMode===1?((buf[row+(x>>3)]&(128>>(x&7)))?255:0):buf[row+x];dst[j]=dst[j+1]=dst[j+2]=255;dst[j+3]=a;}
 }
 ctx.putImageData(pixels,g.bitmapLeft,size-g.bitmapTop);
}
function tick(now){
 let time=now-start,code=0,phase=0;
 if(time<duration){
  for(const s of scenes){if(time<s[1]){code=s[0];phase=time/s[1];break;}time-=s[1];}
  // Still title/end cards have discrete native palette fades. Do not
  // resynthesize identical bitmap frames; request one glyph for each fade
  // level and retain its actual rendered bitmap between clock samples.
  if(code===0xE108||code===0xE109){
   const end=phase>.5,progress=Math.min(phase,1-phase);
   const level=Math.min(16,Math.floor(progress/.24*16));
   const stamp=level===16?.5:(level+.5)*.24/16;
   phase=end?1-stamp:stamp;
  }else if(code===0xE10E){
   const level=Math.min(16,Math.floor(phase/.17*16));
   phase=level===16?1:(level+.5)*.17/16;
  }
  if(code===0xE10F)code=0xE120+Math.min(23,Math.floor(phase*24));
  const key=code+':'+Math.floor(phase*1024);
  if(key!==last){
   try{draw(code,phase);caption.textContent=rendererLabel;}
   catch(error){caption.textContent=rendererLabel+' • one frame rejected; continuing';console.warn('Rejected native glyph',code.toString(16),phase,size,error);}
   last=key;
  }
 }else if(!finished){if(last!==0xE10E+':1024')try{draw(0xE10E,1);}catch(e){console.warn(e);}caption.textContent=rendererLabel+' • cinematic ended';finished=true;}
 requestAnimationFrame(tick);
}
stage.classList.add('loaded');requestAnimationFrame(tick);
