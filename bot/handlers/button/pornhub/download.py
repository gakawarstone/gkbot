from aiogram import Router
from aiogram.types import CallbackQuery

from handlers.button.download import (
    DownloadRequest,
    VideoOptions,
)
from handlers.button.download import (
    download as download_media,
)
from services.ytdlp._types import VideoFileInfo
from ui.buttons.pornhub.download import PornhubDownloadButtonCallbackData


async def _video_options(url: str, video: VideoFileInfo) -> VideoOptions:
    return VideoOptions(has_spoiler=True)


async def download(
    callback: CallbackQuery,
    callback_data: PornhubDownloadButtonCallbackData | None = None,
) -> None:
    async def prepare_request(payload: str) -> DownloadRequest:
        data = (
            callback_data
            if callback_data is not None
            else PornhubDownloadButtonCallbackData.unpack(payload)
        )
        return DownloadRequest(
            url=f"https://www.pornhub.com/view_video.php?viewkey={data.ph_video_code}",
            use_callback_message_as_status=data.use_callback_message_as_status,
            media_type=data.action.media_type,
        )

    await download_media(
        callback,
        prepare_request=prepare_request,
        video_options=_video_options,
    )


def setup(r: Router) -> None:
    r.callback_query.register(download, PornhubDownloadButtonCallbackData.filter())
