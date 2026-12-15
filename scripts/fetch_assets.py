"""Fetch images and EMA voice lines for a Short that is rendered elsewhere.

Payload (base64 JSON in $PAYLOAD): {"id": "...", "images": {"name": "url"}, "lines": ["..."],
"tts": "ema"}. Writes assets_out/<id>/images/<name>.jpg, tts/NN.wav (48 kHz) and
tts/NN.json ([[word, start, end], ...]) and a manifest.json with failures.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import sys
from pathlib import Path

from app.studio.render.audio import write_wav
from app.studio.render.pipeline import download_image
from app.studio.tts import SAMPLE_RATE, EmaLightningTTS, synthesize


async def main() -> int:
    data = json.loads(base64.b64decode(os.environ["PAYLOAD"]))
    out = Path("assets_out") / data["id"]
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "tts").mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {"images": {}, "tts": []}
    for name, url in (data.get("images") or {}).items():
        try:
            (out / "images" / f"{name}.jpg").write_bytes(await download_image(url))
            manifest["images"][name] = "ok"  # type: ignore[index]
        except Exception as exc:  # report and go on
            manifest["images"][name] = f"{type(exc).__name__}: {exc}"[:300]  # type: ignore[index]
    lines = data.get("lines") or []
    if lines:
        tts = EmaLightningTTS()
        for i, text in enumerate(lines, 1):
            syn = await synthesize(tts, text)
            write_wav(out / "tts" / f"{i:02d}.wav", syn.audio, SAMPLE_RATE)
            words = [[w.word, w.start, w.end] for w in (syn.words or [])]
            (out / "tts" / f"{i:02d}.json").write_text(
                json.dumps({"text": text, "words": words}, ensure_ascii=False), encoding="utf-8"
            )
            manifest["tts"].append(len(syn.audio) / SAMPLE_RATE)  # type: ignore[attr-defined]
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
