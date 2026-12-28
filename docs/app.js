'use strict';
function infer(a,b,c){
  const [w,u,v,t]=model.params;
  const layer=(x,W,B)=>W.map((row,i)=>row.reduce((s,z,j)=>s+z*x[j],B[i]));
  const scores=layer(layer([a/60,b/60,c],w,u).map(Math.tanh),v,t);
  return model.labels[scores.indexOf(Math.max(...scores))];
}
function policy(a,b,c){
  if(a>b) return 'REVIEW';
  if(c) return b>15?'REVIEW':'DUPLICATES';
  return a>15?'SOURCE':b>15?'REPORT':'HEALTHY';
}
const get=id=>document.getElementById(id);
function draw(){
  const a=+get('s').value,b=+get('r').value,c=+get('dupe').checked, lost=get('lost').checked;
  const pred=lost?'Skipped':infer(a,b,c), rule=lost?'REVIEW':policy(a,b,c);
  get('retry').disabled=!lost;
  get('sa').value=a+' min'; get('ra').value=b+' min';
  get('pred').textContent=pred; get('rule').textContent=rule;
  get('decision').textContent=lost||rule!==pred||rule==='REVIEW'?'Hold for review':({HEALTHY:'Keep monitoring',SOURCE:'Contact upstream owner',REPORT:'Check reporting task',DUPLICATES:'Inspect duplicates'})[rule];
  get('why').textContent=lost?'Missing evidence. Retry the quality check before routing.':rule!==pred?'The model and policy disagree. The agent withholds its recommendation.':rule==='REVIEW'?'The policy requires human judgment.':'Both checks agree on this simulated route.';
  get('trace').textContent='Freshness read → '+(lost?'Quality timeout → Stop':'Quality read → Inference → Policy check');
}
function preset(a,b,c){
  get('s').value=a;get('r').value=b;get('dupe').checked=!!c;get('lost').checked=false;draw();
}
get('error').onclick=()=>preset(...model.example);
get('normal').onclick=()=>preset(3,55,0);
get('retry').onclick=()=>{
  if(!get('lost').checked) return;
  get('lost').checked=false;
  draw();
  get('trace').textContent='Quality timeout → Retry on same incident → '+get('trace').textContent;
};
document.querySelector('form').oninput=draw;
get('result').textContent='The network made '+model.errors+' errors across '+model.test.toLocaleString('en-US')+' unseen combinations after training on '+model.train+' examples. This lab runs the learned weights in your browser. The separate Llama benchmark uses a different model.';
draw();
