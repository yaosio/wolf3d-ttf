import fs from 'node:fs';
import init from '@zkl2333/freetype-wasm';
const ft=await init({wasmBinary:fs.readFileSync(new URL('../node_modules/@zkl2333/freetype-wasm/dist/freetype.wasm',import.meta.url))});
const f=ft.newFace(fs.readFileSync(process.argv[2]));f.setPixelSize(128);
const m=ft.module,p=m._malloc(4);
for(let b of [0,1,2,27,300,10000]){
 m.setValue(p,4*b,'i32');
 const err=m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[f.ptr,1,p]);if(err)throw Error(err);
 f.loadGlyph({char:0xe200,flags:32768|128,render:false});
 const slot=m.getValue(f.ptr+ft.offsets.FT_FaceRec.glyph,'i32');
 const outline=slot+108,n=m.getValue(outline+2,'i16'),points=m.getValue(outline+4,'i32');
 const actual=Array.from({length:n},(_,i)=>m.getValue(points+i*8+4,'i32'));
 let bad=actual.filter((x,i)=>x!==Math.round(4096*Math.sin(2*Math.PI*((b*256+i)%100)/100))).length;
 console.log(b,n,bad,actual.slice(0,5));if(n!==256||bad)throw Error('bad waveform');
}
m._free(p);
