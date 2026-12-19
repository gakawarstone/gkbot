import json
from unittest.mock import AsyncMock

import pytest
from yt_dlp.utils import DownloadError

from workers.yt_dlp import download_video, get_info


@pytest.fixture
def broker(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    monkeypatch.setattr("workers.yt_dlp.BROKER_URL", "https://broker.example")
    monkeypatch.setattr("workers.yt_dlp._enqueue", AsyncMock(return_value="task"))
    poll = AsyncMock()
    monkeypatch.setattr("workers.yt_dlp.HttpService.get_json", poll)
    return poll


async def test_worker_failure_is_neither_media_url_nor_metadata(
    broker: AsyncMock,
) -> None:
    broker.return_value = {
        "status": "completed",
        "result": json.dumps(
            {"status": "failed", "error": "HTTP Error 403: Forbidden"}
        ),
    }
    with pytest.raises(DownloadError, match="HTTP Error 403"):
        await download_video("url", {})
    with pytest.raises(DownloadError, match="HTTP Error 403"):
        await get_info("url")


@pytest.mark.parametrize("status", ["failed", "cancelled"])
async def test_terminal_status_stops_polling(broker: AsyncMock, status: str) -> None:
    broker.side_effect = [{"status": status, "result": "task stopped"}]
    with pytest.raises(DownloadError, match=status):
        await download_video("url", {})


async def test_signed_url_is_preserved(broker: AsyncMock) -> None:
    url = "https://media.example/audio.m4a?signature=a%2Fb%3D"
    broker.return_value = {"status": "completed", "result": url}
    assert await download_video("url", {}) == url
