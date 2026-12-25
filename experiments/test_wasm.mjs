import fs from 'node:fs';
import init from '@zkl2333/freetype-wasm';
const ft=await init({wasmBinary:fs.readFileSync(new URL('../node_modules/@zkl2333/freetype-wasm/dist/freetype.wasm',import.meta.url))});
const f=ft.newFace(fs.readFileSync(process.argv[2]));f.setPixelSize(256);
const m=ft.module,p=m._malloc(4);
let bad=[],count=0;
for(let q=0;q<512;q++){
 if(q%13===0)f.setPixelSize([160,256,480,256][q%4]);
 for(let ch=0xe100;ch<=0xe107;ch++){
  let val=(q*8191+ch*137)%65536;m.setValue(p,val,'i32');
  const err=m.ccall('FT_Set_Var_Design_Coordinates','number',['number','number','number'],[f.ptr,1,p]);if(err)throw Error('var '+err);
  try{const g=f.loadGlyph({char:ch,flags:32768|128|1048576});if(g.pixelMode!==7)bad.push([q,ch,val,'mode'+g.pixelMode]);}catch(e){bad.push([q,ch,val,String(e)])}
  count++;
 }
}
console.log(count,'loads',bad.length,'bad',bad.slice(0,20));if(bad.length)process.exitCode=1;
