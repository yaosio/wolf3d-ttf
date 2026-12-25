import fs from 'node:fs';
import init from '@zkl2333/freetype-wasm';
const ft=await init({wasmBinary:fs.readFileSync(new URL('../node_modules/@zkl2333/freetype-wasm/dist/freetype.wasm',import.meta.url))});
const f=ft.newFace(fs.readFileSync(process.argv[2]));const m=ft.module,p=m._malloc(4);
let failures=[];for(const size of [160,256,480]){
 f.setPixelSize(size);
 for(const ch of [0xe108,0xe109,0xe10f,0xe10e]){
  let t=performance.now();
  for(let i=0;i<40;i++){
    m.setValue(p,Math.round((i+.419)*65536/40),'i32');m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[f.ptr,1,p]);
    try{const g=f.loadGlyph({char:ch===0xe10f?0xe120+Math.floor((i+.419)*24/40):ch,flags:32768|128|1048576});if(g.pixelMode!==7||!g.width||!g.rows)failures.push([size,ch,i,'color']);}catch(e){failures.push([size,ch,i,String(e)])}
  }
  console.log(size,ch.toString(16),((performance.now()-t)/40).toFixed(2),'ms/frame');
 }
}
console.log('failures',JSON.stringify(failures));if(failures.length)process.exitCode=1;
