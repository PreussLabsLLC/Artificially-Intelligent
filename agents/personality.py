"""Local character sheets for the meeting room and its audition booth."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from agents.live import ROOT

FOLDER = ROOT / "characters"
DEFAULTS = json.loads((FOLDER / "defaults.json").read_text())
TRAITS = {
    "Sarcasm": ("be literal", "use irony"),
    "Optimism": ("anticipate problems", "see opportunity"),
    "Patience": ("get impatient quickly", "remain composed"),
    "Confidence": ("express doubts", "speak with certainty"),
    "Empathy": ("focus on the task", "consider people's feelings"),
    "Verbosity": ("be terse", "elaborate"),
}
QUESTIONS = [
    "Why should I invest in your company?",
    "What do you think of artificial intelligence?",
    "Who is responsible for the electricity bill?",
    "What would you do if you won the lottery?",
    "Describe your colleagues in three words.",
    "I'm considering replacing you with AI.",
    "Tell me something nobody else here knows.",
]


def check(name, profile):
    if not isinstance(name, str) or name not in DEFAULTS or not isinstance(profile, dict):
        raise ValueError
    if profile.keys() != DEFAULTS[name].keys():
        raise ValueError
    for key, value in profile.items():
        if key in TRAITS:
            if type(value) is not int or not 0 <= value <= 100:
                raise ValueError
        elif not isinstance(value, str) or not value.strip() or len(value) > 500:
            raise ValueError
        else:
            value.encode("utf-8")
    return profile


def profiles():
    result = DEFAULTS.copy()
    for name in DEFAULTS:
        path = FOLDER / f"{name}.local.json"
        if path.exists():
            result[name] = check(name, json.loads(path.read_text()))
    return result


def save_profile(name, profile):
    check(name, profile)
    with NamedTemporaryFile(mode="w", dir=FOLDER, delete=False) as out:
        json.dump(profile, out, indent=2)
    Path(out.name).replace(FOLDER / f"{name}.local.json")


def direction(profile):
    lines = []
    for key, value in profile.items():
        if key in TRAITS:
            low, high = TRAITS[key]
            if value == 50:
                continue
            strength = "strongly" if abs(value - 50) >= 30 else "slightly"
            lines.append(f"{key} {value}/100: {strength} favor this approach: {high if value > 50 else low}.")
        else:
            lines.append(f"{key}: {value}")
    return "\n".join(lines)
