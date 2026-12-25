"""Offline autonomous cast. Run from the checkout with python -m agents.live."""
import argparse
import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from types import SimpleNamespace

from agents.mlx_provider import DEFAULT, MLX
from engine.scene_plan import ACTIONS, validate_plan

ROOT = Path(__file__).resolve().parents[1]
CAST = (ROOT / "bible/characters.md").read_text().splitlines()[1].split("Use flat shapes")[0]
GOALS = {
    "Susan": ("You're the accountant holding this startup together. Win a second customer. "
              "Sound politely Australian even when furious. Count actual dollars. "
              "Your weapon is the perfectly reasonable question nobody wants to answer."),
    "Walter": ("You're the veteran engineer who has to fix Kyle's demos. You like things that work. "
               "Dry, weary, conversational. Deflate a grand claim with one embarrassingly ordinary fact. "
               "Leave a beat before the shortest possible last word."),
    "Kyle": ("You're the excitable founder. You sincerely love your own AI inventions. "
             "Sell every bug as a premium feature. Give it a ludicrous product name. "
             "You can barely contain your excitement. Walter's approval matters to you."),
    "Chip": ("You're the robot intern angling for a promotion. Speak like a solemn automated receipt. "
             "Take requests painfully literally. Optimise a number even if it ruins a person's day. "
             "Announce the absurd result as a routine administrative success."),
}
OPENING = ("The office camera is rolling. Susan's filming a sales video for their AI startup. "
         "Their ONLY customer is a bakery. The product is a website for ordering bread.")
SCENE = OPENING + " Kyle’s AI removed the Cancel button. Nobody can cancel orders."
CALLBACK = ("Susan promised a free trial. A customer wants to cancel. The cancel button was deleted. "
            "Tell them which nonexistent button to click. Play it completely straight.")
INTRO = [
    "Give your name and job. Welcome viewers to our startup and promise how easy ordering bread is.",
    "Name yourself as the engineer. Describe how easy cancelling a bread order used to be.",
    "Name yourself as founder. Confess excitedly why your AI removed the Cancel button.",
    "Give your name and intern title. Boast about zero cancellations since removing the button.",
]

# Goals constrain the situation. Actors supply all product names, numbers and jokes.
BEATS = (
    "Challenge the last claim. What happens when a customer orders one loaf too many?",
    "Answer the question with one specific, absurd example.",
    "Demonstrate the absurd process of trying to cancel that extra loaf.",
    "React to that exact process. Who benefits when the customer can't cancel?",
    "Defend the missing button using a dubious statistic.",
    "The bakery is on the phone. Reveal a consequence of the stuck order.",
    "Argue over who pays for that extra bread. Make the cost concrete.",
    "Push that cost onto a colleague and explain why.",
    "Propose a ridiculous way to make money from this exact problem.",
    "Find a fatal flaw in that proposal. Make it personal.",
    "Try selling the proposal to the camera despite the flaw.",
    "Someone tries to restore the Cancel button. What stands in the way?",
    "Respond to that obstacle with a surprisingly cheap workaround.",
    "The baker now wants to cancel our software. React to losing our only customer.",
    "Point out the irony of trying to cancel a service with no Cancel button.",
)


def ask(provider, name, system, history, context, opts, parse):
    for attempt in range(opts.retries + 1):
        raw = provider.generate(name, system, history, context, opts)
        try:
            obj, _ = json.JSONDecoder().raw_decode(raw[raw.index("{"):])
            return parse(obj)
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            if attempt == opts.retries:
                raise ValueError(f"{name} failed validation: {raw}") from error
            context += f"\nTry again. {error}. Return only the requested JSON."


def clean(value):
    if not isinstance(value, str):
        raise ValueError("Expected a string")
    line = re.sub(r"[\U0001F000-\U0001FAFF\ufe0f]", "", value).strip()
    if not line or re.search(r"[*\[\]\n]|(?:Kyle|Walter|Susan|Chip)\s*:", line, re.I):
        raise ValueError("Spoken words only, no labels or stage directions")
    return line


class Actor:
    def __init__(self, name, provider, opts, personality=None):
        self.name, self.provider, self.opts = name, provider, opts
        self.history = []
        self.system = (f"You are {name}. {personality or GOALS[name]} Stay in character. Keep responses short "
                       f"and funny. Only speak your own line. No narration, emoji or stage directions. "
                       f"One or two short sentences, about {getattr(opts, 'aim', 12)} words, maximum {opts.words}. "
                       'Return JSON {"line":"spoken words","gesture":"action"}. Allowed actions: '
                       + ", ".join(sorted(ACTIONS[name])))

    def speak(self, context, previous, intro=False, remaining=None):
        def parse(obj):
            if obj.get("speaker", self.name) != self.name:
                raise ValueError("Wrong speaker")
            line = clean(obj["line"])
            if not intro:
                line = re.sub(rf"^{self.name}[,:!]\s+", "", line, flags=re.I)
            if not intro and re.search(rf"\b{self.name}\b", line, re.I):
                raise ValueError("Do not address yourself")
            if intro and not re.search(rf"\b{self.name}\b", line, re.I):
                raise ValueError(f"Say your name {self.name}")
            if remaining == 2 and ("?" in line or not re.search("cancel", line, re.I)
                                 or not re.search("trial", line, re.I)):
                raise ValueError("Promise a free trial using the words trial and cancel. No question")
            if remaining == 1 and (len(line.split()) > 8 or "?" in line):
                raise ValueError("End with a statement of eight words or fewer")
            if len(line.split()) > self.opts.words:
                raise ValueError(f"Shorten to {self.opts.words} words or less")
            if any(SequenceMatcher(None, line.lower(), t["line"].lower()).ratio() > .78 for t in previous):
                raise ValueError("New joke please")
            action = obj.get("gesture")
            return dict(speaker=self.name, line=line, language="en",
                        acting={self.name: action} if action in ACTIONS[self.name] else {})

        # Keep the actor's own deliveries without replaying obsolete scene directions.
        memory = []
        if self.history and remaining not in (1, 2):
            memory = [dict(role="user", content="Your previous delivery:"), self.history[-1]]
        system = self.system.replace("about 12 words", "about five words") if remaining == 1 else self.system
        turn = ask(self.provider, self.name, system, memory, context, self.opts, parse)
        self.history.extend([dict(role="user", content=context),
                             dict(role="assistant", content=json.dumps({"line": turn["line"]}))])
        return turn


def direct(provider, opts, turns, transcript, remaining):
    if len(turns) < len(INTRO):
        return list(GOALS)[len(turns)], INTRO[len(turns)]
    if remaining == 2:
        return "Susan", "Look into the camera. Promise viewers they can cancel their free trial anytime. No questions."
    if remaining == 1:
        beat = ("Final punchline. Undercut Susan's promise using the missing Cancel button. "
                "Give an absurdly simple instruction for cancelling that is impossible to follow. Eight words maximum.")
        choices = ["Walter", "Chip"]
    else:
        # Advance through the argument once, even with a different turn budget.
        elapsed = len(turns) - len(INTRO)
        beat = BEATS[len(BEATS) * elapsed // (elapsed + remaining - 2)]
        counts = {n: sum(t["speaker"] == n for t in turns) for n in GOALS}
        choices = [n for n in GOALS if n != turns[-1]["speaker"]
                   and (remaining != 3 or n != "Susan")]
        floor = min(counts[n] for n in choices)
        choices = [n for n in choices if counts[n] <= floor + 1]
    system = (CAST + "\nDirect this sitcom. Choose an eligible speaker. Give a five-word private verbal tactic "
              "that responds to the last line using a detail already established. "
              "Never invent dialogue, new events or another problem. "
              'Return JSON {"speaker":"name","objective":"brief tactic"}.')
    context = f"{SCENE}\n{transcript}\n{beat} Choose from {choices}."
    def parse(obj):
        if obj["speaker"] not in choices or not obj["objective"].strip():
            raise ValueError(f"Choose one of {choices} and give an objective")
        goal = CALLBACK if remaining == 1 else beat + " Tactic: " + obj["objective"]
        return obj["speaker"], goal
    try:
        return ask(provider, "Director", system, [], context, opts, parse)
    except ValueError:
        speaker = min(choices, key=lambda n: sum(t["speaker"] == n for t in turns))
        return speaker, CALLBACK if remaining == 1 else beat


def perform(provider, opts, providers=None):
    providers = providers or {}
    actors = {n: Actor(n, providers.get(n, provider), options(opts, n)) for n in GOALS}
    director = providers.get("Director", provider)
    turns = []
    remaining = opts.turns
    events = []
    while remaining:
        if opts.interactive:
            message = input("Viewer (Enter to skip)> ")
            if message:
                events.append(f"Viewer before turn {len(turns)+1}: {message}")
        transcript = "\n".join([f"{t['speaker']}: {t['line']}" for t in turns] + events)
        name, goal = direct(director, options(opts, "Director"), turns, transcript, remaining)
        intro = len(turns) < len(INTRO)
        if remaining == 1:
            # A short cue stops the small model from parroting the sales pitch.
            context = goal
        elif remaining == 2:
            context = f"{SCENE}\nThe sales video is ending.\n{name}, {goal}"
        else:
            setting = OPENING if len(turns) < 2 else SCENE
            instruction = "Introduce yourself in first person." if intro else "Reply to the last speaker."
            context = (f"{setting}\nOn camera so far:\n{transcript}\nYou are {name}. {GOALS[name]} "
                       f"{instruction} {goal} Speak naturally. No commentary.")
        turn = actors[name].speak(context, turns, intro, remaining=remaining)
        turns.append(turn)
        print(name, turn["line"], flush=True)
        save(opts.out / "transcript.json", turns)
        remaining -= 1
        estimate = sum(len(t["line"].split()) / 2.55 + .32 for t in turns)
        if remaining > 2 and name != "Susan" and estimate >= opts.seconds - 28:
            remaining = 2
    return turns


def export(provider, opts, turns):
    cards = {}
    scenes = []
    for i, turn in enumerate(turns):
        def translate(obj):
            return {k: clean(obj[k]) for k in ("de", "es")}
        sub = ask(provider, "Subtitles", 'Translate English dialogue into German and Spanish. '
                  'Only return JSON {"de":"German translation","es":"Spanish translation"}.',
                  [], turn["line"], SimpleNamespace(**{**vars(opts), "temperature": 0.1}), translate)
        if i % 4 == 0:
            card = str(i // 4)
            cards[card] = ["Meet the Team", "Take 1", "Recording"]
            scenes.append(dict(set="office", cast={"Susan":135,"Walter":355,"Kyle":565,"Chip":800},
                               card=card, lead_seconds=.5, tail_seconds=.6, dialogue=[]))
        scenes[-1]["dialogue"].append({**turn, **sub})
    if turns[-1]["acting"].get("Walter") == "stare" and len(scenes[-1]["dialogue"]) > 1:
        last = scenes[-1]["dialogue"].pop()
        scenes.append({**scenes[-1], "lead_seconds": .45, "dialogue": [last]})
    scenes[-1]["tail_seconds"] = 2
    return validate_plan(dict(episode="S01E00", title="Meet the Team", minimum_seconds=90,
                              maximum_seconds=opts.seconds, cards=cards, scenes=scenes))


def options(opts, name):
    return SimpleNamespace(**{**vars(opts), "model": getattr(opts, name.lower()) or opts.model})


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "pilots/S01E00/mlx")
    parser.add_argument("--model", default=DEFAULT)
    for name in [*GOALS, "Director"]:
        parser.add_argument("--" + name.lower())
    for key, default in dict(seed=42, turns=21, words=18, tokens=128, retries=2,
                             seconds=120, timeout=60, temperature=.8).items():
        parser.add_argument("--"+key, type=type(default), default=default)
    parser.add_argument("--interactive", action="store_true")
    parser.add_argument("--translate-only", action="store_true")
    opts = parser.parse_args()
    if opts.turns < 6 or opts.seconds < 90 or opts.retries < 0 or min(opts.tokens, opts.words, opts.timeout)<1:
        parser.error("Need six turns, 90 seconds, nonnegative retries and positive generation limits")
    opts.out.mkdir(parents=True, exist_ok=True)
    return opts


if __name__ == "__main__":
    args = arguments()
    if not args.translate_only and (args.out / "transcript.json").exists():
        raise SystemExit("Select a fresh --out directory to preserve the previous take")
    model = MLX(args.out / "raw.jsonl", args.seed)
    transcript = (json.loads((args.out / "transcript.json").read_text())
                  if args.translate_only else perform(model, args))
    save(args.out / "S01E00-scenes.json", export(model, args, transcript))
