from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    app_name: str = "youtube-shorts-bot-v2"
    environment: str = "development"
    debug: bool = False
    database_url: str = "postgresql+psycopg://shorts:shorts@localhost:5432/shorts"
    telegram_bot_token: str = ""
    telegram_admin_chat_id: int = 0
    telegram_admin_user_id: int = 0
    telegram_timeout_seconds: float = 60.0
    telegram_webhook_secret: str = ""
    telegram_webhook_path: str = "/telegram/webhook"
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_refresh_token: str = ""
    youtube_analytics_base_url: str = "https://youtubeanalytics.googleapis.com/v2"
    youtube_analytics_timeout_seconds: float = 30.0
    youtube_privacy_status: str = "public"
    youtube_category_id: str = "27"
    pexels_enabled: bool = True
    pexels_api_key: str = ""
    pexels_base_url: str = "https://api.pexels.com"
    pexels_timeout_seconds: float = 30.0
    wikimedia_commons_timeout_seconds: float = 30.0
    gemini_enabled: bool = True
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    gemini_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = 60.0
    groq_enabled: bool = True
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-20b"
    groq_timeout_seconds: float = 60.0
    fish_audio_enabled: bool = True
    fish_audio_api_key: str = ""
    fish_audio_base_url: str = "https://api.fish.audio"
    fish_audio_model: str = "s2.1-pro-free"
    fish_audio_format: str = "mp3"
    fish_audio_reference_id: str = ""
    fish_audio_timeout_seconds: float = 120.0
    # M10-M13 production decision / topic selection / experiment / optimization
    # overrides in the legacy pipeline. Off by default: there is no reliable
    # performance data to act on until video quality is fixed (see STUDIO_V3.md).
    legacy_intelligence_enabled: bool = False
    # ---- Studio V3 (topic + human visuals + EMA TTS) ----
    studio_dir: str = "storage/studio"
    studio_store: str = "file"  # file | db (projects + photo pool in DATABASE_URL)
    studio_public_url: str = ""
    studio_timezone: str = "Europe/Istanbul"  # times for "Planla" are entered in this zone  # webhook base URL; on Render RENDER_EXTERNAL_URL is used
    studio_tts: str = "ema,fish"  # comma separated fallback chain: ema | fish | piper
    studio_piper_model_dir: str = ""
    # Extra speaker roles for multi-voice (long-form) scripts, JSON object:
    # {"vecihi": {"tts": "fish", "reference_id": "...", "effect": "room"},
    #  "makam": {"tts": "piper", "piper_model_dir": "models/piper-fahrettin", "effect": "phone"}}
    # Lines pick a role with Line.voice; the main narrator is always STUDIO_TTS.
    studio_voices: str = ""
    studio_ema_speed: float = 1.0  # EMA Lightning tempo, 0.25-4
    studio_ema_seed: int = 0  # same seed = same voice take on re-render; -1 = random
    studio_ema_device: str = "auto"  # auto | cpu | cuda
    studio_llm: str = "groq,gemini"  # fallback chain
    studio_gemini_model: str = ""  # empty = GEMINI_MODEL
    studio_groq_model: str = ""  # empty = GROQ_MODEL
    studio_render_mode: str = "local"  # local | github
    studio_github_repo: str = ""  # owner/repo for workflow_dispatch
    studio_github_token: str = ""  # fine-grained PAT with actions:write
    studio_github_workflow: str = "studio-render.yml"
    studio_github_ref: str = "main"
    studio_render_workers: int = 0  # 0 = auto
    studio_music: bool = True  # False: no procedural music (music is added on YouTube)
    studio_align_model: str = "base"  # faster-whisper size for word timing; "" disables


@lru_cache
def get_settings() -> Settings:
    return Settings()
