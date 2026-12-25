"use strict";
let saved, defaults, drafts, selected = "Walter", task;
const historyByName = {};
const statusText = text => { get("status").textContent = text; };
const changed = name => JSON.stringify(saved[name]) !== JSON.stringify(drafts[name]);

async function api(path, body, signal) {
  const response = await fetch(path, body && {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body), signal
  });
  if (response.status === 409) throw Error("Profile changed elsewhere. Copy your edits and reload before saving.");
  if (!response.ok) throw Error("Request failed. Check the server and try again.");
  return response.json();
}

function button(text, action) {
  const el = document.createElement("button");
  el.textContent = text;
  el.onclick = action;
  return el;
}

function refresh() {
  get("dirty").textContent = changed(selected) ? "Unsaved draft" : "Saved";
  for (const tab of get("tabs").children) {
    tab.textContent = tab.dataset.name + (changed(tab.dataset.name) ? " •" : "");
    tab.setAttribute("aria-pressed", tab.dataset.name === selected);
  }
  get("save").disabled = get("revert").disabled = !changed(selected) || !!task;
  get("stop").disabled = !task;
  for (const id of ["audition","compare","restore"]) get(id).disabled = !!task;
}

function select(name) {
  cancel();
  selected = name;
  get("name").textContent = name;
  get("stage").dataset.actor = name;
  get("stage").onchange?.();
  get("caption").textContent = name === "Director" ? "Direct a four-person exchange." : name + " is ready.";
  get("fields").replaceChildren();
  get("traits").replaceChildren();
  for (const [key,value] of Object.entries(drafts[name])) {
    const numeric = typeof value === "number";
    const label = document.createElement("label");
    label.textContent = key;
    const field = document.createElement(numeric ? "input" : "textarea");
    const output = document.createElement("output");
    if (numeric) {
      field.type = "range";
      field.min = 0;
      field.max = 100;
      output.value = value;
      label.append(output);
    } else {
      field.rows = name === "Director" ? 3 : 2;
      field.maxLength = 500;
      field.required = true;
    }
    field.value = value;
    field.oninput = () => {
      drafts[name][key] = numeric ? Number(field.value) : field.value;
      output.value = field.value;
      refresh();
    };
    label.append(field);
    get(numeric ? "traits" : "fields").append(label);
  }
  statusText("Editing " + name);
  renderTakes();
  refresh();
}

function cancel() {
  task?.abort();
  task = null;
  speaking?.source.stop();
  speaking = null;
}

function renderTakes() {
  const area = get("takes");
  area.replaceChildren();
  for (const take of historyByName[selected] ?? []) {
    const card = document.createElement("article");
    const title = document.createElement("b");
    title.textContent = take.label + " · " + take.question;
    card.append(title);
    for (const turn of take.lines) {
      const line = document.createElement("p");
      line.textContent = turn.speaker + " · " + turn.line;
      card.append(line);
      if (turn.direction) {
        const note = document.createElement("div");
        note.className = "hint";
        note.textContent = turn.direction.phase + " · " + turn.direction.tactic;
        card.append(note);
      }
    }
    card.append(button("Replay", () => run(false, take)), button("Use as draft", () => {
      drafts[selected] = structuredClone(take.profile);
      select(selected);
    }));
    area.append(card);
  }
}

function valid() {
  if (Object.values(drafts[selected]).some(v => typeof v === "string" && !v.trim())) {
    statusText("Fill in all profile fields first.");
    return false;
  }
  return true;
}

async function run(compare, replay) {
  const question = replay?.question ?? get("question").value.trim();
  if (!question) return statusText("Enter an audition question.");
  if (!replay && !valid()) return;
  cancel();
  const name = selected;
  const job = task = new AbortController();
  refresh();
  const variants = replay ? [replay] : (compare ? ["Saved", "Draft"] : ["Draft"]).map(label =>
    ({label, question, profile:structuredClone((label === "Saved" ? saved : drafts)[name]), lines:[]}));
  let silent = false;
  try {
    if (get("voice").checked) {
      try {
        audio ??= new AudioContext();
        audio.resume().catch(() => {});
      } catch { audio = null; }
    }
    for (const take of variants) {
      const turns = [{speaker:"Viewer", line:question}];
      for (let i=0; i < (name === "Director" ? 4 : 1); i++) {
        statusText(take.label + " · Preparing take…");
        const turn = replay ? take.lines[i] : await api("/audition",
          {name, profile:take.profile, turns, speech:!!audio && get("voice").checked}, job.signal);
        if (task !== job) return;
        if (!replay) take.lines.push(turn);
        const {speaker, line, speech} = turn;
        turns.push({speaker,line});
        get("caption").textContent = take.label + " · " + speaker + " · " + line;
        statusText(take.label + " · " + speaker);
        if (get("voice").checked && speech && audio?.state === "running") {
          speech.buffer ??= await audio.decodeAudioData(Uint8Array.from(atob(speech.wav), c => c.charCodeAt(0)).buffer);
          delete speech.wav;
          if (task !== job) return;
          await play(speaker,speech);
        } else if (get("voice").checked) silent = true;
        if (task !== job) return;
      }
      if (!replay) {
        const list = historyByName[name] ??= [];
        list.unshift(take);
        list.splice(4);
        renderTakes();
      }
    }
    statusText(silent ? "Take ready · audio unavailable" : "Take ready");
  } catch (error) {
    if (task === job) statusText(error.message);
  } finally {
    if (task === job) { task = null; refresh(); }
  }
}

async function init() {
  const data = await api("/profiles");
  saved = data.saved;
  defaults = data.defaults;
  drafts = structuredClone(saved);
  for (const name of Object.keys(saved)) {
    const tab = button(name, () => select(name));
    tab.dataset.name = name;
    get("tabs").append(tab);
  }
  for (const question of data.questions) get("preset").add(new Option(question,question));
  get("preset").onchange = () => { get("question").value = get("preset").value; };
  get("preset").onchange();
  get("audition").onclick = () => run(false);
  get("compare").onclick = () => run(true);
  get("stop").onclick = () => { cancel(); refresh(); statusText("Stopped"); };
  get("voice").onchange = () => { if (!get("voice").checked) speaking?.source.stop(); };
  get("restore").onclick = () => { drafts[selected] = structuredClone(defaults[selected]); select(selected); };
  get("revert").onclick = () => { drafts[selected] = structuredClone(saved[selected]); select(selected); };
  get("save").onclick = async () => {
    if (!valid()) return;
    const name = selected;
    const profile = structuredClone(drafts[name]);
    try {
      await api("/profiles", {name, profile, original:saved[name]});
      saved[name] = profile;
      refresh();
      statusText(name + " saved for future meeting replies.");
    } catch (error) { statusText(error.message); }
  };
  window.onbeforeunload = event => {
    if (Object.keys(saved).some(changed)) { event.preventDefault(); event.returnValue = true; }
  };
  select(selected);
}
init().catch(error => statusText(error.message));
