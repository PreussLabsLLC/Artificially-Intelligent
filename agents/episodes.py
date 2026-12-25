"""Episode Studio writing, validation and isolated production jobs."""
import json
import re
import subprocess
import shutil
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from agents import personality
from agents.live import ACTIONS, Actor, ROOT, ask, clean
from agents.mlx_provider import DEFAULT, MLX
from engine.scene_plan import validate_plan

SEASON = json.loads((ROOT / "bible/S01-Artificially-Intelligent.json").read_text())["episodes"]
OUTPUT = ROOT / "output" / "studio"
MODES = ("agents", "writer", "interactive")
LIMIT = 48
POSITIONS = {1:[460], 2:[330,620], 3:[230,480,740], 4:[135,355,565,800]}


class RenderBusy(Exception):
    pass

OPTIONS = SimpleNamespace(model=DEFAULT, words=26, tokens=160, temperature=.75,
                          retries=2, timeout=60)
PHASES = ("Opening", "Escalation", "Escalation", "Closing")
BEATS = ("Set up the problem", "Make it worse", "Deliver the payoff", "End on a short callback")


def text(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Missing or oversized text")
    value.encode()
    return " ".join(value.split())


def line(item, cast):
    if not isinstance(item, dict) or item.get("speaker") not in cast:
        raise ValueError("Choose an actor from the selected cast")
    speaker = item["speaker"]
    gesture = item.get("gesture", "")
    if gesture and gesture not in ACTIONS[speaker]:
        gesture = ""
    spoken = re.sub(r"([.!?]),+$", r"\1", text(item.get("line"), 500))
    return dict(speaker=speaker, line=spoken, gesture=gesture)


def validate(data):
    cast = data.get("cast")
    if (not isinstance(cast, list) or not 1 <= len(cast) <= 4
            or any(not isinstance(n, str) or n not in ACTIONS for n in cast)
            or len(set(cast)) != len(cast)):
        raise ValueError("Select at least one actor")
    if not isinstance(data.get("id"), str) or not re.fullmatch(r"S[0-9]{2}E[0-9]{2}", data["id"]):
        raise ValueError("Use an episode ID such as S01E06")
    if data.get("mode") not in MODES or data.get("seconds") not in (30, 60, 90, 120):
        raise ValueError("Invalid production mode or duration")
    turns = data.get("turns")
    if not isinstance(turns, list) or len(turns) > LIMIT:
        raise ValueError("Use at most 48 lines per cut")
    return dict(id=data["id"], title=text(data.get("title"), 90),
                premise=text(data.get("premise"), 1200), mode=data["mode"], cast=cast,
                seconds=data["seconds"], turns=[line(t, cast) for t in turns])


def guided_outline(draft):
    return next((e["outline"] for e in SEASON if e["id"] == draft["id"]
                 and e["premise"] == draft["premise"] and len(draft["cast"]) == 4), [])


def silent_ending(draft):
    outline = guided_outline(draft)
    return bool(outline and "silently" in outline[-1]["description"].lower())


def beat_for(draft, index, total):
    outline = guided_outline(draft)
    if not outline:
        return min(3, 4 * index // total)
    # Reserve the silent outro for a reaction hold after the final spoken beat.
    spoken = outline[:-1] if silent_ending(draft) else outline
    position = (index + .5) * spoken[-1]["end_seconds"] / total
    if index >= total - 1:
        return len(spoken) - 1
    return next((i for i, item in enumerate(spoken) if position < item["end_seconds"]), len(spoken)-1)


def write(provider, draft, note=""):
    profiles = personality.profiles()
    turns, cast = draft["turns"], draft["cast"]
    total = draft["seconds"] // 5
    index = len(turns)
    if index >= LIMIT:
        raise ValueError("Script is full")
    beat = beat_for(draft, index, total)
    outline = guided_outline(draft)
    objective = outline[beat]["description"] if outline else BEATS[beat]
    final = index >= total - 1
    if final:
        objective += " Deliver the final payoff now. No new topic."
    elif beat_for(draft, index + 1, total) == beat:
        objective += " Build toward this beat without resolving it yet."
    phase = "Closing" if final else PHASES[beat]
    instruction = profiles["Director"][phase] + " " + profiles["Director"]["Comedy rules"]
    context = (f"Office sitcom: {draft['title']}. Premise: {draft['premise']}\n"
               f"Only {cast} are on stage. Adapt the story to this cast. "
               f"Line {index+1} of {total}. {objective}\n"
               f"Script so far: {json.dumps(turns[-14:], ensure_ascii=False)}\n")
    if note:
        context += "Override the current beat. Respond directly to this event: " + text(note, 500) + "\n"
    choices = [n for n in cast if not turns or n != turns[-1]["speaker"]] or cast
    unseen = [n for n in choices if not any(t["speaker"] == n for t in turns)]
    if unseen:
        choices = unseen
    if draft["mode"] == "writer":
        def parse(obj):
            result = line(obj, choices)
            result["line"] = clean(result["line"])
            if len(result["line"].split()) > 26 or any(t["line"] == result["line"] for t in turns):
                raise ValueError("Write a new short line")
            return result
        bible = "\n".join(n + ": " + profiles[n]["Background"] + " " + profiles[n]["Speech style"]
                          for n in cast)
        return ask(provider, "Writer", "Write the screenplay as a single comedy writer. " + bible +
                   ' Give one spoken line, about 11 words, no stage directions. '
                   'Return JSON {"speaker":"name","line":"dialogue"}.', [],
                   context + f"Choose from {choices}.", OPTIONS, parse)

    def direct(obj):
        if obj["speaker"] not in choices:
            raise ValueError(f"Choose from {choices}")
        return obj["speaker"], text(obj["tactic"], 180)

    roles = "\n".join(n + ": " + profiles[n]["Motivation"] for n in cast)
    try:
        name, tactic = ask(provider, "Director", instruction + "\n" + roles +
                           '\nReturn JSON {"speaker":"name","tactic":"short acting objective"}.',
                           [], context + f"Choose from {choices}.", OPTIONS, direct)
    except ValueError:
        name, tactic = min(choices, key=lambda n: sum(t["speaker"] == n for t in turns)), objective
    opts = SimpleNamespace(**vars(OPTIONS), aim=5 + round(profiles[name]["Verbosity"] * .17))
    actor = Actor(name, provider, opts, personality.direction(profiles[name]))
    if note:
        tactic += " Mention a specific detail from this viewer direction: " + note
    result = actor.speak(context + f"You are {name}. {tactic} Advance the scene. No repeated lines.",
                         turns[-14:])
    return line(dict(speaker=name, line=result["line"], gesture=result["acting"].get(name, "")), cast)


def plan(provider, draft, progress):
    names = draft["cast"]
    cast = dict(zip(names, POSITIONS[len(names)]))
    cards, scenes = {}, []
    turns = draft["turns"]
    opts = SimpleNamespace(**{**vars(OPTIONS), "temperature":.1, "tokens":512})

    def translate(obj):
        return {k:text(obj[k], 1000) for k in ("de","es")}

    for i, turn in enumerate(turns):
        progress(f"Translating line {i+1} of {len(turns)}")
        sub = ask(provider, "Subtitles", "Translate this English line into German and Latin American Spanish. "
                  'Return only JSON {"de":"German","es":"Spanish"}.', [], turn["line"], opts, translate)
        key = str(beat_for(draft, i, len(turns)))
        if key not in cards:
            cards[key] = [draft["id"], draft["title"][:21], f"Scene {len(scenes)+1}"]
            scenes.append(dict(set="office", cast=cast, card=key, lead_seconds=.45 if i else 2,
                               tail_seconds=.55, dialogue=[]))
        acting = {turn["speaker"]:turn["gesture"]} if turn["gesture"] else {}
        scenes[-1]["dialogue"].append(dict(speaker=turn["speaker"], line=turn["line"], acting=acting,
                                         **{k:textwrap.fill(v, 40) for k,v in sub.items()}))
    scenes[-1]["tail_seconds"] = 5 if silent_ending(draft) else 2
    return validate_plan(dict(episode=draft["id"], title=draft["title"], minimum_seconds=draft["seconds"],
                              cards=cards, scenes=scenes))


class Renders:
    def __init__(self):
        self.process = None

    def state(self, file):
        if file.parent == getattr(self, "folder", None) and self.process.poll() not in (None, 0):
            return "Failed"
        return file.read_text() if file.exists() else "Starting"

    def start(self, draft, output="mp4"):
        if output not in ("mp4", "web-build"):
            raise ValueError("Invalid output format")
        if self.process and self.process.poll() is None:
            raise RenderBusy
        if not draft["turns"]:
            raise ValueError("Write some dialogue first")
        folder = OUTPUT / (draft["id"] + "-" + uuid4().hex)
        folder.mkdir(parents=True)
        (folder / "draft.json").write_text(json.dumps(draft, indent=2))
        (folder / "format").write_text(output)
        with (folder / "render.log").open("w") as log:
            self.process = subprocess.Popen([sys.executable, "-u", "-m", "agents.episodes", str(folder)],
                                            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        self.folder = folder
        return folder.name


WEB_FILES = {"index.html": "text/html", "studio.css": "text/css", "player.js": "text/javascript",
             "episode-data.js": "text/javascript", "episode.json": "application/json",
             "episode.m4a": "audio/mp4"}


def output_format(folder):
    marker = folder / "format"
    return marker.read_text() if marker.exists() else "mp4"


def job_file(path):
    match = re.fullmatch(r"/cuts/(S[0-9]{2}E[0-9]{2}-[a-f0-9]{32})/(.+)", path.partition("?")[0])
    if not match:
        raise ValueError
    name = match[2]
    if name not in ("status", "episode.mp4", "web-build.zip", "plan.json", "draft.json") and not (
            name.startswith("web-build/") and name[len("web-build/"):] in WEB_FILES):
        raise ValueError
    return OUTPUT / match[1] / name


def render(folder):
    def update(message):
        temp = folder / "progress.tmp"
        temp.write_text(message)
        temp.replace(folder / "status")

    try:
        draft = validate(json.loads((folder / "draft.json").read_text()))
        update("Loading the subtitle model")
        script = plan(MLX(None), draft, update)
        path = folder / "plan.json"
        path.write_text(json.dumps(script, indent=2, ensure_ascii=False))
        update("Recording voices and aligning mouths")
        web = output_format(folder) == "web-build"
        renderer = "engine/export_web_episode.py" if web else "engine/render_scene_plan.py"
        destination = folder / ("web-build" if web else "working.mp4")
        with subprocess.Popen([sys.executable, "-u", renderer, str(path), "--output", str(destination)],
                              stdout=subprocess.PIPE, text=True) as child:
            for message in child.stdout:
                print(message, end="")
                if message.startswith("Dialogue check:"):
                    (folder / "review.txt").write_text(message.strip())
                if message.startswith("Recorded scene"):
                    update(message.strip() + " · preparing animation")
                if message.startswith("Rendered "):
                    update("Encoding video and mixing audio")
            if child.wait():
                raise RuntimeError("Renderer failed")
        if web:
            update("Packaging web player")
            archive = shutil.make_archive(str(folder / "working"), "zip", root_dir=destination)
            Path(archive).rename(folder / "web-build.zip")
        else:
            destination.rename(folder / "episode.mp4")
        update("Ready")
    except Exception:
        update("Failed")
        raise


if __name__ == "__main__":
    render(Path(sys.argv[1]))
