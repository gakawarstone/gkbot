from bs4 import BeautifulSoup, Tag

from services.feed_parser import feed_parser
from services.gkfeed import FeedItem
from services.http import HttpService

from ._simple_rendering import SendItem, SendPhoto
from .matching import matches_source_url
from .registry import FeedProcessor


def create_kinogo_processor(
    send_photo: SendPhoto, send_item: SendItem
) -> FeedProcessor:
    async def process(item: FeedItem) -> None:
        html = await HttpService.get(item.link)
        media_url = await feed_parser.run(_get_kinogo_media_url, html)
        if not media_url:
            return await send_item(item)
        await send_photo(item, media_url, "")

    # Preserve the existing mirror hostname family until hosts are enumerated.
    return FeedProcessor(
        "kinogo", lambda item: matches_source_url(item, host_prefix="kinogo"), process
    )


def _get_kinogo_media_url(html: bytes) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    link = soup.find("link")
    if not isinstance(link, Tag):
        return None
    media_url = link.get("href")
    return str(media_url) if media_url else None
