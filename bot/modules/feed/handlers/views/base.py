from html import escape

from services.gkfeed import FeedItem
from services.open_graph import OpenGraphService

from ...ui.keyboards import FeedMarkup
from . import BaseFeedItemView

FEED_ERROR_SUFFIX = "#feed-error"


class BaseWebFeedItemView(BaseFeedItemView):
    async def _process_base_item(self, item: FeedItem):
        metadata = await OpenGraphService.get(item.link)

        if metadata.image_url is None:
            return await self._send_item(item)

        await self._send_photo(
            item,
            metadata.image_url,
            metadata.title or item.title,
        )

    async def _process_feed_error_item(self, item: FeedItem) -> None:
        link = item.link.removesuffix(FEED_ERROR_SUFFIX)
        await self.answer(
            f"<b>{escape(item.title)}</b>\n\n{escape(item.text)}\n\n"
            f'<a href="{escape(link)}">Link</a>',
            reply_markup=FeedMarkup.get_item_markup(item.id, item.feed_id),
            disable_web_page_preview=True,
        )
