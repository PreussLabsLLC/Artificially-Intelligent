// Run with node tests/chat_controls.cjs
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const pending = [];
function element() {
  return {children:[], append(...items){this.children.push(...items)},
    replaceChildren(){this.children=[]}, focus(){}, reset(){}};
}
const nodes = {};
const get = id => nodes[id] ??= element();
const document = {getElementById:get, querySelector:get, createElement:element};
vm.runInNewContext(fs.readFileSync("web/performance.js","utf8") + "\n" + fs.readFileSync("web/chat.js","utf8"), {
  document, AbortController, fetch:(path, opts) => new Promise(resolve => {
    if (path === "/turn") pending.push({opts, resolve});
  })
});
function send(value) {
  get("message").value = value;
  return get("form").onsubmit({preventDefault(){}});
}
(async () => {
  const log = get("log");
  Object.assign(log, {scrollTop:100, clientHeight:100, scrollHeight:200});
  const append = log.append;
  log.append = function(row) { append.call(this,row); this.scrollHeight += 50; };
  get("target").value = "Everyone";
  const first = send("first");
  assert.equal(log.scrollTop,250);
  get("stop").onclick();
  assert(pending[0].opts.signal.aborted);
  pending[0].resolve({ok:true,json:()=>({speaker:"Kyle",line:"stale"})});
  await first;
  assert.equal(get("log").children.length,1);
  get("reset").onclick();
  get("target").value = "Chip";
  const next = send("second");
  assert(!pending[1].opts.body.includes("first"));
  log.scrollTop = 20;
  pending[1].resolve({ok:true,json:()=>({speaker:"Chip",line:"ready"})});
  await next;
  assert.equal(get("caption").textContent,"Chip · ready");
  assert.equal(get("log").children.length,2);
  assert.equal(log.scrollTop,20);
  assert.equal(get("latest").hidden,false);
  get("latest").onclick();
  assert.equal(log.scrollTop,log.scrollHeight);
  assert.equal(get("latest").hidden,true);
})();
