// Reproducible offline video export. This calls the same unmodified FreeType
// 2.14.3 interpreter as the browser. Every rendered frame is an actual glyph;
// FFmpeg merely scales, letterboxes, and encodes the returned bitmap.
// node experiments/render_cinematic_segment.mjs FONT START_FRAME COUNT OUTPUT.mp4 [size=540] [fps=30]
import fs from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import initFreeType from '@zkl2333/freetype-wasm';
const [font,firstArg,countArg,out,sizeArg='540',fpsArg='30']=process.argv.slice(2);
const first=Number(firstArg),count=Number(countArg),size=Number(sizeArg),fps=Number(fpsArg);
if(!font||!out||!Number.isInteger(first)||!Number.isInteger(count)||count<=0||size<=0||fps<=0)throw Error('Usage: FONT START_FRAME COUNT OUTPUT.mp4 [size] [fps]');
const ft=await initFreeType({wasmBinary:fs.readFileSync(new URL('../node_modules/@zkl2333/freetype-wasm/dist/freetype.wasm',import.meta.url))});
const face=ft.newFace(fs.readFileSync(font)),m=ft.module,axis=m._malloc(4);
face.setPixelSize(size);
const ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size',size+'x'+size,'-framerate',String(fps),'-i','pipe:0','-vf','scale=1080:1080:flags=neighbor,pad=1920:1080:420:0:black,format=yuv420p','-c:v','libx264','-threads','1','-preset','fast','-crf','17','-pix_fmt','yuv420p','-an',out],{stdio:['pipe','ignore','inherit']});
let last='',frame=Buffer.alloc(size*size*3),renders=0;const begin=performance.now();
function timeToGlyph(time){
 let code=0,phase=0;
 for(const [ch,duration] of [[0xe108,4],[0xe109,5],[0xe10f,48],[0xe10e,6]]){
  if(time<duration){code=ch;phase=time/duration;break;}time-=duration;
 }
 if(!code){code=0xe10e;phase=1;}
 if(code===0xe108||code===0xe109){const end=phase>.5,progress=Math.min(phase,1-phase),level=Math.min(16,Math.floor(progress/.24*16)),stamp=level===16?.5:(level+.5)*.24/16;phase=end?1-stamp:stamp;}
 else if(code===0xe10e){const level=Math.min(16,Math.floor(phase/.17*16));phase=level===16?1:(level+.5)*.17/16;}
 if(code===0xe10f)code=0xe120+Math.min(23,Math.floor(phase*24));
 return [code,phase];
}
function render(code,phase){
 m.setValue(axis,Math.round(phase*65536),'i32');
 if(m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[face.ptr,1,axis]))throw Error('TIME axis rejected');
 let g=face.loadGlyph({char:code,flags:32768|128|1048576});
 if((!g.width||!g.rows||g.pixelMode!==7)&&code>=0xe120&&code<0xe138)g=face.loadGlyph({char:0xe10f,flags:32768|128|1048576});
 if(!g.width||!g.rows||g.pixelMode!==7)throw Error('Invalid glyph bitmap '+code.toString(16));
 const ox=g.bitmapLeft,oy=size-g.bitmapTop;
 const b=Buffer.alloc(size*size*3),buf=g.buffer;
 // FreeType BGRA is premultiplied; over the black matte, RGB equals the
 // premultiplied channel values. This matches browser composition on black.
 for(let y=Math.max(0,-oy);y<Math.min(g.rows,size-oy);y++){
  let row=(g.pitch>=0?y:g.rows-1-y)*Math.abs(g.pitch);
  for(let x=Math.max(0,-ox);x<Math.min(g.width,size-ox);x++){
   let i=row+x*4,j=((y+oy)*size+x+ox)*3;
   b[j]=buf[i];b[j+1]=buf[i+1];b[j+2]=buf[i+2];
  }
 }
 return b;
}
for(let k=0;k<count;k++){
 const [code,phase]=timeToGlyph((first+k)/fps);
 const key=code+':'+Math.floor(phase*1024);
 if(key!==last){frame=render(code,phase);last=key;renders++;}
 if(!ff.stdin.write(frame))await once(ff.stdin,'drain');
 if(k%60===0)console.log(first+k,'/',first+count,'glyph renders',renders,'s',((performance.now()-begin)/1000).toFixed(1));
}
ff.stdin.end();const [status]=await once(ff,'close');if(status!==0)throw Error('ffmpeg '+status);
m._free(axis);face.destroy();ft.destroy();console.log('Segment complete',first,count,renders,'native renders',((performance.now()-begin)/1000).toFixed(1),'seconds');
