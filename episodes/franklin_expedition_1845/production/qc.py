"""Automated quality control.

  python qc.py lines   -> build/qc_lines.json  (Whisper transcript vs script, per narration line)
  python qc.py final   -> build/qc_final.json  (+ build/contact_*.jpg) for ../final.mp4
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
EP = HERE.parent
BUILD = HERE / "build"


def norm_words(s: str) -> list[str]:
    s = s.replace("İ", "i").replace("I", "ı").lower()
    s = re.sub(r"[^\wçğıöşü' ]", " ", s)
    return [w for w in s.split() if w]


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, norm_words(a), norm_words(b)).ratio()


def qc_lines() -> None:
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    lines = json.loads((EP / "audio/lines.json").read_text())
    m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    res = {}
    for k, L in sorted(lines.items()):
        x, sr = sf.read(EP / L["file"], dtype="float32")
        y = resample_poly(x, 16000, sr).astype(np.float32)
        segs, _ = m.transcribe(y, language="tr", beam_size=3)
        hyp = " ".join(s.text for s in segs).strip()
        sim = similarity(L["tts"], hyp)
        wps = len(L["text"].split()) / max(0.1, L["duration"])
        res[k] = dict(sim=round(sim, 3), hyp=hyp, ref=L["text"], dur=L["duration"], wps=round(wps, 2))
        print(k, round(sim, 2), round(wps, 2), flush=True)
    (BUILD / "qc_lines.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    bad = {k: v for k, v in res.items() if v["sim"] < 0.75 or not 1.4 <= v["wps"] <= 3.6}
    print("suspect lines:", len(bad), sorted(bad))


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True).stderr


def qc_final() -> None:
    f = EP / "final.mp4"
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)],
                                      capture_output=True, text=True).stdout)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    subs = [s for s in probe["streams"] if s["codec_type"] == "subtitle"]
    dur = float(probe["format"]["duration"])
    black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)",
                       run(["ffmpeg", "-i", str(f), "-vf", "blackdetect=d=1.2:pix_th=0.06", "-an", "-f", "null", "-"]))
    frozen = re.findall(r"freeze_start: ([\d.]+)", run(["ffmpeg", "-i", str(f), "-vf", "freezedetect=n=0.001:d=4", "-an", "-f", "null", "-"]))
    sil = re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+) \| silence_duration: ([\d.]+)",
                     run(["ffmpeg", "-i", str(f), "-af", "silencedetect=n=-45dB:d=2.5", "-vn", "-f", "null", "-"]))
    ln = run(["ffmpeg", "-i", str(f), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"])
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", ln)[-1]
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", ln)
    # voice-gap check from the timeline: longest stretch without narration
    tl = json.loads((BUILD / "timeline.json").read_text())
    lines = json.loads((EP / "audio/lines.json").read_text())
    spans = sorted((vv["at"], vv["at"] + lines[Path(vv["file"]).stem]["duration"]) for vv in tl["voice"])
    gaps = [(round(b0, 1), round(a1 - b0, 1)) for (a0, b0), (a1, b1) in zip(spans, spans[1:]) if a1 - b0 > 3.0]
    srt = (EP / "subtitles.srt").read_text().strip().split("\n\n")
    last_sub = srt[-1].split("\n")[1].split(" --> ")[1]
    rep = dict(duration_s=round(dur, 2), duration=f"{int(dur // 60)}:{int(dur % 60):02d}", width=v["width"], height=v["height"],
               codec=v["codec_name"], profile=v.get("profile"), fps=v["r_frame_rate"], pix_fmt=v["pix_fmt"],
               audio=f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']}ch", subtitle_tracks=len(subs),
               loudness_lufs=float(I), true_peak_dbfs=max(map(float, tp)) if tp else None,
               black_segments=black, frozen_segments=frozen, silences=sil, narration_gaps_over_3s=gaps,
               srt_cues=len(srt), last_cue_end=last_sub, size_mb=round(f.stat().st_size / 1e6, 1))
    (BUILD / "qc_final.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    # contact sheets: one frame every 10 s
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-vf", "fps=1/10,scale=384:216,tile=8x5",
                    str(BUILD / "contact_%02d.jpg")], check=True)


if __name__ == "__main__":
    {"lines": qc_lines, "final": qc_final}[sys.argv[1]]()
