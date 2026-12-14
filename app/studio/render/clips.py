"""Clip mode: the picture is ready-made video clips (e.g. from Veo or Kling).

The clips play in order and are retimed together so they span the narration
exactly (each clip keeps its share of the total). Their own sound is dropped;
the usual EMA voice, music bed and loudness come on top, with burnt-in captions.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.studio.models import Line
from app.studio.text import WordTiming, chunk_words, tr_upper

FONT_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"
MAX_STRETCH = 1.6  # beyond this a clip looks like slow motion; warn instead of hiding it


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


def footage_segments(
    marks: list[float], line_starts: list[float], footage: float, total: float
) -> list[tuple[float, float, float, float]]:
    """Pair stretches of footage with stretches of narration.

    ``marks[i]`` is where line ``i``'s picture starts in the joined footage and
    ``line_starts[i]`` where line ``i`` starts in the narration. Lines that share a
    mark share one stretch. Returns ``(src_start, src_end, out_start, out_end)``;
    the first stretch starts at 0 in the output and the last one ends at ``total``.
    """
    if len(marks) != len(line_starts) or not marks:
        raise ValueError("Klip işaretleri satır sayısıyla aynı olmalı")
    bounds: list[tuple[float, float]] = []
    for i, (m, t) in enumerate(zip(marks, line_starts, strict=True)):
        m = min(max(m, 0.0), footage)
        if i == 0:
            bounds.append((m, 0.0))
        elif m > bounds[-1][0] + 1e-3:
            bounds.append((m, t))
    segs = []
    for j, (src, out) in enumerate(bounds):
        src_end, out_end = bounds[j + 1] if j + 1 < len(bounds) else (footage, total)
        if src_end - src > 1e-3 and out_end - out > 1e-3:
            segs.append((src, src_end, out, out_end))
    if not segs:
        raise ValueError("Klip işaretlerinden kurgu çıkmadı")
    return segs


def segments_warning(segs: list[tuple[float, float, float, float]]) -> str:
    worst = max(segs, key=lambda s: abs(_log_ratio((s[3] - s[2]) / (s[1] - s[0]))))
    factor = (worst[3] - worst[2]) / (worst[1] - worst[0])
    if factor > MAX_STRETCH or factor < 1 / MAX_STRETCH:
        return (
            f"Klipte {worst[0]:.1f}-{worst[1]:.1f} sn arası {factor:.1f}× "
            f"{'yavaşlatıldı' if factor > 1 else 'hızlandırıldı'}; işaretleri gözden geçir."
        )
    return ""


def _log_ratio(x: float) -> float:
    import math

    return math.log(max(x, 1e-6))


def stretch_warning(durations: list[float], total: float) -> str:
    factor = total / max(sum(durations), 1e-6)
    if factor > MAX_STRETCH:
        return (
            f"Klipler toplam {sum(durations):.0f} sn, seslendirme {total:.0f} sn: "
            f"klipler {factor:.1f}× yavaşlatıldı. Bir-iki klip daha eklemek daha doğal olur."
        )
    if factor < 1 / MAX_STRETCH:
        return f"Klipler seslendirmeden çok uzun; {1 / factor:.1f}× hızlandırıldı."
    return ""


def _ts(t: float) -> str:
    t = max(t, 0.0)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _esc(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def captions_ass(
    lines: list[Line],
    words: list[WordTiming],
    width: int,
    height: int,
    line_times: list[tuple[float, float]] | None = None,
) -> str:
    """Short karaoke captions (current word yellow) and big title cards, as ASS."""
    size = round(height * 0.052)
    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {width}\nPlayResY: {height}\nWrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,Poppins,{size},&H0000E5FF,&H00FFFFFF,&H00000000,&H64000000,"
        f"-1,0,0,0,100,100,0,0,1,{max(3, size // 9)},2,2,60,60,{round(height * 0.24)},1\n"
        f"Style: Card,Poppins,{round(size * 2.4)},&H0000E5FF,&H00FFFFFF,&H00000000,"
        f"&H64000000,-1,0,0,0,100,100,0,0,1,{max(5, size // 5)},4,5,60,60,0,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text\n"
    )
    events: list[str] = []
    for chunk in chunk_words([w for w in words if not lines[w.line].card]):
        start, end = chunk[0].start, chunk[-1].end + 0.05
        parts = []
        for w in chunk:
            cs = max(1, round((w.end - w.start) * 100))
            parts.append(f"{{\\k{cs}}}{_esc(tr_upper(w.word))}")
        events.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{' '.join(parts)}")
    for i, ln in enumerate(lines):
        if not ln.card:
            continue
        ws = [w for w in words if w.line == i]
        if ws:
            start, end = ws[0].start, ws[-1].end
        elif line_times and i < len(line_times):
            start, end = line_times[i]
        else:
            continue
        end = max(end, start + 1.0)
        events.append(
            f"Dialogue: 1,{_ts(start)},{_ts(end)},Card,,0,0,0,,"
            f"{{\\fad(80,120)}}{_esc(tr_upper(ln.card))}"
        )
    return header + "\n".join(events) + "\n"


def render_clips_video(
    clips: list[Path],
    total: float,
    ass: Path,
    out: Path,
    *,
    width: int,
    height: int,
    fps: int,
    marks: list[float] | None = None,
    line_starts: list[float] | None = None,
) -> list[str]:
    """Retime, crop to 9:16, join and caption the clips into a silent video.

    Without ``marks`` every clip is stretched by the same factor. With them (one per
    line, see ``footage_segments``) each stretch of footage spans its own lines.
    """
    durations = [probe_duration(c) for c in clips]
    inputs: list[str] = []
    graph: list[str] = []
    for i, clip in enumerate(clips):
        inputs += ["-i", str(clip)]
        graph.append(
            f"[{i}:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,fps={fps},setpts=PTS-STARTPTS[c{i}]"
        )
    joined = "".join(f"[c{i}]" for i in range(len(clips)))
    graph.append(f"{joined}concat=n={len(clips)}:v=1:a=0[raw]")
    if marks and line_starts:
        segs = footage_segments(marks, line_starts, sum(durations), total)
        warn = segments_warning(segs)
    else:
        segs = [(0.0, sum(durations), 0.0, total)]
        warn = stretch_warning(durations, total)
    graph.append(f"[raw]split={len(segs)}" + "".join(f"[r{j}]" for j in range(len(segs))))
    for j, (a, b, oa, ob) in enumerate(segs):
        graph.append(
            f"[r{j}]trim=start={a:.3f}:end={b:.3f},"
            f"setpts={(ob - oa) / (b - a):.5f}*(PTS-STARTPTS),fps={fps}[s{j}]"
        )
    cat = "".join(f"[s{j}]" for j in range(len(segs)))
    ass_arg = str(ass).replace("\\", "/").replace(":", "\\:")
    fonts = str(FONT_DIR).replace("\\", "/").replace(":", "\\:")
    graph.append(
        f"{cat}concat=n={len(segs)}:v=1:a=0[cat];"
        f"[cat]ass='{ass_arg}':fontsdir='{fonts}',format=yuv420p[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[out]",
            "-t",
            f"{total:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-r",
            str(fps),
            "-an",
            str(out),
        ],
        check=True,
    )
    return [warn] if warn else []


def grab_frame(video: Path, at: float, out: Path) -> Path:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{at:.2f}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out),
        ],
        check=True,
    )
    return out
