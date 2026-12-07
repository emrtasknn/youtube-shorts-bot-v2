"""Narration with VoxCPM2 (Apache-2.0), CPU.

  python tts_vox.py design      -> audio/voice_candidates/*.wav (voice-design candidates)
  python tts_vox.py lines REF   -> audio/lines/<scene>_<k>.wav + audio/lines.json, cloning REF

One reference voice is cloned for every sentence so the narrator stays identical.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

EP = Path(__file__).resolve().parent.parent
AUD = EP / "audio"

VOICE = ("(A deep, low-pitched, calm middle-aged male documentary narrator, warm and mysterious, "
         "slow measured pace, clear Turkish pronunciation)")
REF_TEXT = ("Kuzeyin buzları her şeyi saklar. Gemileri, izleri ve insanların son sözlerini. "
            "Ben bu sessizliğin içinde yürüyorum ve geçmişin kapısını aralıyorum.")


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+", text.strip())
    out: list[str] = []
    for p in parts:
        if out and len(p.split()) <= 2:   # glue very short fragments to the previous sentence
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def trim(x: np.ndarray, sr: int, thr: float = 0.01) -> np.ndarray:
    env = np.convolve(np.abs(x), np.ones(int(sr * 0.02)) / (sr * 0.02), mode="same")
    idx = np.where(env > thr)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] - int(0.03 * sr)); b = min(len(x), idx[-1] + int(0.08 * sr))
    return x[a:b]


def load():
    torch.set_num_threads(4)
    from voxcpm import VoxCPM
    return VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)


def design(n: int = 5) -> None:
    m = load(); sr = m.tts_model.sample_rate
    d = AUD / "voice_candidates"; d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        torch.manual_seed(100 + i)
        wav = m.generate(text=VOICE + REF_TEXT, cfg_value=2.0, inference_timesteps=10)
        sf.write(d / f"cand{i}.wav", trim(np.asarray(wav, np.float32), sr), sr)
        print("cand", i, len(wav) / sr, flush=True)
    (d / "ref_text.txt").write_text(REF_TEXT)


def lines(ref: str, only: set[str] | None = None) -> None:
    scenes = json.loads((EP / "scenes.json").read_text())["scenes"]
    out_dir = AUD / "lines"; out_dir.mkdir(parents=True, exist_ok=True)
    meta_path = AUD / "lines.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    m = load(); sr = m.tts_model.sample_rate
    for s in scenes:
        subs = sentences(s["narration"]); tts = sentences(s["tts_text"])
        assert len(subs) == len(tts), s["id"]
        for k, (sub, tt) in enumerate(zip(subs, tts)):
            key = f"{s['id']}_{k}"
            fn = out_dir / f"{key}.wav"
            if fn.exists() and (only is None or key not in only):
                continue
            torch.manual_seed(7 + k + int(os.environ.get("SEED_OFFSET", "0")))
            wav = m.generate(text=tt, prompt_wav_path=ref, prompt_text=REF_TEXT,
                             cfg_value=2.0, inference_timesteps=10)
            x = trim(np.asarray(wav, np.float32), sr)
            sf.write(fn, x, sr)
            meta[key] = dict(scene=s["id"], index=k, text=sub, tts=tt, file=f"audio/lines/{key}.wav",
                             duration=round(len(x) / sr, 3))
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
            print(key, meta[key]["duration"], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "design":
        design()
    else:
        lines(sys.argv[2], set(sys.argv[3:]) or None)
