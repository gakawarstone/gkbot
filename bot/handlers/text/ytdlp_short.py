from typing import Any

from aiogram import F, Router
from aiogram.filters import or_f

from extensions.handlers.message.base import BaseHandler
from filters.x import XVideoLink
from services.ytdlp import YtdlpDownloader
from ui.media import media_input_file
from utils.status_message import temporary_status


class YtdlpShortVideoHandler(BaseHandler):
    async def handle(self) -> Any:
        await self.event.delete()

        if not self.event.text:
            raise ValueError("No text provided in the message.")

        if not hasattr(self.event, "from_user") or not self.event.from_user:
            raise ValueError("No user information available in the message.")

        async with temporary_status(self.event, "Скачиваю " + self.event.text):
            await self.bot.send_chat_action(self.event.chat.id, "upload_video")
            async with YtdlpDownloader.download_video(self.event.text) as video:
                caption = f"<b>{self.event.from_user.username}</b> {self.event.text}"
                await self.event.answer_video(
                    media_input_file(video.file),
                    height=video.height,
                    width=video.width,
                    duration=int(video.duration),
                    supports_streaming=True,
                    caption=caption,
                )


def setup(r: Router) -> None:
    r.message.register(
        YtdlpShortVideoHandler,
        or_f(
            F.text.startswith("https://youtube.com/shorts"),
            F.text.startswith("https://www.youtube.com/shorts"),
            F.text.startswith("https://www.instagram.com/reel"),
            XVideoLink(),
            F.text.startswith("https://vk.com/clip-"),
        ),
    )
