from pathlib import Path
from subprocess import SubprocessError

from jwt.exceptions import InvalidKeyError
from yt_dlp.utils import DownloadError

from services.gkupload import GkUpload
from services.ytdlp import YtdlpDownloader

from ._base import BaseExtractor, ExtractedVideoData


class YtDlp(BaseExtractor):
    _expected_errors = (
        *BaseExtractor._expected_errors,
        OSError,
        DownloadError,
        InvalidKeyError,
        SubprocessError,
    )

    async def _extract_video_data(self, url: str) -> ExtractedVideoData:
        async with YtdlpDownloader.download_video(
            url, cleanup_delay_minutes=5
        ) as video_file_info:
            return ExtractedVideoData(
                video_file=video_file_info.file,
                duration=video_file_info.duration,
                height=video_file_info.height,
                width=video_file_info.width,
            )

    async def get_inline_video(self, url: str) -> tuple[str, str]:
        with self._translate_errors():
            uploader = GkUpload()
            async with YtdlpDownloader.download_video(url) as info:
                if not isinstance(info.file, Path):
                    raise TypeError("Expected a local video file")
                return await uploader.publish_video(info.file)
