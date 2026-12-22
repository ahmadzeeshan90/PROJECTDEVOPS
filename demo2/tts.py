"""Speaks every beat of the narration with Piper (en_US ryan, male) and fits the total length to 6-7 minutes."""
import json, pathlib, subprocess, sys, wave

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from narration import SCENES

HERE = pathlib.Path(__file__).parent
OUT = HERE / "audio"
OUT.mkdir(exist_ok=True)
PIPER = "/tmp/piper/piper"
VOICE = "/tmp/voice/v.onnx"
GAP = 0.35           # pause between beats, also used by record.py
TARGET = 410.0       # seconds of video we aim for (6 min 40 s)

beats = [b["say"] for s in SCENES for b in s["beats"]]


def speak(scale):
    durs = []
    for k, text in enumerate(beats):
        f = OUT / f"b{k:02d}.wav"
        subprocess.run([PIPER, "--model", VOICE, "--output_file", str(f), "--length_scale", f"{scale:.3f}",
                        "--sentence_silence", "0.25"], input=text.encode(), check=True, capture_output=True)
        with wave.open(str(f)) as w:
            durs.append(w.getnframes() / w.getframerate())
    return durs


scale = 1.0
durs = speak(scale)
overhead = GAP * len(beats) + 28.0   # page loads add about 25 s
predicted = sum(durs) + overhead
print(f"scale 1.0: speech {sum(durs):.1f}s, predicted video {predicted:.1f}s")
if predicted > 418 or predicted < 380:
    scale = (TARGET - overhead) / sum(durs)
    scale = max(0.87, min(1.12, scale))
    durs = speak(scale)
    print(f"scale {scale:.3f}: speech {sum(durs):.1f}s, predicted video {sum(durs) + overhead:.1f}s")

json.dump({"scale": scale, "gap": GAP, "durations": durs}, open(OUT / "durations.json", "w"), indent=1)
