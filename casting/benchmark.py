"""Run the same audition for each cast member and preserve raw takes."""
import json
from statistics import median

from agents.live import Actor, GOALS, MLX, arguments, options, save

PROMPTS = [
    "Why are debuggers still buggy?",
    "Chip has just been promoted to CEO.",
    "Susan has canceled the GPU budget.",
    "Kyle claims to have achieved AGI.",
    "Walter discovers that the company has migrated to JavaScript.",
    "The company needs a promotional video.",
    "A coworker called your work a waste of money. Respond to the criticism.",
    "Continue this conversation with a new joke. Do not repeat earlier jokes.",
]


def benchmark(provider, opts):
    results = []
    for name in GOALS:
        actor = Actor(name, provider, options(opts, name))
        previous = []
        for prompt in PROMPTS:
            try:
                context = prompt
                if previous and prompt == PROMPTS[-1]:
                    context += " Earlier lines: " + " ".join(t["line"] for t in previous)
                turn = actor.speak(context, previous)
                previous.append(turn)
                results.append(dict(prompt=prompt, **turn))
            except (ValueError, TimeoutError) as exc:
                results.append(dict(speaker=name, prompt=prompt, error=str(exc)))
    return results


if __name__ == "__main__":
    opts = arguments()
    log = opts.out / "casting.jsonl"
    if log.exists():
        raise SystemExit("Select a fresh --out directory for the benchmark")
    results = benchmark(MLX(log, opts.seed), opts)
    save(opts.out / "audition.json", results)
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    print(len(results), "takes,", sum("error" in r for r in results), "failures,", len(calls), "calls")
    for key in ("first", "seconds", "tokens_per_second"):
        print(key, median(c[key] for c in calls))
    print("peak GB", max(c["peak_gb"] for c in calls))
