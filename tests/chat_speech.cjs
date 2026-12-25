// Exercise audio-clock poses, lookahead and cancellation without a browser.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const nodes = {}, requests = [], sources = [];
function element() {
  return {children:[], appendChild(child){ this.children.push(child); return child; },
    append(...items){this.children.push(...items)}, focus(){}};
}
const get = id => nodes[id] ??= element();
const document = {getElementById:get, querySelector:get, createElement:element, createElementNS:element};
const stage = {changes:[[0,[0,1]]], layers:["office","idle","open","closed"], fps:24,
  frames:720, cast:["Chip"], poses:{Chip:{A:2,X:3}}};
let draw, clock;
class AudioContext {
  constructor(){clock=this;this.currentTime=1;this.state="running"}
  async resume(){}
  async decodeAudioData(){return {}}
  createBufferSource(){
    const source={connect(){},disconnect(){},start(){sources.push(this)},stop(){this.onended()}};
    return source;
  }
}
vm.runInNewContext(fs.readFileSync("web/performance.js","utf8") + "\n" + fs.readFileSync("web/chat.js","utf8"), {
  document, AbortController, AudioContext, atob, matchMedia:()=>({matches:false}),
  requestAnimationFrame:fn=>draw=fn,
  fetch:async(path,opts)=>{
    if(path==="/stage") return {json:async()=>stage};
    requests.push(JSON.parse(opts.body));
    return {ok:true,json:async()=>({speaker:"Chip",line:"Working.",
      speech:{wav:"AA==",cues:[{start:0,end:.5,value:"A"}]}})};
  }
});
(async()=>{
  get("voice").checked=true;
  get("target").value="Everyone";
  get("message").value="Hello";
  const meeting=get("form").onsubmit({preventDefault(){}});
  await new Promise(setImmediate);
  assert.equal(requests.length,2);
  assert.equal(sources.length,1);
  assert.equal(requests[1].turns[1].speech,undefined);
  const rig=get("stage").children[1];
  draw(1);
  assert.equal(rig.innerHTML,"open");
  clock.currentTime=1.6;
  draw(2);
  assert.equal(rig.innerHTML,"closed");
  get("stop").onclick();
  await meeting;
  draw(3);
  assert.equal(rig.innerHTML,"idle");
  assert.equal(get("log").children.length,2);
  assert.equal(sources.length,1);
  get("language").value="de";
  get("engine").value="qwen";
  get("language").onchange();
  assert.equal(get("casting").hidden,false);
  const [label, button]=get("takes").children[0].children;
  const select=label.children[1];
  select.value="1";
  select.onchange();
  const sample=button.onclick();
  await new Promise(setImmediate);
  assert.equal(requests[2].language,"de");
  assert.equal(requests[2].engine,"qwen");
  assert.equal(requests[2].takes.Susan,1);
  assert.equal(requests[2].target,"Susan");
  assert.equal(requests[2].rehearsal,true);
  assert.deepEqual(requests[2].turns,[]);
  sources[1].onended();
  await sample;
  assert.equal(get("log").children.length,2);
  const [kyleLabel, previewKyle] = get("takes").children[2].children;
  const kyle = kyleLabel.children[1];
  assert.equal(kyle.children.length,4);
  kyle.value="2";
  kyle.onchange();
  const sampleKyle=previewKyle.onclick();
  await new Promise(setImmediate);
  assert.equal(requests[3].takes.Kyle,2);
  sources[2].onended();
  await sampleKyle;
  get("engine").value="classic";
  get("engine").onchange();
  assert.equal(kyle.children[2].disabled,true);
})();
