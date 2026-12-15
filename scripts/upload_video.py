"""Upload a video rendered elsewhere as PRIVATE, set its thumbnail and schedule it.

$PAYLOAD (base64 JSON): {"mode": "upload", "id": "...", "when": "2026-12-25 19:00"}.
Reads assets_out/<id>/upload/{project.json,video.mp4,thumb.jpg}.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from app.config.settings import Settings
from app.studio import schedule
from app.studio.factory import build_youtube
from app.studio.jobs import parse_publish_time, with_attribution
from app.studio.models import Project


async def main() -> int:
    data = json.loads(base64.b64decode(os.environ["PAYLOAD"]))
    base = Path("assets_out") / data["id"] / "upload"
    project = Project.from_dict(json.loads((base / "project.json").read_text("utf-8")))
    settings = Settings()
    yt = build_youtube(settings)
    if yt is None:
        raise SystemExit("YouTube secrets missing")
    project.description = with_attribution(project)
    res = await yt.upload_private(project, base / "video.mp4", base / "thumb.jpg")
    out: dict[str, object] = {"youtube_id": res.video_id, "warnings": res.warnings}
    if data.get("when"):
        tz = schedule.local_tz(settings.studio_timezone)
        at = parse_publish_time(data["when"], datetime.now(tz))
        if at is None:
            raise SystemExit(f"bad time {data['when']!r}")
        await yt.schedule(res.video_id, schedule.to_rfc3339(at))
        out["publish_at"] = schedule.to_rfc3339(at)
    print("STUDIO_RESULT " + json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
