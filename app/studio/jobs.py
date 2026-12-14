"""The render job shared by local mode (bot subprocess) and GitHub Actions."""

from __future__ import annotations

import base64
import gzip
import json
import time
from datetime import datetime
from pathlib import Path

import httpx

from app.config.settings import Settings
from app.infrastructure.providers.youtube import YouTubePublishError
from app.studio import schedule
from app.studio.align import build_aligner
from app.studio.factory import build_tts, build_youtube
from app.studio.models import Project, ProjectStatus, ProjectStore
from app.studio.render.pipeline import VisualFetchError, render_project
from app.studio.telegram import StudioTelegram, keyboard


def encode_payload(project: Project) -> str:
    return base64.b64encode(gzip.compress(project.to_json().encode("utf-8"))).decode("ascii")


def decode_payload(payload: str) -> Project:
    return Project.from_json(gzip.decompress(base64.b64decode(payload)).decode("utf-8"))


def with_attribution(project: Project) -> str:
    credits = sorted({v.attribution for v in project.visuals if v.attribution})
    if not credits:
        return project.description
    return project.description.rstrip() + "\n\nGörseller (Wikimedia Commons): " + "; ".join(credits)


RESULT_MARK = "STUDIO_RESULT "


def emit_result(data: dict[str, object]) -> None:
    """One machine-readable line in the job log.

    Used when the review happens outside Telegram (``--no-notify``): whoever
    dispatched the workflow reads this line from the run log.
    """
    print(RESULT_MARK + json.dumps(data, ensure_ascii=False), flush=True)


def review_summary(project: Project, warnings: list[str], **extra: object) -> dict[str, object]:
    return {
        "id": project.id,
        "status": str(project.status),
        "youtube_id": project.youtube_id,
        "url": f"https://youtu.be/{project.youtube_id}" if project.youtube_id else "",
        "title": project.title,
        "description": with_attribution(project),
        "tags": project.tags,
        "comment": project.pinned_comment,
        "warnings": warnings,
        "error": project.error,
        **extra,
    }


def review_keyboard(project: Project) -> dict[str, object]:
    vid = project.youtube_id or "-"
    first = [("🚀 Yayınla", f"pub:{project.id}:{vid}")]
    if project.youtube_id:
        first.append(("⏰ Planla", f"plan:{project.id}:{vid}"))
    return keyboard(
        first,
        [("🔁 Yeniden render", f"rr:{project.id}"), ("🗑 İptal", f"del:{project.id}:{vid}")],
    )


async def run_render_job(
    project: Project,
    settings: Settings,
    *,
    upload: bool = True,
    notify: bool = True,
    tts_override: str = "",
    width: int = 1080,
) -> Project:
    store = ProjectStore(Path(settings.studio_dir))
    bot = StudioTelegram(settings.telegram_bot_token) if settings.telegram_bot_token else None
    chat = project.chat_id or settings.telegram_admin_chat_id
    status_msg: dict[str, object] | None = None
    started = time.time()

    async def progress(msg: str) -> None:
        nonlocal status_msg
        if not (notify and bot and chat):
            print(msg, flush=True)
            return
        text = f"⏳ {project.title or project.topic}\n{msg}  ({int(time.time() - started)} sn)"
        try:
            if status_msg is None:
                status_msg = await bot.send_message(chat, text)
            else:
                await bot.edit_message(chat, int(str(status_msg["message_id"])), text)
        except (httpx.HTTPError, RuntimeError):
            pass

    project.status = ProjectStatus.RENDERING
    store.save(project)
    warnings: list[str] = []
    yt = build_youtube(settings) if upload else None
    if yt is not None:
        try:  # fail fast: say now, not after a 5-minute render, that the upload will fail
            await yt.check()
        except (YouTubePublishError, httpx.HTTPError) as exc:
            warnings.append(f"YouTube'a yüklenemedi: {exc}")
            await progress(f"⚠️ YouTube token hatalı, video yine hazırlanacak:\n{exc}")
            yt = None
    try:
        tts = build_tts(settings, tts_override)
        out = await render_project(
            project,
            store.workdir(project.id),
            tts,
            telegram=(lambda fid, dest: bot.download_file(fid, dest)) if bot else None,
            width=width,
            height=width * 16 // 9,
            workers=settings.studio_render_workers or None,
            progress=progress,
            aligner=build_aligner(settings.studio_align_model),
        )
        warnings += out.warnings
        failures: list[str] = getattr(tts, "failures", [])
        if failures:
            warnings.append(f"Ses yedeğe geçti ({len(failures)} satır): {failures[0]}")
        if yt is not None:
            await progress("📤 YouTube'a gizli olarak yükleniyor")
            original = project.description
            project.description = with_attribution(project)
            try:
                res = await yt.upload_private(project, out.video, out.thumb_vertical)
            except (YouTubePublishError, httpx.HTTPError) as exc:
                # the render worked: still send the preview, just say why YouTube failed
                warnings.append(f"YouTube'a yüklenemedi: {exc}")
            else:
                project.youtube_id = res.video_id
                warnings += res.warnings
            finally:
                project.description = original
        elif upload and not warnings:
            warnings.append("YouTube bilgileri yok: video yüklenmedi, sadece önizleme.")
        project.status = ProjectStatus.REVIEW
        project.error = ""
        store.save(project)
        if notify and bot and chat:
            caption = (
                f"🎬 {project.title}\n⏱ {out.duration:.1f} sn · 🎙 {out.tts_used} · 🔤 {out.alignment}\n"
                f"🎶 {out.music}\n"
                + (
                    f"🔒 Gizli yüklendi: https://youtu.be/{project.youtube_id}\n"
                    if project.youtube_id
                    else ""
                )
                + "".join(f"⚠️ {w}\n" for w in warnings)
                + (
                    "\nYayınla'ya basınca herkese açık olur."
                    if project.youtube_id
                    else "\nVideo YouTube'a yüklenmedi. Sorunu düzeltip 🔁 Yeniden render'a bas."
                )
            )
            await bot.send_file(
                chat,
                out.preview,
                caption,
                method="sendVideo",
                field="video",
                mime="video/mp4",
                reply_markup=review_keyboard(project),
            )
            await bot.send_file(chat, out.thumb_vertical, "Thumbnail (dikey)")
            await bot.send_file(chat, out.thumb_horizontal, "Thumbnail (yatay)")
            meta = (
                f"📝 BAŞLIK\n{project.title}\n\n📄 AÇIKLAMA\n{with_attribution(project)}\n\n"
                f"🏷 ETİKETLER\n{', '.join(project.tags)}\n\n💬 YORUM\n{project.pinned_comment}"
            )
            await bot.send_long(chat, meta)
        if not notify:
            emit_result(
                review_summary(
                    project,
                    warnings,
                    duration=round(out.duration, 1),
                    tts=out.tts_used,
                    alignment=out.alignment,
                    music=out.music,
                )
            )
        return project
    except Exception as exc:  # report every failure back to the admin
        project.status = ProjectStatus.FAILED
        project.error = (
            str(exc) if isinstance(exc, VisualFetchError) else f"{type(exc).__name__}: {exc}"
        )[:500]
        store.save(project)
        if not notify:
            emit_result(review_summary(project, warnings))
        if notify and bot and chat:
            await bot.send_message(
                chat,
                f"❌ Render başarısız: {project.error}",
                keyboard([("🔁 Tekrar dene", f"render:{project.id}")]),
            )
        raise


async def dispatch_github(project: Project, settings: Settings) -> None:
    if not (settings.studio_github_repo and settings.studio_github_token):
        raise RuntimeError("STUDIO_GITHUB_REPO ve STUDIO_GITHUB_TOKEN gerekli")
    payload = encode_payload(project)
    if len(payload) > 60000:
        raise RuntimeError("Proje workflow girdisi için çok büyük")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"https://api.github.com/repos/{settings.studio_github_repo}/actions/workflows/"
            f"{settings.studio_github_workflow}/dispatches",
            headers={
                "Authorization": f"Bearer {settings.studio_github_token}",
                "Accept": "application/vnd.github+json",
            },
            json={"ref": settings.studio_github_ref, "inputs": {"project": payload}},
        )
    if r.status_code != 204:
        raise RuntimeError(f"GitHub dispatch HTTP {r.status_code}: {r.text[:200]}")


def write_project_file(project: Project, path: Path) -> Path:
    path.write_text(json.dumps(project.to_dict(), ensure_ascii=False), encoding="utf-8")
    return path


async def run_publish_action(
    settings: Settings,
    action: str,
    video_id: str,
    *,
    when: str = "",
    comment: str = "",
    image: str = "",
    now: datetime | None = None,
) -> dict[str, object]:
    """Publish / schedule / delete an uploaded private video, without Telegram.

    ``when`` for ``schedule`` takes the bot's formats ("yarın 19:00", "18:30",
    "12.11 18:30") in ``STUDIO_TIMEZONE`` or an ISO 8601 time with offset.
    """
    yt = build_youtube(settings)
    if yt is None:
        raise RuntimeError(
            "YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN gerekli"
        )
    out: dict[str, object] = {"action": action, "youtube_id": video_id}
    if action == "check":
        out["channel"] = await yt.check()
        return out
    if not video_id or video_id == "-":
        raise ValueError("video_id gerekli")
    if action == "publish":
        out["warnings"] = await yt.make_public(video_id, comment)
        out["url"] = f"https://youtube.com/shorts/{video_id}"
    elif action == "schedule":
        tz = schedule.local_tz(settings.studio_timezone)
        now = (now or datetime.now(tz)).astimezone(tz)
        at = parse_publish_time(when, now)
        if at is None:
            raise ValueError(f"Saat anlaşılamadı: {when!r} (örn. 'yarın 19:00' ya da '18:30')")
        if schedule.too_soon(at, now):
            raise ValueError("Yayın saati en az 15 dakika sonrası olmalı")
        await yt.schedule(video_id, schedule.to_rfc3339(at))
        out["publish_at"] = schedule.to_rfc3339(at)
        out["publish_at_local"] = schedule.human(at)
    elif action == "delete":
        await yt.delete(video_id)
    elif action == "thumbnail":
        if not image or not Path(image).is_file():
            raise ValueError(f"Kapak dosyası bulunamadı: {image!r}")
        await yt.set_thumbnail(video_id, Path(image))
        out["image"] = image
    else:
        raise ValueError(f"Bilinmeyen işlem: {action}")
    return out


def parse_publish_time(text: str, now: datetime) -> datetime | None:
    parsed = schedule.parse_when(text, now)
    if parsed is not None:
        return parsed
    try:
        iso = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if iso.tzinfo is None:
        iso = iso.replace(tzinfo=now.tzinfo)
    return iso.astimezone(now.tzinfo)
