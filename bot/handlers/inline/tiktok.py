import hashlib

from aiogram import Router
from aiogram.types import (
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultVideo,
    InputTextMessageContent,
)

from configs import env
from extensions.handlers.query.failed import async_return_failed_result_if
from filters.tiktok import TikTokVideoLink
from services.tiktok import TikTokInfoExtractionFailed, TikTokService

from ._types import ResultsType


@async_return_failed_result_if(
    exceptions_to_handle=[TikTokInfoExtractionFailed],
    message_to_send="download failed: {} try to send this link direct to bot",
    description="try to send link direct to bot",
)
async def _get_results(query: InlineQuery) -> ResultsType:
    link = query.query.split(" ")[0]
    video_url, thumbnail_url = await TikTokService.get_inline_video(link)
    result_id = hashlib.md5(query.query.encode()).hexdigest()
    thumbnail_url = thumbnail_url or env.TIKTOK_THUMBNAIL_URL
    if not thumbnail_url:
        return [
            InlineQueryResultArticle(
                id=result_id,
                title="TikTok",
                description="Send video link",
                input_message_content=InputTextMessageContent(
                    message_text=video_url, parse_mode=None
                ),
            )
        ]
    return [
        InlineQueryResultVideo(
            id=result_id,
            title="Tiktok video",
            description="tap to send",
            video_url=video_url,
            mime_type="video/mp4",
            thumbnail_url=thumbnail_url,
            caption=query.query,
        ),
    ]


async def send_tiktok(query: InlineQuery) -> bool:
    results: ResultsType = await _get_results(query)
    return await query.answer(
        results=results,
        cache_time=24 * 60 * 60
        if isinstance(results[0], InlineQueryResultVideo)
        else 30,
        is_personal=False,
    )


def setup(router: Router) -> None:
    router.inline_query.register(send_tiktok, TikTokVideoLink())
