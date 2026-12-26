from aiogram import Router
from aiogram.types import CallbackQuery, InaccessibleMessage, URLInputFile

from configs.timeouts import AUDIO_TRANSFER_TIMEOUT_SECONDS
from services.sasflix import SasflixService
from ui.buttons.sasflix import (
    SasflixDownloadButtonCallbackData,
)
from utils.status_message import temporary_status


async def download(
    callback: CallbackQuery,
    callback_data: SasflixDownloadButtonCallbackData | None = None,
) -> None:
    if callback.message is None or isinstance(callback.message, InaccessibleMessage):
        raise ValueError("Callback message is inaccessible or None")
    if callback.data is None:
        raise ValueError("Callback data cannot be None")
    if callback.bot is None:
        raise ValueError("Callback bot is not configured")

    if callback_data is None:
        callback_data = SasflixDownloadButtonCallbackData.unpack(callback.data)
    topic_url = f"https://sasflix.ru/topics/{callback_data.topic_uuid}"
    async with temporary_status(
        callback.message, "Cкачиваю " + topic_url, callback=callback
    ):
        audio = await SasflixService.get_audio(topic_url)
        await callback.bot(
            callback.message.answer_audio(
                audio=URLInputFile(
                    SasflixService.get_audio_url(audio.uuid),
                    timeout=AUDIO_TRANSFER_TIMEOUT_SECONDS,
                ),
                title=audio.title,
                performer="GKBOT",
                duration=audio.duration,
            ),
            request_timeout=AUDIO_TRANSFER_TIMEOUT_SECONDS,
        )


def setup(router: Router) -> None:
    router.callback_query.register(download, SasflixDownloadButtonCallbackData.filter())
