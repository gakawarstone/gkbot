from aiogram import Router
from aiogram.types import CallbackQuery, FSInputFile, InaccessibleMessage

from configs.timeouts import AUDIO_TRANSFER_TIMEOUT_SECONDS
from services.matreshka import MatreshkaService
from ui.buttons.matreshka import (
    MatreshkaDownloadButtonCallbackData,
)
from utils.status_message import temporary_status


async def download(
    callback: CallbackQuery,
    callback_data: MatreshkaDownloadButtonCallbackData | None = None,
) -> None:
    if callback.message is None or isinstance(callback.message, InaccessibleMessage):
        raise ValueError("Callback message is inaccessible or None")
    if callback.data is None:
        raise ValueError("Callback data cannot be None")
    if callback.bot is None:
        raise ValueError("Callback bot is not configured")

    if callback_data is None:
        callback_data = MatreshkaDownloadButtonCallbackData.unpack(callback.data)
    video_url = f"https://matreshka.tv/video/{callback_data.video_id}"
    async with temporary_status(
        callback.message, "Cкачиваю " + video_url, callback=callback
    ):
        video = await MatreshkaService.get_video(video_url)
        async with MatreshkaService.download_audio(video) as audio:
            await callback.bot(
                callback.message.answer_audio(
                    audio=FSInputFile(audio.path),
                    title=audio.title,
                    performer="GKBOT",
                    duration=audio.duration,
                ),
                request_timeout=AUDIO_TRANSFER_TIMEOUT_SECONDS,
            )


def setup(router: Router) -> None:
    router.callback_query.register(
        download, MatreshkaDownloadButtonCallbackData.filter()
    )
