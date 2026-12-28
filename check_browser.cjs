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
for(const [s,r,c] of [[3,55,0],[0,16,0],[7,10,1],[22,10,0]]){
  ctx.preset(s,r,c);
  const original=elements.decision.textContent;
  elements.lost.checked=true;ctx.draw();
  assert.equal(elements.pred.textContent,'Skipped');
  elements.retry.onclick();
  assert.equal(elements.decision.textContent,original);
  assert.deepEqual([elements.s.value,elements.r.value,+elements.dupe.checked],[s,r,c]);
  assert.match(elements.trace.textContent,/Retry on same incident/);
}
const html=fs.readFileSync('docs/index.html','utf8');
for(const file of ['model.js','app.js']){
  const hash=require('node:crypto').createHash('sha256').update(fs.readFileSync('docs/'+file)).digest('hex').slice(0,12);
  assert.ok(html.includes('src="'+file+'?v='+hash+'"'),'Refresh the asset version for '+file);
}
