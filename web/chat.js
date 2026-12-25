"use strict";
const turns = [];
let active = null;
const log = get("log");
const latest = get("latest");
function atBottom() {
  return log.scrollHeight - log.clientHeight - log.scrollTop <= 4;
}
function followChat() {
  latest.hidden = true;
  log.scrollTop = log.scrollHeight;
}
latest.onclick = followChat;
log.onscroll = () => {
  latest.hidden = atBottom();
};

function append(turn) {
  turns.push(turn);
  get("adapt").disabled = !turns.some(t => t.speaker !== "Viewer");
  const row = document.createElement("p");
  const label = document.createElement("b");
  label.textContent = turn.speaker;
  if (turn.speaker === "Viewer") row.className = "viewer";
  row.append(label, turn.line);
  const following = atBottom();
  log.append(row);
  if (following) followChat();
  else latest.hidden = false;
  get("caption").scrollTop = 0;
  get("caption").textContent = turn.speaker + " · " + turn.line;
}

function stop(message) {
  active?.abort();
  speaking?.source.stop();
  speaking = null;
  active = null;
  get("stop").disabled = true;
  get("status").textContent = message;
}
get("stop").onclick = () => stop("Interrupted. You have the floor.");
get("reset").onclick = () => {
  stop("New meeting started.");
  turns.length = 0;
  get("adapt").disabled = true;
  log.replaceChildren();
  followChat();
  get("caption").textContent = "What’s on the agenda?";
  const language = get("language").value;
  const engine = get("engine").value;
  document.querySelector("form").reset();
  get("language").value = language;
  get("engine").value = engine;
  showLanguage();
  for (const name of Object.keys(takes)) get("take"+name).value = takes[name];
  get("message").focus();
};

document.querySelector("form").onsubmit = async event => {
  event.preventDefault();
  const input = get("message");
  const line = input.value.trim();
  if (!line) return;
  stop("");
  const controller = active = new AbortController();
  const target = get("target").value;
  append({speaker:"Viewer", line});
  input.value = "";
  input.focus({preventScroll:true});
  get("stop").disabled = false;
  const count = target === "Everyone" ? 4 : 1;
  // Unlock Web Audio during the submit gesture, including on mobile browsers.
  if (get("voice").checked) {
    try {
      audio ??= new AudioContext();
      audio.resume().catch(() => {});
    } catch {
      audio = null;
    }
  }
  let fallback = false;
  try {
    let next = requestTurn(target, controller.signal);
    for (let i = 0; i < count; i++) {
      get("status").textContent = count === 1 ? target + " is thinking…" : "Preparing reply " + (i+1) + " of 4…";
      const turn = await next;
      if (active !== controller) return;
      if (!turn) throw Error();
      const {speaker, line, speech} = turn;
      append({speaker, line});
      // Fetch only one ahead. Unheard lines never enter conversation history.
      if (i+1 < count) next = requestTurn(target, controller.signal);
      if (speech && get("voice").checked && audio?.state === "running") {
        get("status").textContent = speaker + " is speaking…";
        await play(speaker, speech);
      } else {
        fallback ||= get("voice").checked;
        get("status").textContent = fallback ? "Voice unavailable · captions only" : "Captions only";
        if (i+1 < count) await new Promise(resolve => setTimeout(resolve, 2500));
      }
      if (active !== controller) return;
    }
    stop(fallback ? "Voice unavailable · captions only" : "Your turn.");
  } catch {
    if (active === controller) stop("No reply. Check the local server or try rephrasing.");
  }
};

async function requestTurn(target, signal, rehearsal = false) {
  try {
    const response = await fetch("/turn", {
      method:"POST", signal, headers:{"Content-Type":"application/json"},
      body:JSON.stringify({target, turns:rehearsal ? [] : turns.slice(-20),
        ...(get("language").value === "de" ? {language:"de", engine:get("engine").value, takes, rehearsal} : {}),
        speech:rehearsal || (!!audio && get("voice").checked)})
    });
    if (!response.ok) return null;
    const turn = await response.json();
    if (turn.speech && !signal.aborted) {
      try {
        const bytes = Uint8Array.from(atob(turn.speech.wav), c => c.charCodeAt(0));
        turn.speech.buffer = await audio.decodeAudioData(bytes.buffer);
      } catch {
        delete turn.speech;
      }
    }
    return turn;
  } catch {
    return null;
  }
}

get("voice").onchange = () => {
  if (!get("voice").checked) speaking?.source.stop();
};


get("adapt").onclick = () => {
  const child = window.open("/episodes#meeting", "_blank");
  if (!child) return get("status").textContent = "Allow a new tab to open Episode Studio.";
  const snapshot = turns.slice();
  function transfer(event) {
    if (event.source !== child || event.origin !== location.origin || event.data !== "request-meeting") return;
    child.postMessage({meeting:snapshot}, location.origin);
    window.removeEventListener("message", transfer);
  }
  window.addEventListener("message", transfer);
  setTimeout(() => window.removeEventListener("message", transfer), 60000);
};

const takes = {};
function showLanguage() {
  const german = get("language").value === "de";
  get("casting").hidden = !german;
  get("engineLabel").hidden = !german;
  get("message").placeholder = german ? "Warum brauchen wir vier Grafikkarten?" : "Why do we need four GPUs?";
  get("caption").lang = german ? "de" : "en";
  if (!turns.length) get("caption").textContent = german ? "Was steht heute an?" : "What’s on the agenda?";
}
const youngKyle = [];
get("engine").onchange = () => {
  const classic = get("engine").value === "classic";
  for (const option of youngKyle) option.hidden = option.disabled = classic;
  if (classic && takes.Kyle > 1) {
    takes.Kyle = 0;
    get("takeKyle").value = "0";
  }
  stop("German voice engine changed.");
};
get("language").onchange = () => {
  stop("Language changed.");
  showLanguage();
};
showLanguage();

async function preview(name) {
  stop("Preparing sample…");
  const controller = active = new AbortController();
  get("stop").disabled = false;
  try {
    audio ??= new AudioContext();
    await audio.resume();
    const turn = await requestTurn(name, controller.signal, true);
    if (active !== controller) return;
    if (!turn?.speech) throw Error();
    get("caption").textContent = name + " · " + turn.line;
    const label = name + " · " + turn.speech.voice;
    get("status").textContent = label;
    await play(name, turn.speech);
    if (active === controller) stop(label);
  } catch {
    if (active === controller) stop("Sample unavailable. Check the selected voice engine.");
  }
}

for (const name of ["Susan", "Walter", "Kyle", "Chip"]) {
  const label = document.createElement("label");
  const select = document.createElement("select");
  select.id = "take" + name;
  const choices = ["A", "B"];
  if (name === "Kyle") choices.push("C · Eager student, 19", "D · Wry intern, 22");
  for (const [index, text] of choices.entries()) {
    const option = document.createElement("option");
    option.value = String(index);
    if (index > 1) youngKyle.push(option);
    option.textContent = text;
    select.append(option);
  }
  takes[name] = 0;
  select.onchange = () => {
    takes[name] = Number(select.value);
    stop("Voice selected for " + name + ".");
  };
  label.append(name + " ", select);
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "▶ Preview";
  button.title = "Preview " + name;
  button.onclick = () => preview(name);
  const group = document.createElement("div");
  group.append(label, button);
  get("takes").append(group);
}
