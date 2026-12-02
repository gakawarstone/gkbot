from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ui.buttons.download import DownloadAction
from ui.buttons.vk import (
    VKDownloadButtonBuilder,
    VKDownloadButtonCallbackData,
)
from utils.vk import get_vk_id

from . import BaseFeedMarkup, FeedMarkupButtons, FeedMarkupData


class VKFeedVideoItemMarkup(BaseFeedMarkup):
    buttons = FeedMarkupButtons
    data = FeedMarkupData

    @classmethod
    def get_item_markup(cls, item_id: int, url: str) -> InlineKeyboardMarkup:
        vk_id = get_vk_id(url)
        return InlineKeyboardBuilder(
            [
                [
                    VKDownloadButtonBuilder.build(
                        VKDownloadButtonCallbackData(
                            vk_id=vk_id,
                            use_callback_message_as_status=False,
                            action=DownloadAction.audio,
                        ),
                    ),
                    VKDownloadButtonBuilder.build(
                        VKDownloadButtonCallbackData(
                            vk_id=vk_id,
                            use_callback_message_as_status=False,
                            action=DownloadAction.video,
                        ),
                    ),
                ],
                cls._get_feed_buttons_row(item_id),
            ]
        ).as_markup()
