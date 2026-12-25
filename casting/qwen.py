"""Run .venv/bin/python -m casting.qwen with mlx-audio 0.6.13 and a cached model."""
import json
import os
import sys
from pathlib import Path
from time import perf_counter
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

from agents.german import LINES

MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16"
OUT = Path(__file__).resolve().parents[1] / "output/studio/qwen"
DIRECTIONS = {
    "Susan": (
        "A woman in her forties from Vienna speaking Austrian German with a gentle Viennese accent. Warm, composed, almost too polite. A hint of irony on the last word.",
        "A mature female speaker of Swiss Standard German with a clear Swiss accent. Soft, precise, quietly amused, as though delivering bad news with a smile.",
    ),
    "Walter": (
        "A sixty-year-old German male engineer with a deep, slightly gravelly bass voice. Tired and unimpressed. A dry pause before the punchline. Natural conversational German.",
        "A fifty-year-old man from northern Germany speaking in a resonant low baritone. Understated sardonic humor, clipped phrasing, very matter of fact.",
    ),
    "Kyle": (
        "A young German man in his late twenties, bright male tenor, energetic startup founder from Berlin. Talks quickly, building excitement, very proud of his solution.",
        "An overconfident German man of thirty, clear youthful mid-range male voice, casual persuasive delivery with a grin. Put delighted emphasis on vier.",
        "A 19-year-old German male university freshman, light clear youthful tenor, eager and slightly breathless. Informal spoken German, spontaneous rising inflections, excited to share his first big idea.",
        "A 22-year-old male Berlin software intern, relaxed youthful male voice with a mischievous smile. Speaks casual German with quick, playful timing and understated confidence.",
    ),
    "Chip": (
        "A young male German AI assistant with a smooth, clear male voice, calm, measured, crisp consonants, almost mechanical precision. The second sentence is completely deadpan.",
        "A cheerful male German customer service assistant. Light male tenor, exceptionally clear diction, absurdly happy to report success. A small pause between sentences.",
    ),
}


def render(model, name, index, line, path):
    seed = 572 + 2 * list(DIRECTIONS).index(name) + index
    if index >= 2:
        seed = 850 + index
    mx.random.seed(seed)
    start = perf_counter()
    chunks = []
    for result in model.generate_voice_design(
        text=line, instruct=DIRECTIONS[name][index], language="german",
        stream=True, streaming_interval=.64, max_tokens=180,
    ):
        part = np.asarray(result.audio, dtype=np.float32).ravel()
        if not part.size:
            continue
        if not chunks:
            first = perf_counter() - start
        chunks.append(part)
        rate = result.sample_rate
    elapsed = perf_counter() - start
    audio = np.concatenate(chunks)
    peak = np.abs(audio).max()
    if not np.isfinite(peak) or peak < .001:
        raise ValueError(f"Invalid audio for {name}")
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes((audio / peak * 30000).astype("<i2").tobytes())
    stats = dict(file=path.name, seed=seed, first=round(first, 3), total=round(elapsed, 3),
                 seconds=round(len(audio) / rate, 3), chunks=len(chunks))
    print(stats, flush=True)
    return stats


def serve():
    # Keep model diagnostics off the response pipe, including native output.
    responses = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    model = load_model(MODEL)
    for request in sys.stdin:
        name, index, line, path = json.loads(request)
        render(model, name, index, line, Path(path))
        print("ok", file=responses, flush=True)


if __name__ == "__main__" and "--live" in sys.argv:
    serve()
elif __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    start = perf_counter()
    model = load_model(MODEL)
    report = dict(model=MODEL, load=round(perf_counter()-start, 3), takes=[])
    print(report, flush=True)
    for name, directions in DIRECTIONS.items():
        for i in range(len(directions)):
            path = OUT / f"{name}-{'ABCD'[i]}.wav"
            report["takes"].append(render(model, name, i, LINES[name], path))
            report["peak_gb"] = round(mx.get_peak_memory()/1e9, 2)
            (OUT / "timings.json").write_text(json.dumps(report, indent=2))
