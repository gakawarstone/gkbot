from aiogram import Router
from aiogram.types import CallbackQuery

from handlers.button.download import (
    DownloadRequest,
)
from handlers.button.download import (
    download as download_media,
)
from ui.buttons.compatibility import LegacyDownloadCallbackFilter, unpack_callback
from ui.buttons.vk import VKDownloadButtonCallbackData
from utils.vk import reconstruct_vk_url


async def download(
    callback: CallbackQuery,
    callback_data: VKDownloadButtonCallbackData | None = None,
) -> None:
    async def prepare_request(payload: str) -> DownloadRequest:
        data = (
            callback_data
            if callback_data is not None
            else unpack_callback(VKDownloadButtonCallbackData, payload)
        )
        return DownloadRequest(
            url=reconstruct_vk_url(data.vk_id),
            use_callback_message_as_status=data.use_callback_message_as_status,
            media_type=data.action.media_type,
        )

    await download_media(
        callback,
        prepare_request=prepare_request,
        require_callback=True,
    )


def setup(r: Router) -> None:
    r.callback_query.register(download, VKDownloadButtonCallbackData.filter())
    r.callback_query.register(
        download, LegacyDownloadCallbackFilter(VKDownloadButtonCallbackData)
    )
