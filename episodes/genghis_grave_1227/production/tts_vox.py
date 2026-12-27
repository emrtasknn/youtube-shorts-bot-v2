"""Voices with VoxCPM2 (Apache-2.0), CPU. Narrator = Franklin reference; characters = voice design, then cloned.

  python tts_vox.py design          -> audio/voices/cand_<spk>_<i>.wav
  python tts_vox.py lines [ids...]  -> audio/lines/<scene>_<line>_<k>.wav + audio/lines.json
"""
import json, os, re, sys, time
from pathlib import Path
import numpy as np, soundfile as sf, torch
import episode as ep

EP = Path(__file__).resolve().parent.parent
V, OUT = EP / "audio/voices", EP / "audio/lines"
N_REF = ("Kuzeyin buzları her şeyi saklar. Gemileri, izleri ve insanların son sözlerini. "
         "Ben bu sessizliğin içinde yürüyorum ve geçmişin kapısını aralıyorum.")


def sentences(t):
    out = []
    for p in re.split(r"(?<=[.?!])\s+", t.strip()):
        if out and (len(p.split()) <= 2 or len(out[-1].split()) <= 2):
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def trim(x, sr, thr=0.01):
    env = np.convolve(np.abs(x), np.ones(int(sr * .02)) / (sr * .02), "same")
    i = np.where(env > thr)[0]
    return x if len(i) == 0 else x[max(0, i[0] - int(.03 * sr)):min(len(x), i[-1] + int(.08 * sr))]


def load():
    torch.set_num_threads(4)
    from voxcpm import VoxCPM
    return VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)


def main():
    t0 = time.time(); m = load(); sr = m.tts_model.sample_rate; print("loaded", time.time() - t0, sr, flush=True)
    if sys.argv[1] == "design":
        for s, d in ep.VOICE_DESC.items():
            for i in range({"T": 3, "A1": 4}.get(s, 2)):
                fn = V / f"cand_{s}_{i}.wav"
                if fn.exists(): continue
                torch.manual_seed(200 + i); t = time.time()
                w = trim(np.asarray(m.generate(text=d + ep.VOICE_REF[s], cfg_value=2.0, inference_timesteps=10), np.float32), sr)
                sf.write(fn, w, sr); print(fn.name, round(len(w) / sr, 1), "s in", round(time.time() - t, 1), flush=True)
        return
    only = set(sys.argv[2:]); OUT.mkdir(parents=True, exist_ok=True)
    mp = EP / "audio/lines.json"; meta = json.loads(mp.read_text()) if mp.exists() else {}
    for sc in ep.SCENES:
        for li, (spk, text) in enumerate(sc["lines"]):
            for k, sub in enumerate(sentences(text)):
                key = f"{sc['id']}_{li:02d}_{k}"; fn = OUT / f"{key}.wav"
                if fn.exists() and key in meta and meta[key]["text"] == sub and key not in only: continue
                torch.manual_seed(7 + k + int(os.environ.get("SEED", "0")))
                w = m.generate(text=ep.tts_text(sub), prompt_wav_path=str(V / f"{spk}.wav"),
                               prompt_text=N_REF if spk == "N" else ep.VOICE_REF[spk], cfg_value=2.0, inference_timesteps=10)
                w = trim(np.asarray(w, np.float32), sr); sf.write(fn, w, sr)
                meta[key] = dict(scene=sc["id"], line=li, k=k, spk=spk, text=sub, dur=round(len(w) / sr, 3))
                mp.write_text(json.dumps(meta, ensure_ascii=False, indent=1)); print(key, meta[key]["dur"], flush=True)


if __name__ == "__main__":
    main()
