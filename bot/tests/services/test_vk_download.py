from pathlib import Path
from typing import Any, cast

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from yt_dlp.downloader.fragment import FragmentFD
from yt_dlp.utils import DownloadError

from services.ytdlp._options import VideoDownloadOptions
from services.ytdlp.downloader import YtdlpDownloader
from services.ytdlp.source import DownloadSource


@pytest.mark.parametrize("persistent", [False, True])
async def test_vk_missing_fragment_restarts_once_from_clean_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, persistent: bool
) -> None:
    async def serve(request: web.Request) -> web.Response:
        if request.path == "/video.m3u8":
            return web.Response(
                text="#EXTM3U\n#EXT-X-TARGETDURATION:1\n#EXTINF:1,\n1.ts\n"
                "#EXTINF:1,\n2.ts\n#EXT-X-ENDLIST\n",
                content_type="application/vnd.apple.mpegurl",
            )
        return web.Response(body=request.path.encode())

    app = web.Application()
    app.router.add_get("/{name}", serve)
    attempts: list[int] = []
    read = cast(Any, FragmentFD)._read_fragment

    def lose_fragment(downloader: Any, context: dict[str, Any]) -> bytes | None:
        if context["fragment_index"] == 2:
            attempts.append(downloader.params["concurrent_fragment_downloads"])
            if persistent or len(attempts) == 1:
                Path(context["fragment_filename_sanitized"]).unlink()
        return read(downloader, context)

    monkeypatch.setattr(FragmentFD, "_read_fragment", lose_fragment)
    opts = {
        **VideoDownloadOptions.vk,
        "outtmpl": str(tmp_path / "video.mp4"),
        "fixup": "never",
    }
    async with TestServer(app) as server:
        download = YtdlpDownloader._download_file(
            str(server.make_url("/video.m3u8")), opts, DownloadSource.VK
        )
        if persistent:
            with pytest.raises(DownloadError, match="Frag2"):
                await download
        else:
            result = await download
            assert isinstance(result, Path)
            assert result.read_bytes() == b"/1.ts/2.ts"
    assert len(attempts) == 2
    assert attempts[0] > 1
    assert attempts[1] == 1
