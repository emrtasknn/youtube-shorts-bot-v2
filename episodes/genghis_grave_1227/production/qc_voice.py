"""Whisper read-back + pitch.  python qc_voice.py cand | lines"""
import sys, json, re, difflib
from pathlib import Path
import numpy as np, librosa
import episode as ep
from faster_whisper import WhisperModel
EP = Path(__file__).resolve().parent.parent
wm = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
norm = lambda t: re.sub(r"[^a-zçğıöşü0-9 ]", "", t.replace("İ", "i").replace("I", "ı").lower())
def read(f):
    y, _ = librosa.load(str(f), sr=16000)
    t = " ".join(s.text for s in wm.transcribe(y, language="tr", beam_size=2)[0]).strip()
    f0 = librosa.yin(y, fmin=55, fmax=350, sr=16000); r = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0][:len(f0)]
    return t, float(np.median(f0[:len(r)][r > r.max() * .25])), len(y) / 16000
if sys.argv[1] == "cand":
    for f in sorted((EP / "audio/voices").glob("cand_*.wav")):
        s = f.stem.split("_")[1]; t, p, d = read(f)
        print(f.stem, f"{p:.0f}Hz {d:.1f}s", round(difflib.SequenceMatcher(None, norm(t), norm(ep.VOICE_REF[s])).ratio(), 2), t)
else:
    meta = json.loads((EP / "audio/lines.json").read_text()); out = {}
    for k, m in meta.items():
        t, p, d = read(EP / f"audio/lines/{k}.wav"); q = difflib.SequenceMatcher(None, norm(t), norm(ep.tts_text(m["text"]))).ratio()
        wps = len(m["text"].split()) / d; out[k] = (q, p, wps)
        if q < .85 or wps > 3.9 or wps < 1.1: print(k, m["spk"], round(q, 2), f"{p:.0f}Hz {wps:.1f}w/s", "|", m["text"], "|", t)
    print(len(out), "median", np.median([v[0] for v in out.values()]))
