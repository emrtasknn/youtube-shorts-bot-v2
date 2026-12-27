"""python qc.py final.mp4: duration, streams, loudness, black/freeze/silence."""
import json, re, subprocess, sys
f = sys.argv[1]; run = lambda *a: subprocess.run(a, capture_output=True, text=True)
p = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f).stdout); print(p["format"]["duration"], int(p["format"]["size"]) // 10 ** 6, "MB", [(s["codec_name"], s.get("width"), s.get("height"), s.get("r_frame_rate"), s.get("duration")) for s in p["streams"]])
e = run("ffmpeg", "-hide_banner", "-i", f, "-map", "0:a", "-af", "ebur128=peak=true,silencedetect=n=-55dB:d=1.2", "-f", "null", "-").stderr; print(e[e.rindex("Integrated loudness"):]); print(re.findall(r"silence_\w+: [\d.]+", e))
e = run("ffmpeg", "-hide_banner", "-i", f, "-map", "0:v", "-vf", "scale=480:-2,blackdetect=d=0.6:pix_th=0.06,freezedetect=n=0.0005:d=2", "-f", "null", "-").stderr; print(re.findall(r"black_start:[\d.]+ black_end:[\d.]+", e), re.findall(r"freeze_start: [\d.]+", e))
