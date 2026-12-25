"""Offline German voices for live meetings."""
from functools import lru_cache
from pathlib import Path
import wave
import re
import subprocess

LINES = {
    "Susan": "Grüß Gott! Das geht sich schon aus, wenn wir das Budget verdoppeln.",
    "Walter": "Früher nannten wir das einen Fehler. Heute ist es künstliche Intelligenz.",
    "Kyle": "Wir brauchen keine Strategie. Wir haben jetzt vier Grafikkarten!",
    "Chip": "Problem gelöst. Ich habe die Besprechung gelöscht.",
}
MODEL = Path(__file__).resolve().parents[1] / "output/studio/german/thorsten.onnx"
# Emotion, length scale, pitch ratio. Keep Walter low and Kyle animated.
CAST = {
    "Walter": (("neutral", 1.00, .88), ("sleepy", .89, .98)),
    "Kyle": (("neutral", .91, 1.06), ("surprised", .96, 1.03)),
}


@lru_cache
def model():
    from piper import PiperVoice
    return PiperVoice.load(str(MODEL))


@lru_cache
def voices():
    listing = subprocess.check_output(["say", "-v", "?"], text=True)
    return re.findall(r"^(.+?)\s+(de_(?:DE|CH|AT))\s+", listing, re.M)


def susan_voice(take):
    if take == 0:
        for locale in ("de_AT", "de_CH"):
            for voice, region in voices():
                if region == locale:
                    return voice, region
    return "Anna", "de_DE"


def record(line, speaker, take, temp):
    from render_table_read import pcm
    path = temp / "line.wav"
    if speaker == "Susan":
        name, region = susan_voice(take)
        path = temp / "line.aiff"
        subprocess.run(["say", "-v", name, "-r", ("166", "180")[take], "-o", str(path), "-f", "-"],
                       input=line.replace("[", "").replace("]", ""), text=True, check=True, timeout=20)
        samples = pcm(path, ("-af", "aresample=24000,asetrate=25440") if take else ())
        return samples, f"{name.split()[0]} · {region}"
    if speaker in CAST and MODEL.exists():
        from piper import SynthesisConfig
        emotion, length, pitch = CAST[speaker][take]
        voice = model()
        config = SynthesisConfig(speaker_id=voice.config.speaker_id_map[emotion], length_scale=length)
        with wave.open(str(path), "wb") as out:
            voice.synthesize_wav(line, out, syn_config=config)
        filters = f"asetrate={round(voice.config.sample_rate * pitch)},aresample=24000"
        return pcm(path, ("-af", filters)), f"Thorsten · {emotion}"
    # A robot for Chip and an explicit male fallback on machines without the model.
    variant, pitch, speed = {
        "Chip": (("m3", 42, 175), ("m6", 49, 190)),
        "Walter": (("m2", 26, 150), ("m4", 32, 155)),
        "Kyle": (("m1", 51, 185), ("m7", 55, 192)),
    }[speaker][take]
    subprocess.run(["espeak-ng", "-v", "de+" + variant, "-p", str(pitch), "-s", str(speed),
                    "-w", str(path), "--stdin"], input=line, text=True, check=True, timeout=20)
    return pcm(path), f"eSpeak NG · {variant}"
