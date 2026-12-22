"""Places each spoken beat at the moment its screen actions started, then muxes the narration with the video."""
import json, pathlib, subprocess, sys, wave
import numpy as np

HERE = pathlib.Path(__file__).parent
AUDIO = HERE / "audio"
video = sorted((HERE / "out").glob("*.webm"))[0]
timeline = json.load(open(HERE / "timeline.json"))

dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "default=nw=1:nk=1", str(video)]).decode().strip())
with wave.open(str(AUDIO / "b00.wav")) as w:
    sr = w.getframerate()
track = np.zeros(int((dur + 1) * sr), dtype=np.float32)
for item in timeline["beats"]:
    with wave.open(str(AUDIO / f"b{item['k']:02d}.wav")) as w:
        clip = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    start = int(item["start"] * sr)
    end = min(len(track), start + len(clip))
    track[start:end] += clip[: end - start]
track = np.clip(track, -32768, 32767).astype(np.int16)
with wave.open(str(HERE / "narration.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(track.tobytes())

out = sys.argv[1] if len(sys.argv) > 1 else "PROJECTDEVOPS_Narrated_Demo.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(HERE / "narration.wav"),
                "-map", "0:v", "-map", "1:a", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k",
                "-ar", "44100", "-t", f"{dur:.2f}", "-movflags", "+faststart", out], check=True)
print("video seconds:", round(dur, 1))
