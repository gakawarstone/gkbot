# GKBot

GKBot is an async Telegram bot with a modular feed system, media tooling, and optional AI integrations.

**Features**
- Telegram bot built on `aiogram` 3.
- Feed integration with [gkfeed](https://github.com/gakawarstone/gkfeed).
- Media downloading via `yt-dlp`, with async workers and `ffmpeg` support.
- LLM integrations via OpenRouter.
- Text-to-speech via Edge TTS.
- Wikipedia quote lookup.

**Tech Stack**
- Python 3.13
- `aiogram` 3
- `tortoise-orm` with `asyncpg` (Postgres) and SQLite support
- `yt-dlp` and `ffmpeg`
- OpenAI SDK (OpenRouter)
- `edge-tts`
- `uv` and `ruff` for tooling

**Installation**
1. Copy the environment template and fill in required values.

```bash
cp .env.dist .env
```

2. Install dependencies (recommended with `uv`).

```bash
uv sync --all-extras
```

3. Run the bot.

```bash
python bot/main.py
```

**Docker**
1. Create `.env` and set required variables (see `.env.dist`).
2. Start the container.

```bash
docker compose up --build
```

For the local Telegram server version, compatibility checks, and rollout order,
see [Bot API compatibility](services/bot-api/README.md).

**Configuration**
Required:
- `BOT_TOKEN`
- `ADMIN_IDS`
- Database config via `DB_URL` or `SQLDIALECT` plus `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`

Optional integrations:
- `YOUTUBE_API_KEY`
- `TELEGRAPH_API_KEY`
- `OPENROUTER_API_KEY`
- `API_SERVER_URL`

### Inline TikTok videos

Set `GKUPLOAD_URL` to the public HTTPS base URL of gkupload (omit
`/files`) and supply `GKUPLOAD_JWT_SECRET` through the deployment secret
store. It must match the service's HS256 writer secret (at least 32 bytes).
This grants write and delete access. Use a trusted deployment.

The bot uploads the converted MP4 (up to 20,000,000 bytes) and a JPEG
preview under separate random IDs. Anyone with a link can fetch the file.
Both uploads expire after 48 hours, including a preview left by a failed
video upload. Telegram can cache the inline video result for 24 hours.

Without upload credentials or on failure, the bot tries external video
providers. Set `TIKTOK_THUMBNAIL_URL` to a public JPEG to send those results
as videos. Otherwise the fallback sends a video link. Direct messages
and feed items continue to upload files through the Bot API.
