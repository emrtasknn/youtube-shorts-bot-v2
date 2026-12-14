"""Background music: a real track from the music library, or a melodic procedural bed.

``Project.music`` chooses what plays under the narration:

* ``""`` (default): a track from the library (not from its ``ozel/`` sub-folder),
  picked by the project id so every Short gets the same track on a re-render; the
  procedural bed when the library is empty.
* ``"off"``: no music (sound effects stay).
* ``"procedural"``: the generated bed, even when tracks exist.
* anything else: the first track whose file name contains it (case-insensitive),
  e.g. ``"merak"`` for ``merak__gizemli-kutu.mp3``.

The library is ``app/studio/assets/music/`` plus every folder in ``STUDIO_MUSIC_DIR``
(``os.pathsep`` separated). See the README in that folder for where to get tracks.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt

from app.studio.render.audio import SR, SoundDesigner

F64 = npt.NDArray[np.float64]

LIBRARY = Path(__file__).resolve().parent.parent / "assets" / "music"
EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".opus", ".aac"}
TARGET_RMS = 0.1  # about -20 dBFS: every track and the procedural bed sit at the same level
XFADE = 2.0  # seconds of crossfade where a short track loops
# tracks in this sub-folder (Christmas, war marches, sad pieces) play only when named
SPECIAL_DIR = "ozel"


@dataclass(slots=True)
class MusicBed:
    audio: F64
    label: str  # shown to the reviewer: track file name, "prosedürel" or "kapalı"


def library_dirs() -> list[Path]:
    dirs = [LIBRARY]
    extra = os.environ.get("STUDIO_MUSIC_DIR", "")
    dirs += [Path(p).expanduser() for p in extra.split(os.pathsep) if p.strip()]
    return dirs


def list_tracks(dirs: list[Path] | None = None) -> list[Path]:
    found: list[Path] = []
    for d in dirs if dirs is not None else library_dirs():
        if d.is_dir():
            found += [p for p in d.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS]
    unique: dict[str, Path] = {}
    for p in found:  # the same file can be both packaged and in STUDIO_MUSIC_DIR
        unique.setdefault(p.name.lower(), p)
    return [unique[k] for k in sorted(unique)]


def pick_track(choice: str, project_id: str, tracks: list[Path]) -> Path | None:
    """The track for this project, or None for the procedural bed / no track."""
    choice = choice.strip().lower()
    if choice in {"off", "procedural"} or not tracks:
        return None
    general = [t for t in tracks if t.parent.name.lower() != SPECIAL_DIR] or tracks
    if choice:
        matches = [t for t in tracks if choice in t.stem.lower()]
        tracks = matches or general  # unknown name: still play something from the library
    else:
        tracks = general
    digest = hashlib.sha1(project_id.encode("utf-8")).digest()
    return tracks[int.from_bytes(digest[:4], "big") % len(tracks)]


def decode(path: Path) -> F64:
    """Decode any audio file to mono float at SR with ffmpeg."""
    raw = subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(SR),
            "-f",
            "f32le",
            "-",
        ],
        check=True,
        capture_output=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def fit_length(x: F64, duration: float, xfade: float = XFADE) -> F64:
    """Trim or loop (with a crossfade) a track to exactly ``duration`` seconds."""
    n = int(duration * SR)
    if len(x) == 0:
        return np.zeros(n)
    if len(x) >= n:
        return x[:n].copy()
    k = min(int(xfade * SR), len(x) // 3)
    out = x.copy()
    while len(out) < n:
        if k > 0:
            ramp = np.linspace(0.0, 1.0, k)
            head = out[-k:] * (1 - ramp) + x[:k] * ramp
            out = np.concatenate([out[:-k], head, x[k:]])
        else:
            out = np.concatenate([out, x])
    return out[:n]


def arrange(x: F64, duration: float, card_times: list[float]) -> F64:
    """Level the bed and shape it around the story.

    Short fade-in, a dip right before each title card (the card hits in near silence,
    then the music swells back), and no fade-out so the Short loops cleanly.
    """
    n = len(x)
    t = np.arange(n) / SR
    rms = float(np.sqrt(np.mean(x**2))) if n else 0.0
    if rms > 1e-6:
        x = x * (TARGET_RMS / rms)
    keys_t = [0.0, 0.5]
    keys_v = [0.0, 1.0]
    for c in sorted(card_times):
        if 0.5 < c < duration:
            keys_t += [c - 1.2, c - 0.1, c + 0.3, c + 2.0]
            keys_v += [1.0, 0.2, 0.2, 1.0]
    keys_t.append(max(duration, keys_t[-1] + 0.01))
    keys_v.append(1.0)
    order = np.argsort(keys_t)
    gain = np.interp(t, np.array(keys_t)[order], np.array(keys_v)[order])
    return np.asarray(np.clip(x * gain, -0.98, 0.98), np.float64)


def build_music(
    choice: str,
    project_id: str,
    duration: float,
    card_times: list[float],
    tracks: list[Path] | None = None,
) -> MusicBed:
    if choice.strip().lower() == "off":
        return MusicBed(np.zeros(int(duration * SR)), "kapalı")
    tracks = list_tracks() if tracks is None else tracks
    track = pick_track(choice, project_id, tracks)
    if track is not None:
        try:
            bed = fit_length(decode(track), duration)
            return MusicBed(arrange(bed, duration, card_times), track.name)
        except (subprocess.CalledProcessError, OSError):
            pass  # unreadable file: fall back to the generated bed below
    seed = int.from_bytes(hashlib.sha1(project_id.encode("utf-8")).digest()[:4], "big")
    bed = SoundDesigner(seed).melodic_bed(duration)
    return MusicBed(arrange(bed, duration, card_times), "prosedürel")
