import asyncio
import hashlib
import time
from pathlib import Path
from uuid import uuid4

import jwt
from yarl import URL

from configs import env
from services.ffmpeg_runner import FfmpegRunner
from services.http import HttpService
from utils.async_cleanup import wait_for_completion

_MAX_BYTES = 20_000_000
_TTL_SECONDS = 48 * 60 * 60


def _read_video(path: Path) -> bytes:
    with path.open("rb") as source:
        video = source.read(_MAX_BYTES + 1)
    if not video or len(video) > _MAX_BYTES:
        raise ValueError("Invalid inline video size")
    return video


async def _thumbnail(path: Path) -> bytes:
    command = FfmpegRunner.build_command(
        [str(path)],
        "pipe:1",
        [
            "-frames:v",
            "1",
            "-vf",
            "scale=320:320:force_original_aspect_ratio=decrease",
            "-f",
            "image2pipe",
            "-c:v",
            "mjpeg",
        ],
    )
    result = await wait_for_completion(
        FfmpegRunner.run(command, capture_output=True, timeout=5)
    )
    if not result.stdout:
        raise ValueError("Missing video thumbnail")
    return result.stdout


class GkUpload:
    def __init__(self) -> None:
        base = URL(env.GKUPLOAD_URL or "")
        if (
            base.scheme != "https"
            or not base.host
            or base.user is not None
            or base.query_string
            or base.fragment
            or not env.GKUPLOAD_JWT_SECRET
            or len(env.GKUPLOAD_JWT_SECRET.encode()) < 32
        ):
            raise ValueError("Missing or invalid gkupload configuration")
        self.base = base
        self.secret = env.GKUPLOAD_JWT_SECRET

    async def _put(self, data: bytes, mime: str) -> str:
        file_id = str(uuid4())
        url = str(self.base / "files" / file_id)
        digest = await asyncio.to_thread(lambda: hashlib.sha256(data).hexdigest())
        token = jwt.encode(
            {
                "iss": "gkfeed",
                "aud": "uploads",
                "scope": "files:write",
                "exp": int(time.time()) + 60,
            },
            self.secret,
            algorithm="HS256",
        )
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": mime,
            "X-Content-SHA256": digest,
            "X-Upload-TTL-Seconds": str(_TTL_SECONDS),
        }
        record = await HttpService.put_bytes(url, data, headers)
        if (
            not isinstance(record, dict)
            or not record.get("expires_at")
            or any(
                record.get(key) != value
                for key, value in {
                    "id": file_id,
                    "mime": mime,
                    "bytes": len(data),
                    "sha256": digest,
                }.items()
            )
        ):
            raise ValueError("Unexpected gkupload metadata")
        return url

    async def publish_video(self, path: Path) -> tuple[str, str]:
        video = await wait_for_completion(asyncio.to_thread(_read_video, path))
        thumbnail = await _thumbnail(path)
        async with asyncio.timeout(8):
            preview_url = await self._put(thumbnail, "image/jpeg")
            video_url = await self._put(video, "video/mp4")
        return video_url, preview_url
