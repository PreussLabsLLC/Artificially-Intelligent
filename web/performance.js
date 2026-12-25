"use strict";
const get = id => document.getElementById(id);
let audio = null;
let speaking = null;

async function animate() {
  const {changes, layers, fps, frames, cast, poses, positions, layouts} = await (await fetch("/stage")).json();
  const stage = get("stage");
  if (stage.dataset?.studio) {
    const frame = () => {
      const name = stage.dataset.actor;
      stage.setAttribute("viewBox", positions[name] ?
        `${positions[name]-112} ${name === "Chip" ? 245 : 70} 224 ${name === "Chip" ? 224 : 360}` :
        "0 0 960 540");
    };
    stage.onchange = frame;
    frame();
  }
  const groups = changes[0][1].map(() =>
    stage.appendChild(document.createElementNS(stage.namespaceURI, "g")));
  let previous = [];
  let portrait;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  function draw(time) {
    if (reduced.matches) time = 0;
    const frame = Math.floor(time * fps / 1000) % frames;
    const ids = changes.findLast(([start]) => start <= frame)[1].slice();
    if (speaking && !reduced.matches) {
      const {speaker, start, cues} = speaking;
      const elapsed = audio.currentTime - start;
      const cue = cues.find(c => c.start <= elapsed && elapsed < c.end);
      ids[1 + cast.indexOf(speaker)] = poses[speaker][cue?.value ?? "X"];
    }
    const actor = stage.dataset?.actor;
    const lineup = stage.dataset?.cast;
    if (lineup !== undefined && stage.dataset.drawn !== lineup) {
      const selected = lineup ? lineup.split(",") : [];
      groups.slice(1).forEach((group, i) => {
        const slot = selected.indexOf(cast[i]);
        group.style.display = slot >= 0 ? "" : "none";
        if (slot >= 0) group.setAttribute("transform",
          "translate(" + (layouts[selected.length][slot] - positions[cast[i]]) + " 0)");
      });
      stage.dataset.drawn = lineup;
    }
    if (portrait !== actor) {
      groups.forEach((group, i) => {
        group.style.display = positions[actor] && i > 0 && cast[i-1] !== actor ? "none" : "";
      });
      portrait = actor;
    }
    ids.forEach((id, i) => {
      if (previous[i] !== id) groups[i].innerHTML = layers[id];
    });
    previous = ids;
    requestAnimationFrame(draw);
  }
  draw(0);
}
animate().catch(() => get("status").textContent = "Office animation unavailable.");

function play(speaker, {buffer, cues}) {
  return new Promise(resolve => {
    const source = audio.createBufferSource();
    source.buffer = buffer;
    source.connect(audio.destination);
    source.onended = () => {
      if (speaking?.source === source) speaking = null;
      source.disconnect();
      resolve();
    };
    speaking = {speaker, source, cues, start:audio.currentTime};
    source.start(speaking.start);
  });
}
