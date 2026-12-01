import base64

from aiogram.types import BufferedInputFile
from bs4 import BeautifulSoup, Tag

from services.feed_parser import feed_parser
from services.gkfeed import FeedItem

from ...ui.keyboards import FeedMarkup
from .._exceptions import FeedMediaExtractionError
from .matching import matches_source_url
from .registry import FeedProcessor
from .rendering import FeedRendering


def create_instagram_processor(rendering: FeedRendering) -> FeedProcessor:
    async def process(item: FeedItem) -> None:
        photo_data = await feed_parser.run(_decode_photo, item.text)
        caption_parts = item.title.split("/")[-1].split(":")
        if len(caption_parts) < 2:
            raise FeedMediaExtractionError("Image caption not found")
        await rendering.answer_photo(
            BufferedInputFile(photo_data, filename="image.jpg"),
            caption=caption_parts[1],
            reply_markup=FeedMarkup.get_item_markup(item.id, item.feed_id),
        )

    return FeedProcessor(
        "instagram",
        lambda item: matches_source_url(
            item, frozenset({"instagram.com", "www.instagram.com"})
        ),
        process,
    )


def _decode_photo(text: str) -> bytes:
    soup = BeautifulSoup(text, "html.parser")
    img_tag = soup.find("img")
    if not isinstance(img_tag, Tag):
        raise FeedMediaExtractionError("No image tag found in the item content")
    src = img_tag.get("src")
    if not isinstance(src, str):
        raise FeedMediaExtractionError("No src attribute found in the image tag")
    if not src.startswith("data:image"):
        raise FeedMediaExtractionError("Image src is not a base64 data URL")
    _, separator, encoded = src.partition(",")
    if not separator:
        raise FeedMediaExtractionError("Image data URL has no payload")
    try:
        return base64.b64decode(encoded, validate=True)
    except ValueError as error:
        raise FeedMediaExtractionError("Invalid base64 image") from error
