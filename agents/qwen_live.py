"""Single persistent MLX worker for the sequential Live Office server."""
import json
import os
from pathlib import Path
import select
import subprocess

from agents.german import LINES

ROOT = Path(__file__).resolve().parents[1]
_worker = None


def read_voice(path):
    import numpy as np
    from render_table_read import pcm, RATE
    samples = pcm(path)
    voiced = np.flatnonzero(np.abs(samples) > .005)
    if not voiced.size:
        raise ValueError("Silent Qwen recording")
    return samples[:voiced[-1] + RATE // 5]


def record(line, speaker, take, temp):
    global _worker
    label = f"Qwen {'ABCD'[take]}"
    sample = ROOT / "output/studio/qwen" / f"{speaker}-{'ABCD'[take]}.wav"
    if line == LINES[speaker] and sample.is_file():
        return read_voice(sample), label
    if _worker is None or _worker.poll() is not None:
        env = dict(os.environ, HF_HUB_OFFLINE="1")
        env.pop("PYTHONPATH", None)
        _worker = subprocess.Popen(
            [ROOT / ".venv/bin/python", "-u", "-m", "casting.qwen", "--live"],
            cwd=ROOT, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    path = temp / "qwen.wav"
    try:
        _worker.stdin.write(json.dumps([speaker, take, line, str(path)]) + "\n")
        _worker.stdin.flush()
        if not select.select([_worker.stdout], [], [], 60)[0]:
            raise TimeoutError("Qwen speech timed out")
        if _worker.stdout.readline().strip() != "ok":
            raise RuntimeError("Qwen speech failed")
    except Exception:
        _worker.kill()
        _worker.wait()
        _worker = None
        raise
    return read_voice(path), label
