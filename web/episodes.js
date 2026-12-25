"use strict";
const names = ["Susan","Walter","Kyle","Chip"];
const fields = ["id","title","premise","mode","seconds"];
const say = message => { get("status").textContent = message; };
let season, lines = [], busy, dirty = false, previous;
const cast = () => names.filter(n => get(n).checked);
const target = () => Number(get("seconds").value) / 5;
const draft = () => ({
  id:get("id").value.toUpperCase(), title:get("title").value.trim(),
  premise:get("premise").value.trim(), seconds:Number(get("seconds").value),
  mode:get("mode").value, cast:cast(), turns:lines
});

async function request(path, body, signal) {
  const result = await fetch(path, body ? {method:"POST",signal,
    headers:{"Content-Type":"application/json"},body:JSON.stringify(body)} : {});
  if (!result.ok) throw Error(result.status === 503 ? "Model or voice unavailable. Retry or check the server." :
    result.status === 409 ? "Another render is running. Try again when it finishes." :
    "Request failed. Check the fields and server.");
  return result.json();
}

function sync() {
  const interactive = get("mode").value === "interactive";
  get("cue").hidden = !interactive;
  get("stage").dataset.cast = cast().join(",");
  get("count").textContent = lines.length + " lines · aim for " + target();
  get("generate").textContent = interactive ? "Generate next line" :
    !lines.length ? "Generate screenplay" : lines.length < target() ? "Continue screenplay" : "Add another line";
  get("generate").disabled = !cast().length || lines.length >= 48;
  get("brief").disabled = get("editing").disabled = !!busy;
  get("add").disabled = lines.length >= 48 || !cast().length;
  get("stop").disabled = !busy || busy.render;
  for (const id of ["read","preview","render"]) get(id).disabled = !!busy || !lines.length;
}

function draw() {
  const list = get("lines");
  list.replaceChildren();
  lines.forEach((turn,i) => {
    const row = document.createElement("article");
    const who = document.createElement("select");
    who.ariaLabel = "Speaker " + (i+1);
    for (const name of cast()) who.add(new Option(name,name));
    who.value = turn.speaker;
    who.onchange = () => { turn.speaker = who.value; turn.gesture = ""; dirty = true; };
    const content = document.createElement("textarea");
    content.ariaLabel = "Line " + (i+1);
    content.rows = 3;
    content.maxLength = 500;
    content.value = turn.line;
    content.oninput = () => { turn.line = content.value; dirty = true; };
    const remove = document.createElement("button");
    remove.textContent = "×";
    remove.ariaLabel = "Delete line " + (i+1);
    remove.onclick = () => { lines.splice(i,1); dirty = true; draw(); };
    row.append(who,content,remove);
    list.append(row);
  });
  sync();
}

function loadDraft(data) {
  if (!data || !Array.isArray(data.cast) || !data.cast.length || !data.cast.every(n=>names.includes(n))
      || !Array.isArray(data.turns) || data.turns.length>48 || !data.turns.every(t=>t &&
        data.cast.includes(t.speaker) && typeof t.line==="string" && t.line.length<=500)
      || ![30,60,90,120].includes(data.seconds) || !["writer","agents","interactive"].includes(data.mode)
      || !["id","title","premise"].every(k=>typeof data[k]==="string")) throw Error("Invalid draft.");
  for (const key of fields) get(key).value = data[key];
  for (const n of names) get(n).checked = data.cast.includes(n);
  lines = data.turns.map(t=>({speaker:t.speaker,line:t.line,gesture:t.gesture || ""}));
  get("note").value = "";
  previous = get("guide").value = season.some(e=>e.id===data.id && e.premise===data.premise) ? data.id : "";
  draw();
  dirty = false;
}

function guide() {
  const item = season.find(e=>e.id===get("guide").value);
  loadDraft({id:item?.id ?? "", title:item?.title ?? "", premise:item?.premise ?? "",
    seconds:item?.duration_seconds ?? 60, mode:"agents", cast:names, turns:[]});
  say("Choose a cast and generate a script, or add a line.");
}

function check() {
  const d = draft();
  if (!/^S[0-9]{2}E[0-9]{2}$/.test(d.id) || !d.title || !d.premise || !d.cast.length)
    throw Error("Enter an ID like S01E06, a title, a premise and at least one actor.");
  if (lines.some(t=>!t.line.trim())) throw Error("Fill or remove empty lines.");
}

async function work(action, render=false) {
  if (busy) return;
  const job = busy = new AbortController();
  job.render = render;
  sync();
  try {
    check();
    await action(job.signal);
  } catch (error) {
    say(job.signal.aborted ? "Stopped. Your lines are still here." : error.message);
  } finally {
    busy = null;
    get("stage").style.visibility = "";
    for (const row of get("lines").children) row.classList.remove("playing");
    sync();
  }
}

get("stop").onclick = () => {
  busy?.abort();
  speaking?.source.stop();
};
get("generate").onclick = () => work(async signal => {
  const interactive = get("mode").value === "interactive";
  const end = interactive ? lines.length+1 : Math.max(target(),lines.length+1);
  while (lines.length < end) {
    say("Writing line " + (lines.length+1) + " of " + end + "…");
    const turn = await request("/episode/write",{...draft(),note:interactive ? get("note").value.trim() : ""},signal);
    signal.throwIfAborted();
    lines.push(turn);
    if (interactive) get("note").value = "";
    dirty = true;
    draw();
    get("lines").scrollTop = get("lines").scrollHeight;
  }
  say(interactive ? "Add a new direction or let the cast continue." : "Ready for review. Edit any line before rendering.");
});

async function recording(turn, signal) {
  try {
    const take = await request("/episode/read",turn,signal);
    const buffer = await audio.decodeAudioData(Uint8Array.from(atob(take.wav), c=>c.charCodeAt(0)).buffer);
    return {buffer,cues:take.cues};
  } catch (error) {
    return {error};
  }
}

async function rehearse(signal, animate) {
  audio ??= new AudioContext();
  await audio.resume();
  get("stage").style.visibility = animate ? "" : "hidden";
  let ready = recording(lines[0],signal);
  for (const [i,turn] of lines.entries()) {
    signal.throwIfAborted();
    say("Preparing " + turn.speaker + " · " + (i+1) + " of " + lines.length);
    const take = await ready;
    signal.throwIfAborted();
    if (take.error) throw take.error;
    if (i+1 < lines.length) ready = recording(lines[i+1],signal);
    const row = get("lines").children[i];
    row.classList.add("playing");
    get("lines").scrollTop = row.offsetTop - get("lines").children[0].offsetTop;
    get("caption").textContent = turn.speaker + " · " + turn.line;
    say(animate ? "Previewing animation" : "Reading the script");
    await play(turn.speaker, take);
    row.classList.remove("playing");
  }
  signal.throwIfAborted();
  say("Playback complete.");
}
get("read").onclick = () => work(signal=>rehearse(signal,false));
get("preview").onclick = () => work(signal=>rehearse(signal,true));
get("add").onclick = () => {
  lines.push({speaker:cast()[0],line:"",gesture:""});
  dirty = true;
  draw();
  get("lines").lastChild.querySelector("textarea").focus();
};
get("clear").onclick = () => {
  if (lines.length && confirm("Clear the current screenplay?")) { lines=[]; draw(); dirty=true; }
};
get("export").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(draft(),null,2)],{type:"application/json"}));
  link.download = draft().id + "-draft.json";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  dirty = false;
};
get("load").onclick = () => get("file").click();
get("file").onchange = async event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file || (dirty && !confirm("Replace the current draft?"))) return;
  try { loadDraft(JSON.parse(await file.text())); say("Draft loaded."); }
  catch { say("Choose a saved Episode Studio draft."); }
};

function watch(job) {
  if (!/^S\d{2}E\d{2}-[a-f0-9]{32}$/.test(job)) return;
  const base = "/cuts/" + job + "/";
  const card = document.createElement("div");
  get("jobs").prepend(card);
  const status = document.createElement("b");
  card.append(status);
  function link(text,file,preview=false) {
    const a = document.createElement("a");
    a.href = base + file;
    if (preview) {
      a.target = "_blank";
      a.rel = "noopener";
    } else a.download = job + "-" + file;
    a.textContent = text;
    card.append(a);
  }
  link("Draft","draft.json");
  async function poll() {
    try {
      const {state, review, output} = await request(base+"status");
      const web = output === "web-build";
      status.textContent = job.slice(0,13) + (web ? " · Web build · " : " · MP4 · ") + state;
      if (state === "Ready") {
        if (review) status.textContent += " · " + review;
        link("Scene plan","plan.json");
        if (web) {
          link("Open player","web-build/index.html",true);
          link("Download ZIP","web-build.zip");
        } else link("Download MP4","episode.mp4");
      } else if (state === "Failed") {
        status.textContent += " · Check output/studio/" + job + "/render.log";
      } else setTimeout(poll,3000);
    } catch { status.textContent = "Cut unavailable. Refresh to reconnect."; }
  }
  poll();
}
get("render").onclick = () => work(async () => {
  const {job} = await request("/episode/render",{...draft(), output:get("output").value});
  watch(job);
  say("Rendering a snapshot. Further edits apply to the next cut.");
  try {
    const recent = JSON.parse(localStorage.getItem("cuts") || "[]");
    localStorage.setItem("cuts",JSON.stringify([job,...recent].slice(0,8)));
  } catch {}
},true);

function importMeeting() {
  if (!window.opener) return say("Open Adapt meeting from the meeting room.");
  function receive(event) {
    if (event.origin !== location.origin || event.source !== window.opener || !Array.isArray(event.data?.meeting)) return;
    window.removeEventListener("message",receive);
    const actors = event.data.meeting.filter(t=>names.includes(t.speaker));
    const prompts = event.data.meeting.filter(t=>t.speaker==="Viewer").map(t=>t.line);
    const turns = actors.slice(-48);
    loadDraft({id:"S01E00", title:"Meeting highlights", seconds:Math.min(120,30*Math.ceil(turns.length/6)),
      premise:prompts.join(" / ").slice(-1200) || "An unexpected team meeting.",
      mode:"interactive",cast:names,turns});
    dirty = true;
    say("Imported " + turns.length + " of " + actors.length + " cast lines. Viewer messages are premise notes only.");
  }
  window.addEventListener("message",receive);
  window.opener.postMessage("request-meeting",location.origin);
}

async function init() {
  season = await request("/season");
  for (const name of names) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.id = name;
    input.type = "checkbox";
    input.onchange = () => {
      if (!input.checked && lines.some(t=>t.speaker===name)) {
        input.checked=true;
        return say("Reassign or remove " + name + "’s lines first.");
      }
      dirty=true;
      draw();
    };
    label.append(input,name);
    get("cast").append(label);
  }
  for (const e of season) get("guide").add(new Option(e.id+" · "+e.title,e.id));
  get("guide").add(new Option("Custom story",""));
  get("guide").value="S01E06";
  guide();

  get("guide").onchange = () => {
    if (dirty && !confirm("Replace this draft with the selected story?")) {
      get("guide").value=previous;
      return;
    }
    guide();

  };
  for (const key of fields) get(key).oninput=()=>{dirty=true;sync();};
  window.onbeforeunload=event=>{if(dirty){event.preventDefault();event.returnValue=true;}};
  if (location.hash==="#meeting") importMeeting();
  try { JSON.parse(localStorage.getItem("cuts") || "[]").reverse().forEach(watch); } catch {}
}
init().catch(error=>say(error.message));
