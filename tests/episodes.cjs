const vm = require("node:vm");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const nodes = {}, requests = [];
function element() {
  return {children:[],dataset:{},style:{},classList:{add(){},remove(){}},
    prepend(child){this.children.unshift(child)},
    append(...children){for(const c of children) if(c.id) nodes[c.id]=c; this.children.push(...children)},replaceChildren(){this.children=[]},
    add(option){this.value=option.value}, value:""};
}
const get = id=>nodes[id]??=element();
const document={getElementById:get,createElement:element};
const fetch = async(path,opts)=>{
  if(path==="/stage") return new Promise(()=>{});
  const body=opts?.body && JSON.parse(opts.body);
  if(path==="/episode/read") return {ok:true,json:async()=>({wav:"AA==",cues:[]})};
  if(body) requests.push(body);
  if(path==="/episode/render") return {ok:true,json:async()=>({job:"S01E06-"+"a".repeat(32)})};
  if(path.endsWith("/status")) return {ok:true,json:async()=>({state:"Ready",output:requests.at(-1).output})};
  return {ok:true,json:async()=>path==="/season" ?
    [{id:"S01E06",premise:"Terms",title:"Test",duration_seconds:30}] :
    {speaker:"Chip",line:"Approved."}};
};
const listeners = {};
const window={opener:{postMessage(){}},addEventListener:(name,fn)=>listeners[name]=fn,removeEventListener(){}};
class AudioContext {
  async resume(){}
  async decodeAudioData(){return {}}
  createBufferSource(){
    return {connect(){},disconnect(){},start(){queueMicrotask(()=>this.onended())}};
  }
}
vm.runInNewContext(["performance","episodes"].map(n=>fs.readFileSync("web/"+n+".js","utf8")).join("\n"),
  {document,window,fetch,AbortController,AudioContext,atob,location:{hash:"#meeting",origin:"http://127.0.0.1:8765"},confirm:()=>true,
   Option:class {constructor(text,value){this.value=value}}});
setImmediate(async()=>{
  assert.equal(get("id").value,"S01E06");
  get("Walter").checked=false;
  get("Walter").onchange();
  await get("generate").onclick();
  assert.equal(requests.length,6);
  assert(!requests[0].cast.includes("Walter"));
  assert.equal(get("lines").children.length,6);
  get("mode").value="interactive";
  get("note").value="Buy a GPU";
  await get("generate").onclick();
  assert.equal(requests.length,7);
  assert.equal(requests.at(-1).note,"Buy a GPU");
  get("Chip").checked=false;
  get("Chip").onchange();
  assert(get("Chip").checked);
  get("clear").onclick();
  assert.equal(get("lines").children.length,0);
  const data={meeting:[{speaker:"Viewer",line:"Why?"},{speaker:"Susan",line:"Tax."}]};
  listeners.message({source:window.opener,origin:"http://other.example",data});
  assert.equal(get("lines").children.length,0);
  listeners.message({source:window.opener,origin:"http://127.0.0.1:8765",data});
  assert.equal(get("lines").children.length,1);
  assert.equal(get("premise").value,"Why?");
  await get("read").onclick();
  assert.equal(get("status").textContent,"Playback complete.");
  await get("preview").onclick();
  assert.equal(get("caption").textContent,"Susan · Tax.");
  for (const output of ["web-build","mp4"]) {
    get("output").value=output;
    await get("render").onclick();
    await new Promise(setImmediate);
    assert.equal(requests.at(-1).output,output);
    const links=get("jobs").children[0].children;
    assert(links.at(-1).href.endsWith(output==="mp4" ? "episode.mp4" : "web-build.zip"));
    if(output==="web-build") assert(links.at(-2).href.endsWith("web-build/index.html"));
  }
});
