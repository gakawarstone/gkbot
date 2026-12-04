import json
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from services.http import HttpService

from ._base import BaseExtractor, ExtractedVideoData

_TOP_AD_URL = "https://ads.tiktok.com/business/creativecenter/topads/"


class CreativeCenter(BaseExtractor):
    ad_link = re.compile(
        rf"(?<!\S){re.escape(_TOP_AD_URL)}([0-9]{{1,20}})"
        r"(?:/(?:pc|mobile)/[a-zA-Z]{2,3}(?:-[a-zA-Z]{2,8})?)?/?"
        r"(?:[?#]\S*)?(?=\s|$)"
    )

    async def _extract_video_data(self, url: str) -> ExtractedVideoData:
        ad_link = self.ad_link.search(url)
        if ad_link is None:
            raise ValueError("Invalid TikTok Creative Center link")

        ad_id = ad_link[1]
        page = await HttpService.get(f"{_TOP_AD_URL}{ad_id}/pc/en")
        page_data = BeautifulSoup(page, "html.parser").find(
            "script", id="__NEXT_DATA__"
        )
        if page_data is None or page_data.string is None:
            raise ValueError("TikTok Creative Center page is missing ad data")

        props = json.loads(page_data.string)["props"]["pageProps"]
        detail = props["data"]["baseDetail"]
        if detail["id"] != ad_id:
            raise ValueError("TikTok Creative Center returned a different ad")

        videos = detail["videoInfo"]["videoUrl"]
        if not isinstance(videos, dict):
            raise TypeError("TikTok Creative Center returned invalid video links")

        candidates = []
        for quality, video_url in videos.items():
            if not re.fullmatch(r"[0-9]{3,4}[pP]", quality) or not isinstance(
                video_url, str
            ):
                continue
            parsed_url = urlsplit(video_url)
            if parsed_url.scheme == "https" and (parsed_url.hostname or "").endswith(
                (".tiktokcdn.com", ".tiktokcdn-eu.com", ".tiktokcdn-us.com")
            ):
                candidates.append((int(quality[:-1]), video_url))

        if not candidates:
            raise ValueError("TikTok Creative Center returned no video links")
        return ExtractedVideoData(video_url=max(candidates)[1])
