"""Score with ACE-Step 1.5 turbo (MIT), CPU. One instrumental cue per mood.  python gen_music.py [mood...]"""
import sys, time, os
from pathlib import Path
import numpy as np, soundfile as sf, torch
from diffusers import AceStepPipeline
EP = Path(__file__).resolve().parent.parent; OUT = EP / "audio/music"; OUT.mkdir(parents=True, exist_ok=True)
B = "instrumental cinematic film score, no vocals, no drum kit, "
CUES = {  # mood: (prompt, seconds, bpm, key)
 "stage": (B + "urgent minimalist string ostinato over a ticking clock pulse, deep pipe organ pedal, massive taiko hits, brass swells, relentless building tension, epic modern thriller score", 60, 120, "D minor"),
 "today": (B + "lonely sparse felt piano notes, very deep soft pipe organ drone, wide empty space, time and mystery, melancholic, slow, night", 75, 60, "D minor"),
 "street": (B + "curious and slightly uneasy, warm soft layered strings growing slowly, light plucked lute, renaissance colour, minimalist repeating pattern", 70, 60, "D minor"),
 "spread": (B + "minimalist cello ostinato slowly multiplying into many strings, uneasy, rising organ chords, suspense growing step by step", 80, 90, "D minor"),
 "medicine": (B + "renaissance bagpipes and frame drums playing a festive dance over dark low strings and organ, ominous celebration, driving", 75, 120, "D minor"),
 "swirl": (B + "accelerating medieval dance, bagpipes, big drums, frantic string ostinato, organ rising, brass, vertigo, ever growing intensity", 85, 120, "D minor"),
 "climax": (B + "colossal climax, full pipe organ fortissimo, driving string ostinato, massive taiko drums, huge low brass, overwhelming, epic, transcendent", 60, 120, "D minor"),
 "search": (B + "pulsing organ arpeggio, sparse piano, slow investigation, intellectual mystery, soft strings sustaining, gradually more intense", 90, 60, "D minor"),
 "ban": (B + "solo violin lament over a deep organ pedal, empty and grey, slow, sorrowful but noble", 60, 58, "D minor"),
 "release": (B + "warm radiant string orchestra swell, pipe organ in major, tender solo violin, deep relief, hope, tears, slow", 70, 58, "F major"),
 "reveal": (B + "mind-bending revelation, huge slow brass blasts, ticking pulse, organ ostinato, strings layering on top of each other, epic, awe and dread, growing to a gigantic peak", 85, 60, "D minor"),
 "note": (B + "single cold piano notes, high thin sustained violins, very quiet eerie suspense, minimal", 60, 60, "D minor"),
 "end": (B + "quiet pulsing organ and piano pattern with low strings, unresolved, curious, forward motion, a journey about to begin", 45, 60, "D minor"),
}
torch.set_num_threads(4)
p = AceStepPipeline.from_pretrained("Runware/acestep-v15-turbo-diffusers", torch_dtype=torch.bfloat16)
p.vae.to(torch.float32); p.set_progress_bar_config(disable=True)
_dec = p.vae.decode; p.vae.decode = lambda z, *a, **k: _dec(z.float(), *a, **k)   # VAE runs in float32
only = set(sys.argv[1:])
for k, (pr, d, bpm, key) in CUES.items():
    fn = OUT / f"{k}.flac"
    if (only and k not in only) or (fn.exists() and not only): continue
    t = time.time()
    a = p(prompt=pr, lyrics="[Instrumental]", audio_duration=float(d), num_inference_steps=8, guidance_scale=1.0, bpm=bpm, keyscale=key,
          generator=torch.Generator().manual_seed(1518 + int(os.environ.get("SEED", 0)))).audios[0]
    a = a.float().cpu().numpy() if hasattr(a, "cpu") else np.asarray(a)
    a = a.T if a.shape[0] < a.shape[-1] else a
    sf.write(fn, np.clip(a / (np.abs(a).max() + 1e-9) * .9, -1, 1), p.sample_rate if hasattr(p, "sample_rate") else 48000)
    print(k, a.shape, round(time.time() - t), flush=True)
