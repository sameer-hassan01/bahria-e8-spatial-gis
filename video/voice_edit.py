"""
Cuts the voice memo into the 12 scenes, removes stumbles/retakes/noise, and writes:
  tmp/voice_Sxx.wav   one file per scene (with a short lead-in and tail)
  tmp/voice.wav       all scenes back to back (the final voice track)
  tmp/timings.json    seconds per scene, for edit.py
Times are in the original recording; every cut is snapped to the quietest 10 ms nearby so no syllable is clipped.
"""
import json, os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "WhatsApp Audio 2026-12-23 at 6.32.25 PM.mp4")
TMP = os.path.join(HERE, "tmp"); os.makedirs(TMP, exist_ok=True)
SR = 48000
LEAD, TAIL, JOIN_GAP = 0.45, 0.70, 0.12      # silence before/after each scene, pause where a stumble was removed

# scene: (start, end, [cuts to remove inside it])
SCENES = {
    "S01": (0.30, 10.10, []),
    "S02": (11.80, 36.95, [(25.70, 26.40)]),                       # "four four" -> "four"
    "S03": (38.30, 56.05, [(52.10, 52.36)]),                       # "from the bread database"
    "S04": (57.70, 103.42, [(75.78, 76.80),                        # "uh"
                            (90.62, 90.96, "x")], "x"),             # "eat" slip; end keeps all of "statement"
    "S05": (104.05, 140.45, []),                                   # starts at "step two"
    "S06": (141.40, 178.75, [(174.02, 176.31, "x")]),              # "that make each" retake + "yeah"
    "S07": (179.45, 205.75, [(197.10, 198.42)]),                   # notification beep
    "S08": (205.85, 244.35, [(219.10, 219.75),                     # "postage" slip
                             (222.58, 226.04, "x")]),              # "in SRID 4336" (misread); keeps all of "polygon"
    "S09": (247.05, 297.62, [(277.43, 285.90, "x")]),              # centre read as "33.0289 east" (misread); keeps "corners"
    "S10": (299.65, 320.55, []),
    "S11": (324.90, 340.25, [(332.28, 332.60),                     # "eight" false start
                             (334.62, 335.15)]),                   # "30" false start
    "S12": (341.90, 350.80, [(344.42, 345.04),                     # repeated "are on"
                             (347.54, 349.91, "x")]),              # "and then that's all"
}


def load():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


audio = load()
hop = SR // 100
rms = np.sqrt(np.convolve(audio ** 2, np.ones(hop) / hop, mode="same"))[::hop]   # 10 ms energy


def snap(t, win=0.18):
    """move a cut point to the quietest 10 ms within +/- win seconds"""
    i0, i1 = max(0, int((t - win) * 100)), min(len(rms) - 1, int((t + win) * 100))
    return (i0 + int(np.argmin(rms[i0:i1 + 1]))) / 100.0


def seg(a, b):
    return audio[int(a * SR):int(b * SR)].copy()


def fade(x, ms=12):
    n = min(len(x) // 2, int(SR * ms / 1000))
    if n:
        r = np.linspace(0, 1, n, dtype=np.float32)
        x[:n] *= r; x[-n:] *= r[::-1]
    return x


def sil(s):
    return np.zeros(int(SR * s), dtype=np.float32)


def write(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


timings, report, allparts = {}, [], []
for sid, spec in SCENES.items():
    a, b, cuts = spec[:3]
    a = snap(a); b = b if len(spec) > 3 else snap(b)
    keep, cur = [], a
    for c in cuts:
        c0, c1 = (c[0], c[1]) if len(c) > 2 else (snap(c[0], 0.12), snap(c[1], 0.12))
        keep.append((cur, c0)); cur = c1
    keep.append((cur, b))
    pieces = [sil(LEAD)]
    for i, (k0, k1) in enumerate(keep):
        pieces.append(fade(seg(k0, k1)))
        if i < len(keep) - 1:
            pieces.append(sil(JOIN_GAP))
    pieces.append(sil(TAIL))
    x = np.concatenate(pieces)
    frames = int(np.ceil(len(x) / SR * 30))                 # pad to a whole number of 30 fps frames
    x = np.concatenate([x, sil(frames / 30 - len(x) / SR + 1e-9)])[:int(round(frames / 30 * SR))]
    write(os.path.join(TMP, f"voice_{sid}.wav"), x)
    timings[sid] = round(len(x) / SR, 3)
    allparts.append(x)
    report.append(f"{sid}: {a:7.2f}-{b:7.2f}  cuts={[c[:2] for c in cuts]}  -> {timings[sid]:.2f}s")

write(os.path.join(TMP, "voice_raw.wav"), np.concatenate(allparts))
# clean-up chain: rumble filter, gentle denoise, de-ess-ish high shelf cut, compression (loudness is set in edit.py)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(TMP, "voice_raw.wav"), "-af",
                "highpass=f=85,afftdn=nf=-30:tn=1,equalizer=f=7000:t=q:w=1.5:g=-3,"
                "acompressor=threshold=-26dB:ratio=3:attack=8:release=180:makeup=6",
                "-ar", str(SR), os.path.join(TMP, "voice.wav")], check=True)
json.dump(timings, open(os.path.join(TMP, "timings.json"), "w"), indent=1)
print("\n".join(report))
print("total", round(sum(timings.values()), 1), "s")
