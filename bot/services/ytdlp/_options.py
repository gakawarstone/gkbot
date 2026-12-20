from typing import ClassVar

from ._types import DownloadOptions

# When a parallel fragment fails, yt-dlp can reuse an already deleted
# fragment path. Keep the serial default and retry instead of skipping gaps.
_VK_DOWNLOAD_OPTIONS = {
    "fragment_retries": 5,
    "skip_unavailable_fragments": False,
    "force_ipv4": True,
}


class AudioDownloadOptions(DownloadOptions):
    youtube: ClassVar[dict] = {
        "format": "ba[ext=m4a]/ba/b",
        "postprocessors": [
            {"key": "SponsorBlock", "categories": ["sponsor"]},
            {"key": "ModifyChapters", "remove_sponsor_segments": ["sponsor"]},
        ],
    }

    vk: ClassVar[dict] = {
        "format": "ba",
        **_VK_DOWNLOAD_OPTIONS,
    }


class VideoDownloadOptions(DownloadOptions):
    default: ClassVar[dict] = {}
    youtube_shorts: ClassVar[dict] = {
        "format": "bv*+ba/b",
        "external_downloader": "aria2c",
        "postprocessors": [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
    }

    youtube: ClassVar[dict] = {
        # Combined YouTube formats commonly omit filesize, so keep the size
        # guard only on the adaptive-stream path.
        "format": ("bv[ext=mp4][filesize<1G][vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]"),
        "external_downloader": "aria2c",
        "external_downloader_args": [
            "-x",
            "16",
            "-k",
            "1M",
        ],
        "postprocessors": [
            {"key": "SponsorBlock", "categories": ["sponsor"]},
            {"key": "ModifyChapters", "remove_sponsor_segments": ["sponsor"]},
        ],
    }

    tiktok: ClassVar[dict] = {
        "format": "b[vcodec^=h264][acodec!=none]/b[acodec!=none]/bv*+ba/b",
    }

    vk: ClassVar[dict] = {
        "format": "bv[ext=mp4]+ba[ext=m4a]/b[ext=mp4]",
        **_VK_DOWNLOAD_OPTIONS,
    }
