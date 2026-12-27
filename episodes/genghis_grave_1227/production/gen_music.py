"""Score with ACE-Step 1.5 turbo (MIT), CPU. One instrumental cue per mood.  python gen_music.py [mood...]"""
import sys, time, os
from pathlib import Path
import numpy as np, soundfile as sf, torch
from diffusers import AceStepPipeline
EP = Path(__file__).resolve().parent.parent; OUT = EP / "audio/music"; OUT.mkdir(parents=True, exist_ok=True)
B = "instrumental film score, no vocals, no drum kit, cinematic, "
CUES = {  # mood: (prompt, seconds, bpm, key)
 "pit": (B + "very dark ambient tension, low cello drone, distant Mongolian morin khuur horsehead fiddle, sparse deep taiko hits, night, dread", 45, 60, "D minor"),
 "today": (B + "quiet curious intimate, soft felt piano, warm pads, light plucked strings, mystery and wonder", 60, 76, "D minor"),
 "camp": (B + "uneasy calm at dawn, solo morin khuur horsehead fiddle, low drone, wind, Mongolian steppe, suspense", 80, 66, "D minor"),
 "journey": (B + "slow epic procession, frame drums like walking horses, morin khuur melody, low strings ostinato, Mongolian, determined, night journey", 85, 80, "D minor"),
 "fire": (B + "campfire at night, plucked tovshuur lute, soft hand drum, mysterious low strings, intimate Mongolian folk", 65, 72, "D minor"),
 "mountain": (B + "awe and wonder, sacred mountain revealed, wide strings, French horns swelling, morin khuur solo, majestic, slow", 60, 64, "F major"),
 "dig": (B + "claustrophobic building tension, repeating low string pulse, metallic hits, deep drums, slowly rising", 80, 84, "D minor"),
 "burial": (B + "solemn emotional elegy, solo morin khuur over soft string orchestra, noble, sunrise, slow", 75, 58, "D minor"),
 "gallop": (B + "epic galloping percussion, massive taiko and frame drums, driving strings, brass, Mongolian horse riding rhythm, powerful", 45, 140, "D minor"),
 "saplings": (B + "tender bittersweet, solo morin khuur, harp, soft strings, sunset, gentle", 60, 62, "D minor"),
 "trap": (B + "slow burn thriller suspense, ticking low pulse, tremolo strings, deep heartbeat drum, crescendo to a climax", 70, 70, "D minor"),
 "relief": (B + "warm relief, gentle felt piano, soft strings, hopeful, reflective, revelation", 80, 72, "F major"),
 "finale": (B + "playful curious adventure, light pizzicato strings, soft hand drum, renaissance lute and flute hints, hopeful ending", 60, 96, "F major"),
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
          generator=torch.Generator().manual_seed(1227 + int(os.environ.get("SEED", 0)))).audios[0]
    a = a.float().cpu().numpy() if hasattr(a, "cpu") else np.asarray(a)
    a = a.T if a.shape[0] < a.shape[-1] else a
    sf.write(fn, np.clip(a / (np.abs(a).max() + 1e-9) * .9, -1, 1), p.sample_rate if hasattr(p, "sample_rate") else 48000)
    print(k, a.shape, round(time.time() - t), flush=True)
