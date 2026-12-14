import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from app.studio.models import Project
from app.studio.render.audio import SR, SoundDesigner, write_wav
from app.studio.render.music import (
    LIBRARY,
    TARGET_RMS,
    arrange,
    build_music,
    fit_length,
    list_tracks,
    pick_track,
)

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def _share(x: np.ndarray, lo: float, hi: float) -> float:
    power = np.abs(np.fft.rfft(x)) ** 2
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    return float(power[(freqs >= lo) & (freqs < hi)].sum() / power.sum())


def test_melodic_bed_is_audible_on_phone_speakers() -> None:
    bed = SoundDesigner(3).melodic_bed(20.0)
    assert len(bed) == 20 * SR
    assert np.max(np.abs(bed)) <= 1.0 + 1e-9
    # phone speakers roll off under ~300 Hz: most of the energy must sit above it
    assert _share(bed, 300, 4000) > 0.6


def test_pick_track_is_stable_and_honours_choice(tmp_path: Path) -> None:
    tracks = [tmp_path / n for n in ["merak__a.mp3", "epik__b.mp3", "sakin__c.mp3"]]
    assert pick_track("", "p1", tracks) == pick_track("", "p1", tracks)
    assert pick_track("EPIK", "p1", tracks) == tracks[1]
    assert pick_track("yok-boyle-bir-sey", "p1", tracks) in tracks
    assert pick_track("off", "p1", tracks) is None
    assert pick_track("procedural", "p1", tracks) is None
    assert pick_track("", "p1", []) is None


def test_special_tracks_play_only_when_named(tmp_path: Path) -> None:
    general = tmp_path / "merak__a.mp3"
    xmas = tmp_path / "ozel" / "noel__b.mp3"
    tracks = [general, xmas]
    assert all(pick_track("", pid, tracks) == general for pid in "abcdefgh")
    assert pick_track("noel", "p", tracks) == xmas
    assert pick_track("yok", "p", tracks) == general


def test_packaged_library_has_the_christmas_track() -> None:
    names = [t.name for t in list_tracks([LIBRARY])]
    assert "noel__christmas-village__aaron-kenny.mp3" in names
    assert pick_track("christmas-village", "p", list_tracks([LIBRARY])) is not None


def test_fit_length_loops_short_tracks() -> None:
    x = np.sin(2 * np.pi * 440 * np.arange(SR * 3) / SR)
    out = fit_length(x, 10.0)
    assert len(out) == 10 * SR
    assert np.sqrt(np.mean(out[-SR:] ** 2)) > 0.5  # still playing at the end
    assert len(fit_length(x, 1.0)) == SR


def test_arrange_levels_and_dips_before_cards() -> None:
    x = np.sin(2 * np.pi * 440 * np.arange(SR * 10) / SR) * 0.9
    out = arrange(x, 10.0, [5.0])
    rms_mid = np.sqrt(np.mean(out[int(2 * SR) : int(3.5 * SR)] ** 2))
    assert abs(rms_mid - TARGET_RMS) < 0.02
    dip = np.sqrt(np.mean(out[int(4.95 * SR) : int(5.25 * SR)] ** 2))
    assert dip < rms_mid * 0.4
    assert abs(out[0]) < 1e-6  # fades in


def test_build_music_off_and_procedural_fallback() -> None:
    off = build_music("off", "p", 3.0, [])
    assert off.label == "kapalı" and not off.audio.any()
    bed = build_music("", "p", 3.0, [], tracks=[])
    assert bed.label == "prosedürel" and bed.audio.any()


@needs_ffmpeg
def test_build_music_uses_library_track(tmp_path: Path) -> None:
    wav = tmp_path / "tone.wav"
    write_wav(wav, 0.5 * np.sin(2 * np.pi * 330 * np.arange(SR * 2) / SR))
    mp3 = tmp_path / "merak__tone.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), str(mp3)], check=True)
    bed = build_music("merak", "p", 5.0, [], tracks=[mp3])
    assert bed.label == "merak__tone.mp3"
    assert len(bed.audio) == 5 * SR
    assert np.sqrt(np.mean(bed.audio[SR : 4 * SR] ** 2)) > TARGET_RMS * 0.7


def test_project_music_round_trips() -> None:
    p = Project(topic="t", music="epik")
    assert Project.from_json(p.to_json()).music == "epik"
    assert Project.from_dict({"topic": "t"}).music == ""
