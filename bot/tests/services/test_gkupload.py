import hashlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import UUID

import jwt
import pytest

from configs import env
from services.http import HttpRequestError, HttpService
from services.tiktok import TikTokService
from services.tiktok.extractor import _EXTRACTORS
from services.ytdlp import YtdlpDownloader
from services.ytdlp._types import VideoFileInfo


@pytest.mark.parametrize("mode", ["success", "missing", "rejected", "wrong_id"])
async def test_inline_upload_and_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    secret = "local-test-only-" * 3
    monkeypatch.setattr(env, "GKUPLOAD_URL", "https://media.invalid/api")
    monkeypatch.setattr(
        env, "GKUPLOAD_JWT_SECRET", None if mode == "missing" else secret
    )
    path = tmp_path / "clip.mp4"
    monkeypatch.setattr("services.gkupload._thumbnail", AsyncMock(return_value=b"jpeg"))
    fallback = AsyncMock(return_value=("https://provider.invalid/video", None))
    monkeypatch.setattr(_EXTRACTORS[1], "get_inline_video", fallback)

    @asynccontextmanager
    async def download(url: str) -> AsyncIterator[VideoFileInfo]:
        assert mode != "missing"
        path.write_bytes(b"mp4")
        try:
            yield VideoFileInfo(path, 320, 320, 2, "clip")
        finally:
            path.unlink()

    uploads: dict[str, str] = {}

    async def put(url: str, data: bytes, headers: dict[str, str]) -> dict:
        assert path.exists()
        file_id = url.removeprefix("https://media.invalid/api/files/")
        assert str(UUID(file_id)) == file_id
        claims = jwt.decode(
            headers["Authorization"].removeprefix("Bearer "),
            secret,
            algorithms=["HS256"],
            audience="uploads",
            issuer="gkfeed",
            options={"require": ["exp"]},
        )
        assert claims["scope"] == "files:write"
        assert headers["X-Upload-TTL-Seconds"] == "172800"
        digest = hashlib.sha256(data).hexdigest()
        assert headers["X-Content-SHA256"] == digest
        mime = headers["Content-Type"]
        assert data == {"image/jpeg": b"jpeg", "video/mp4": b"mp4"}[mime]
        uploads[mime] = url
        if mode == "rejected" and mime == "video/mp4":
            raise HttpRequestError("quota exceeded")
        return {
            "id": "wrong" if mode == "wrong_id" else file_id,
            "bytes": len(data),
            "sha256": digest,
            "mime": mime,
            "expires_at": 2000000000,
        }

    monkeypatch.setattr(YtdlpDownloader, "download_video", download)
    monkeypatch.setattr(HttpService, "put_bytes", put)
    result = await TikTokService.get_inline_video("https://vm.tiktok.com/clip")
    assert not path.exists()
    if mode == "success":
        assert result == (uploads["video/mp4"], uploads["image/jpeg"])
        assert result[0] != result[1]
        fallback.assert_not_awaited()
    else:
        assert result == fallback.return_value
        fallback.assert_awaited_once()
