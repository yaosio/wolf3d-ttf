import fs from 'node:fs';
import init from '@zkl2333/freetype-wasm';
const ft=await init({wasmBinary:fs.readFileSync(new URL('../node_modules/@zkl2333/freetype-wasm/dist/freetype.wasm',import.meta.url))});
const f=ft.newFace(fs.readFileSync(process.argv[2]));f.setPixelSize(480);
const m=ft.module,p=m._malloc(4);
for(let ch=0xe100;ch<=0xe105;ch++){
 let t=performance.now(),hash=[];
 for(let i=0;i<30;i++){
  m.setValue(p,Math.round(65536*i/30),'i32');
  const err=m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[f.ptr,1,p]);
  if(err)throw new Error('setvar '+err);
  const g=f.loadGlyph({char:ch,flags:32768|128|1048576});
  hash.push(g.buffer.reduce((a,b)=>a+b,0));
  if(g.pixelMode!==7)throw new Error('wrong color pixel mode');
 }
 console.log(ch.toString(16),30,'frames',((performance.now()-t)/30).toFixed(2),'ms/frame',new Set(hash).size,'distinct bitmap sums');
}
m._free(p);
