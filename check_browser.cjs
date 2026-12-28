const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const elements={};
const ctx={document:{getElementById:id=>elements[id]??={},querySelector:()=>({})}};
vm.runInNewContext(['model.js','app.js'].map(f=>fs.readFileSync('docs/'+f,'utf8')).join('\n')+`
let errors=0;
for(let a=0;a<=60;a++)for(let b=0;b<=60;b++)for(let c=0;c<2;c++)
 if((a%5||b%5)&&infer(a,b,c)!==policy(a,b,c)) errors++;
if(errors!==model.errors)throw Error('Prediction count mismatch');`,ctx);
elements.error.onclick();assert.equal(elements.decision.textContent,'Hold for review');
elements.normal.onclick();assert.equal(elements.decision.textContent,'Check reporting task');
elements.lost.checked=true;ctx.draw();assert.equal(elements.pred.textContent,'Skipped');
