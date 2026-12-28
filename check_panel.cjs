const fs=require("node:fs"),vm=require("node:vm"),a=require("node:assert/strict");
const items={},buttons=["pass","fail","unsure"].map(v=>({dataset:{v},setAttribute(){}}));
let saved;
const document={getElementById:k=>items[k]??={},querySelectorAll:()=>buttons,querySelector:()=>({}),createElement:()=>({click(){}})};
vm.runInNewContext(fs.readFileSync("docs/review.html","utf8").split("<script>")[1].split("</script>")[0],{document,URL:{createObjectURL:b=>{saved=b}},Blob});
a.equal(items.save.disabled,true);
for(let i=0;i<100;i++){buttons[i%3].onclick();if(i<99)items.next.onclick()}
a.equal(items.save.disabled,false);items.save.onclick();
saved.text().then(t=>{const data=JSON.parse(t);a.equal(data.labels.C100,'pass');a.equal(Object.keys(data.labels).length,100);console.log("100 mock ratings validated in memory")});
