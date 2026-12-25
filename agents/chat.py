"""Local voice chat with the animated cast. Run python -m agents.chat."""
import argparse
from ipaddress import IPv4Address, IPv4Network
import base64
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

from agents.live import Actor, CAST, GOALS, ROOT, ask
from agents import episodes, german, qwen_live, personality as sheets
from agents.mlx_provider import DEFAULT, MLX

LAN = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))

OPTIONS = SimpleNamespace(model=DEFAULT, words=30, tokens=128, temperature=.75,
                          retries=2, timeout=60)


def stage():
    sys.path.insert(0, str(ROOT / "engine"))
    from export_web_episode import compile_layers
    from render_scene_plan import FPS, OFFICE, actors, idle_track, monitor

    cast = {"Susan": 135, "Walter": 355, "Kyle": 565, "Chip": 800}
    backdrop = OFFICE + monitor(["TEAM MEETING", "Viewer connected", "LOCAL  /  LIVE"])
    count = FPS * 30
    frames = ([backdrop, *(actors({name: x}, None, "X", {}, idle)
                           for name, x in cast.items())] for idle in idle_track([], count))
    data = compile_layers("Office", count, frames)
    data["positions"] = cast
    data["layouts"] = episodes.POSITIONS
    data["cast"] = list(cast)
    data["poses"] = {}
    for name, x in cast.items():
        poses = data["poses"][name] = {}
        for shape in "ABCDEFGHX":
            poses[shape] = len(data["layers"])
            data["layers"].append(actors({name: x}, name, shape, {}, (None, (None, 0))))
    return data


class Studio:
    """Reuse the production voices and align each line to the actual PCM audio."""
    pipeline = None

    def record(self, speaker, line, language="en", take=0, engine="classic"):
        from render_scene_plan import PIPER_MODEL, RATE, lip_sync, voice

        if language == "en" and speaker != "Susan" and self.pipeline is None:
            from kokoro import KPipeline
            self.pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M", device="cpu")
        with TemporaryDirectory() as folder:
            temp = Path(folder)
            if language == "de":
                backend = qwen_live if engine == "qwen" else german
                samples, label = backend.record(line, speaker, take, temp)
            else:
                samples = voice(line, speaker, self.pipeline, PIPER_MODEL, temp)
            cue = dict(speaker=speaker, line=line, language=language, start_sample=0, end_sample=len(samples))
            lip_sync([cue], samples, RATE, temp)
            wav = base64.b64encode((temp / "0.wav").read_bytes()).decode("ascii")
            return dict(wav=wav, cues=cue["mouth_cues"], voice=label if language == "de" else speaker)


def validate(data):
    if not isinstance(data, dict) or data.get("target") not in [*GOALS, "Everyone"]:
        raise ValueError
    turns = data.get("turns")
    if not isinstance(turns, list) or not 1 <= len(turns) <= 20:
        raise ValueError
    for turn in turns:
        if (not isinstance(turn, dict) or set(turn) != {"speaker", "line"}
                or turn["speaker"] not in [*GOALS, "Viewer"]
                or not isinstance(turn["line"], str) or not turn["line"].strip()
                or len(turn["line"]) > 500):
            raise ValueError
    if not any(t["speaker"] == "Viewer" for t in turns):
        raise ValueError
    return data["target"], turns


def reply(provider, target, turns, profiles=None, report=None, language="en"):
    profiles = profiles or sheets.profiles()
    transcript = json.dumps(turns, ensure_ascii=False)
    question = next(t["line"] for t in reversed(turns) if t["speaker"] == "Viewer")
    context = f"Live office sitcom. Conversation in order: {transcript}\n"
    cue = "Answer the viewer directly."
    if turns[-1]["speaker"] != "Viewer":
        cue = "React to the last line with a new angle on the viewer's question."
    if target == "Everyone":
        used = set()
        for turn in reversed(turns):
            if turn["speaker"] == "Viewer":
                break
            used.add(turn["speaker"])
        choices = [n for n in GOALS if n not in used] or list(GOALS)

        phase = "Opening" if not used else "Closing" if len(choices) == 1 else "Escalation"
        director = profiles["Director"]
        brief = director[phase] + " " + director["Comedy rules"]

        if language == "de":
            brief += " Give the tactic in German. Keep character names unchanged."

        def parse(obj):
            if obj["speaker"] not in choices:
                raise ValueError(f"Choose from {choices}")
            tactic = obj.get("tactic", "")
            if not isinstance(tactic, str) or len(tactic) > 180:
                raise ValueError
            return obj["speaker"], tactic

        try:
            target, tactic = ask(provider, "Director", CAST + " " + brief +
                                 ' Choose an eligible speaker and a short private acting cue. '
                                 'Return JSON {"speaker":"name","tactic":"five words"}.', [],
                                 context + f"{cue} Choose from {choices}", OPTIONS, parse)
        except ValueError:
            target = min(choices, key=lambda n: sum(t["speaker"] == n for t in turns))
            tactic = ""
        cue += " " + (tactic or director[phase])
        if report is not None:
            report.update(phase=phase, tactic=tactic or director[phase])
    profile = profiles[target]
    opts = SimpleNamespace(**vars(OPTIONS), aim=5 + round(profile["Verbosity"] * .18))
    actor = Actor(target, provider, opts, sheets.direction(profile) +
                  "\nUse a running joke only when it fits. Respond to the actual question.")
    if language == "de":
        cue += " Antworte ausschließlich auf Deutsch, auch bei englischen Fragen."
        actor.system += " Write the line in idiomatic spoken German. Keep JSON keys unchanged."
        if target == "Susan":
            actor.system += " Use polite Austrian German with occasional natural Viennese expressions."
    previous = [t for t in turns if t["speaker"] == target]
    if previous:
        actor.history.append(dict(role="assistant", content=json.dumps({"line": previous[-1]["line"]})))
    recent = [t for t in turns if t["speaker"] != "Viewer"]
    result = actor.speak(context + f"You are {target}. {cue} Viewer said: {json.dumps(question)}. "
                         "Add something specific. Do not echo a colleague or call anyone Viewer.",
                         recent)
    return {"speaker": target, "line": result["line"]}


class Handler(BaseHTTPRequestHandler):
    def respond(self, body, kind="application/json", download=None):
        self.send_response(200)
        self.send_header("Content-Type", kind if kind.startswith(("image/", "video/", "audio/", "application/zip")) else kind + "; charset=utf-8")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Viewer interrupted this turn.

    def editor_allowed(self):
        ip, port = self.connection.getsockname()[:2]
        host = ip + (f":{port}" if port != 80 else "")
        if self.headers.get("Host") != host:
            return False
        peer = self.client_address[0]
        if ip == peer == "127.0.0.1":
            return True
        return all(any(IPv4Address(address) in network for network in LAN)
                   for address in (ip, peer))

    def do_GET(self):
        if self.path.startswith("/cuts/"):
            if not self.editor_allowed():
                return self.send_error(403)
            try:
                file = episodes.job_file(self.path)
                if file.name == "status" and (file.parent / "draft.json").is_file():
                    state = self.server.renders.state(file)
                    review = file.parent / "review.txt"
                    return self.respond(json.dumps({"state":state, "output":episodes.output_format(file.parent),
                        "review":review.read_text() if review.exists() else ""}).encode())
                if file.parent.name == "web-build":
                    return self.respond(file.read_bytes(), episodes.WEB_FILES[file.name])
                if file.name == "web-build.zip":
                    return self.respond(file.read_bytes(), "application/zip", file.parent.name + "-web-build.zip")
                if file.suffix == ".mp4":
                    return self.respond(file.read_bytes(), "video/mp4", file.parent.name + ".mp4")
                return self.respond(file.read_bytes())
            except (ValueError, OSError):
                return self.send_error(404)
        if self.path in ("/studio", "/profiles", "/episodes", "/season"):

            if not self.editor_allowed():
                return self.send_error(403, "Use the numeric LAN address or 127.0.0.1 on the server Mac")
            if self.path == "/season":
                return self.respond(json.dumps(episodes.SEASON).encode())
            if self.path == "/profiles":
                return self.respond(json.dumps(dict(defaults=sheets.DEFAULTS, saved=sheets.profiles(),
                                                    questions=sheets.QUESTIONS)).encode())
        if self.path not in self.server.files:
            return self.send_error(404)
        self.respond(*self.server.files[self.path])

    def episode_action(self, data):
        if self.path == "/episode/read":
            turn = episodes.line(data, list(GOALS))
            if not self.server.studio:
                return self.send_error(503)
            try:
                result = self.server.studio.record(turn["speaker"], turn["line"])
            except Exception:
                return self.send_error(503)
        else:
            draft = episodes.validate(data)
            if self.path == "/episode/render":
                result = {"job":self.server.renders.start(draft, data.get("output", "mp4"))}
            else:
                try:
                    result = episodes.write(self.server.provider, draft, data.get("note", ""))
                except (TimeoutError, ValueError):
                    return self.send_error(503)
        self.respond(json.dumps(result).encode())

    def do_POST(self):
        ip, port = self.connection.getsockname()[:2]
        origin = f"http://{ip}" + (f":{port}" if port != 80 else "")
        actions = ("/episode/write", "/episode/render", "/episode/read")
        if self.path != "/turn" and (self.path not in ("/profiles", "/audition", *actions)
                                     or not self.editor_allowed()):
            return self.send_error(403)
        if (self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
            if self.path in actions:
                return self.episode_action(data)
            profiles = sheets.profiles()
            if self.path != "/turn":
                name = data.get("name")
                profile = sheets.check(name, data.get("profile"))
                if self.path == "/profiles":
                    if data.get("original") != profiles[name]:
                        return self.send_error(409)
                    sheets.save_profile(name, profile)
                    return self.respond(b'{"saved":true}')
                profiles[name] = profile
                data["target"] = "Everyone" if name == "Director" else name
            language = data.get("language", "en")
            engine = data.get("engine", "classic")
            if engine not in ("qwen", "classic"):
                raise ValueError
            takes = data.get("takes", {})
            if language not in ("en", "de") or not isinstance(takes, dict) or any(
                    name not in GOALS or type(take) is not int
                    or take not in range(4 if engine == "qwen" and name == "Kyle" else 2)
                    for name, take in takes.items()):
                raise ValueError
            rehearsal = self.path == "/turn" and data.get("rehearsal") is True
            if rehearsal:
                target = data.get("target")
                if language != "de" or target not in list(german.LINES):
                    raise ValueError
            else:
                target, turns = validate(data)
        except episodes.RenderBusy:
            return self.send_error(409)
        except OSError:
            return self.send_error(500)
        except (ValueError, RecursionError):
            return self.send_error(400)
        try:
            report = {}
            if rehearsal:
                answer = dict(speaker=target, line=german.LINES[target])
            else:
                answer = reply(self.server.provider, target, turns, profiles, report, language)
        except (TimeoutError, ValueError):
            return self.send_error(503)
        if self.server.studio and data.get("speech") is True:
            try:
                answer["speech"] = self.server.studio.record(**answer, language=language, engine=engine,
                                                             take=takes.get(answer["speaker"], 0))
            except Exception as error:
                logging.warning("Speech unavailable for %s (%s)", answer["speaker"], type(error).__name__)
        if self.path == "/audition" and report:
            answer["direction"] = report
        self.respond(json.dumps(answer).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1",
                        help="IPv4 bind address (0.0.0.0 for all interfaces)")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--text-only", action="store_true")
    args = parser.parse_args()
    os.environ["UV_OFFLINE"] = "1"
    os.environ.setdefault("UV_PYTHON", sys.executable)
    with HTTPServer((args.host, args.port), Handler) as server:
        server.files = {"/stage": (json.dumps(stage()).encode(), "application/json")}
        for path, kind in [("/", "text/html"), ("/favicon.ico", "image/x-icon"), ("/chat.js", "text/javascript"),
                           ("/episodes", "text/html"), ("/episodes.js", "text/javascript"),
                           ("/episodes.css", "text/css"), ("/studio", "text/html"), ("/studio.js", "text/javascript"),
                           ("/performance.js", "text/javascript"), ("/booth.css", "text/css"),
                           ("/chat.css", "text/css")]:
            filename = {"/": "chat.html", "/studio": "booth.html", "/episodes": "episodes.html"}.get(path, path[1:])
            server.files[path] = ((ROOT / "web" / filename).read_bytes(), kind)
        server.renders = episodes.Renders()
        server.provider = MLX(None)
        server.studio = None if args.text_only else Studio()
        if server.studio:
            print("Warming up local speech…", flush=True)
            try:
                server.studio.record("Walter", "Testing.")
            except Exception as error:
                logging.warning("Voice warmup failed (%s). Will retry on demand.", type(error).__name__)
        print(f"Office listening on {args.host}:{server.server_port}", flush=True)
        server.serve_forever()
