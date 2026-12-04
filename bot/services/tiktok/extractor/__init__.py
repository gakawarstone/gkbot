from collections.abc import Awaitable, Callable, Sequence
from subprocess import SubprocessError

from services.http import HttpRequestError

from ..exceptions import TikTokInfoExtractionFailed
from ..types import InfoVideoTikTok
from ._base import BaseExtractor
from .api import ApiExtractor
from .creative_center import CreativeCenter
from .exceptions import SourceInfoExtractFailed
from .gallery_dl import GalleryDl
from .mdown import Mdown
from .snaptik import Snaptik
from .tikdown import Tikdown
from .tikwm import TikWm
from .ttdownloader import TTDownloader
from .yt_dlp import YtDlp

_CREATIVE_CENTER = CreativeCenter()
_EXTRACTORS: list[BaseExtractor] = [
    YtDlp(),
    ApiExtractor("https://api.douyin.wtf"),
    GalleryDl(),
    TikWm(),
    TTDownloader(),
    ApiExtractor("http://ttapi.gws.freemyip.com"),
    Snaptik(),
    Mdown(),
    Tikdown(),
]


class TikTokInfoExtractor:
    @staticmethod
    def _sources_for(url: str) -> Sequence[BaseExtractor]:
        if CreativeCenter.ad_link.search(url):
            return (_CREATIVE_CENTER,)
        return _EXTRACTORS

    @classmethod
    async def get_video_url(cls, url: str) -> str:
        for source in cls._sources_for(url):
            try:
                return await source.get_video_file_url(url)
            except SourceInfoExtractFailed:
                continue
        raise TikTokInfoExtractionFailed(url)

    @classmethod
    async def get_video_info(
        cls,
        url: str,
        *,
        prepare: Callable[[InfoVideoTikTok], Awaitable[None]],
    ) -> InfoVideoTikTok:
        for source in cls._sources_for(url):
            try:
                info = await source.get_video_info(url)
                await prepare(info)
            except (
                SourceInfoExtractFailed,
                HttpRequestError,
                SubprocessError,
                TikTokInfoExtractionFailed,
            ):
                continue
            return info
        raise TikTokInfoExtractionFailed(url)
