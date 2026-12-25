const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const defaults = JSON.parse(fs.readFileSync("characters/defaults.json"));
const nodes = {}, requests = [];
function element() {
  return {children:[],dataset:{},append(...items){this.children.push(...items)},
    replaceChildren(){this.children=[]},setAttribute(){},add(item){this.value=item.value}};
}
const get = id => nodes[id] ??= element();
const document = {getElementById:get, createElement:element};
const fetch = async (path,opts) => {
  if(path==="/stage") return new Promise(()=>{});
  if(!opts) return {ok:true,json:()=>({defaults,saved:structuredClone(defaults),questions:["Hello"]})};
  const body=JSON.parse(opts.body);
  requests.push(body);
  return {ok:true,json:()=>({speaker:body.name,line:"Hello"})};
};
vm.runInNewContext(["performance","studio"].map(n=>fs.readFileSync("web/"+n+".js","utf8")).join("\n"),
  {document,window:{},fetch,AbortController,structuredClone,Option:class {constructor(value){this.value=value}}});
setImmediate(async()=>{
  assert.equal(get("tabs").children.length,5);
  const slider=get("traits").children[0].children[1];
  slider.value=5;
  slider.oninput();
  await get("compare").onclick();
  assert.deepEqual(requests.map(r=>r.profile.Sarcasm),[90,5]);
  assert.equal(get("takes").children.length,2);
  await get("save").onclick();
  assert.equal(requests[2].original.Sarcasm,90);
  get("restore").onclick();
  assert.equal(get("dirty").textContent,"Unsaved draft");
  get("tabs").children[4].onclick();
  await get("audition").onclick();
  assert.deepEqual(requests.slice(3).map(r=>r.turns.length),[1,2,3,4]);
});
