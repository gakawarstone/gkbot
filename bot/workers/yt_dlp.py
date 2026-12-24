import asyncio
import json
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

from yt_dlp.utils import DownloadError

from configs.env import BROKER_URL
from services.http import HttpService


async def get_info(url: str) -> dict:
    info = await _put_and_wait_for_result("ytdlp.extract_info", [url])
    if not isinstance(info, dict):
        raise DownloadError("Invalid metadata from yt-dlp worker")
    return info


async def download_video(url: str, opts: dict) -> str:
    result = await _put_and_wait_for_result("ytdlp.download_video", [url, opts])
    if isinstance(result, str):
        parsed = urlsplit(result)
        if parsed.scheme in ("http", "https") and parsed.hostname:
            return result
    raise DownloadError("Invalid download URL from yt-dlp worker")


async def _put_and_wait_for_result(func: str, args: Sequence[Any]) -> Any:
    if not BROKER_URL:
        raise ValueError("BROKER_URL is not set")

    task_id = await _enqueue(func, args)
    while True:
        response = await HttpService.get_json(BROKER_URL + "/result/" + task_id)
        status = response["status"]
        if status == "completed":
            break
        if status in ("failed", "cancelled"):
            raise DownloadError(f"yt-dlp task {status}: {response.get('result')}")
        await asyncio.sleep(1)

    # The worker also reports failures as JSON inside a completed task.
    result = response["result"]
    if isinstance(result, str) and result.lstrip().startswith("{"):
        result = json.loads(result)
    if isinstance(result, dict) and result.get("status") == "failed":
        raise DownloadError(result.get("error") or "yt-dlp worker failed")
    return result


async def _enqueue(func: str, args: Sequence[Any]) -> str:
    if not BROKER_URL:
        raise ValueError("BROKER_URL is not set")

    response = await HttpService.post_json(
        BROKER_URL + "/enqueue", {"function": func, "data": args}
    )
    return response["task_id"]
