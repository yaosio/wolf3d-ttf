// Run from repository root after npm install:
// node experiments/verify_soundtrack.mjs dist/soundtrack.ttf
import fs from 'node:fs';
import initFreeType from '@zkl2333/freetype-wasm';
const ft=await initFreeType({wasmBinary:fs.readFileSync(new URL('../node_modules/@zkl2333/freetype-wasm/dist/freetype.wasm',import.meta.url))});
const bank=ft.newFace(fs.readFileSync(process.argv[2]||'dist/soundtrack.ttf'));bank.setPixelSize(128);
const m=ft.module,p=m._malloc(4),rate=22050,total=63*rate,block=512,blocks=Math.ceil(total/block);
const begin=performance.now();
function read(b){
 m.setValue(p,4*b,'i32');
 if(m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[bank.ptr,1,p]))throw Error('TIME');
 bank.loadGlyph({char:0xe200,flags:32768|128,render:false});
 const slot=m.getValue(bank.ptr+ft.offsets.FT_FaceRec.glyph,'i32'),outline=slot+108,n=m.getValue(outline+2,'i16'),pts=m.getValue(outline+4,'i32');
 if(n!==block)throw Error('Unexpected point count '+n);
 return Int16Array.from({length:n},(_,i)=>{let v=m.getValue(pts+i*8+4,'i32');if(Math.abs(v)>4096)throw Error('PCM range');return v;});
}
const pcm=new Int16Array(total);
for(let b=0;b<blocks;b++){const v=read(b);pcm.set(v.subarray(0,Math.min(block,total-b*block)),b*block);}
const elapsed=performance.now()-begin;
for(let b of [0,blocks-2,99,2345,312,1,1536,900,0])if(!read(b).every((v,i)=>v===pcm[b*block+i]))throw Error('Non-deterministic seek '+b);
let peak=0,squares=0,clipped=0;
for(const v of pcm){peak=Math.max(peak,Math.abs(v));squares+=v*v;if(Math.abs(v)===4096)clipped++;}
if(peak<100||clipped)throw Error('Silence/clipping');
console.log({samples:total,blocks,sampleRate:rate,peak,rms:Math.sqrt(squares/total),clipped,elapsedMs:Math.round(elapsed),randomSeekChecks:9});
if(process.argv[3])fs.writeFileSync(process.argv[3],Buffer.from(pcm.buffer));
m._free(p);bank.destroy();ft.destroy();
