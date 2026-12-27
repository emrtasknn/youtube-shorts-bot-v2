"""Scene images with FLUX.2 klein 4B (Apache-2.0), CPU bf16.  python gen_images.py embed | images [ids...]"""
import json, os, sys, time, hashlib
from pathlib import Path
import torch
import episode as ep
EP = Path(__file__).resolve().parent.parent
OUT = EP / "assets/generated"; EMB = Path("/home/user/w/emb"); EMB.mkdir(exist_ok=True)
MID = "black-forest-labs/FLUX.2-klein-4B"
W, H = int(os.environ.get("IW", 1024)), int(os.environ.get("IH", 576))
torch.set_num_threads(4)


def shots():
    seen = set()
    for s in ep.SCENES:
        for x in s["shots"]:
            if x["kind"] == "gen" and x["prompt"] and x["id"] not in seen:
                seen.add(x["id"]); yield x
    for x in getattr(ep, "EXTRA", []): yield x


OBJ = set("a07 c08 c09 f01 g03 g05 g09 h03 h04 i01 i02 i05 i06 l03 l04 l08 m03 m05 m07 n01 n02 thumb".split())   # no bystanders wanted
def full(x):
    if x["id"] in OBJ: return x["prompt"] + ". " + ep.STYLE + ("" if x["id"][0] in "n" else ", Strasbourg in the year 1518") + ", no text"
    return _full(x)
def _full(x): return x["prompt"] + ". " + ep.STYLE + ("" if x["id"][0] in "bd" or "night" in x["prompt"] and x["id"][0] in "jmn" else ", Strasbourg in the year 1518, like a Pieter Bruegel scene brought to life, every person wears authentic Renaissance peasant costume, wool tunics, doublets, tight hose, linen coifs, flat caps and long gowns") + ", no text"
def ekey(x): return EMB / (hashlib.md5(full(x).encode()).hexdigest() + ".pt")


from diffusers import Flux2KleinPipeline
if sys.argv[1] == "embed":
    p = Flux2KleinPipeline.from_pretrained(MID, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    for x in shots():
        if ekey(x).exists(): continue
        with torch.no_grad(): e, _ = p.encode_prompt(prompt=full(x), device="cpu")
        torch.save(e.clone(), ekey(x)); print(x["id"], tuple(e.shape), flush=True)
else:
    only = set(sys.argv[2:])
    p = Flux2KleinPipeline.from_pretrained(MID, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
    p.vae.to(torch.float32) if os.environ.get("VAE32") else None
    p.set_progress_bar_config(disable=True)
    for x in shots():
        fn = OUT / f"{x['id']}.png"
        if (only and x["id"] not in only) or (fn.exists() and not only): continue
        t = time.time()
        im = p(prompt_embeds=torch.load(ekey(x)), width=W, height=H, num_inference_steps=4, guidance_scale=1.0,
               generator=torch.Generator().manual_seed(x["seed"] + int(os.environ.get("SEED", 0)))).images[0]
        im.save(fn); print(x["id"], round(time.time() - t, 1), flush=True)
