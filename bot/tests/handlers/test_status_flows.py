import asyncio
from collections.abc import AsyncGenerator
from importlib import import_module
from io import BytesIO
from itertools import count
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiogram.methods import (
    DeleteEphemeralMessage,
    EditMessageText,
    SendMessage,
)

from extensions.handlers.message.base import BaseHandler
from handlers.text.instagram import InstagramPostDownloadHandler
from handlers.user.chatgpt.answer import AnswerHandler as ChatAnswerHandler
from handlers.user.cvision import AnswerHandler as VisionAnswerHandler
from services.agents.image_explainer import ImageExplainer
from services.instagram import InstagramService
from services.llm import OpenRouter
from services.llm.openrouter import StreamChunk
from tests.mocks.status import StatusHarness


async def test_cancelled_text_download_removes_personal_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    harness = StatusHarness(monkeypatch)
    monkeypatch.setattr(
        InstagramService,
        "get_photos",
        AsyncMock(side_effect=asyncio.CancelledError),
    )
    handler = InstagramPostDownloadHandler(event=harness.message, bot=harness.bot)

    with pytest.raises(asyncio.CancelledError):
        await handler.handle()

    sends = [method for method in harness.methods if isinstance(method, SendMessage)]
    assert len(sends) == 1
    assert sends[0].ephemeral_message_parameters is not None
    assert sends[0].ephemeral_message_parameters.receiver_user_id == harness.user.id
    assert isinstance(harness.methods[-1], DeleteEphemeralMessage)


@pytest.mark.parametrize("source", ["chat", "vision"])
@pytest.mark.parametrize(
    "chat_type, failure",
    [("private", False), ("supergroup", False), ("supergroup", True)],
)
async def test_generation_wait_is_temporary_and_final_response_persists(
    monkeypatch: pytest.MonkeyPatch, source: str, chat_type: str, failure: bool
) -> None:
    harness = StatusHarness(monkeypatch, chat_type)

    async def chat_stream(*args: object) -> AsyncGenerator[StreamChunk]:
        if failure:
            raise OSError("generation failed")
        yield StreamChunk("An", "content")
        yield StreamChunk("swer", "content")

    async def vision_stream(*args: object, **kwargs: object) -> AsyncGenerator[str]:
        if failure:
            raise OSError("generation failed")
        yield "An"
        yield "swer"

    clock = count(step=2)
    module = import_module(
        "handlers.user.chatgpt.answer" if source == "chat" else "handlers.user.cvision"
    )
    monkeypatch.setattr(
        module,
        "time",
        SimpleNamespace(time=lambda: next(clock), monotonic=lambda: next(clock)),
    )
    handler: BaseHandler
    if source == "chat":
        monkeypatch.setattr(OpenRouter, "stream", chat_stream)
        handler = ChatAnswerHandler(
            event=harness.message, state=AsyncMock(), data={"messages": []}
        )
    else:
        monkeypatch.setattr(ImageExplainer, "explain", vision_stream)
        monkeypatch.setattr(
            VisionAnswerHandler, "_get_io", AsyncMock(return_value=BytesIO(b"image"))
        )
        message = harness.message.model_copy(
            update={"photo": [AsyncMock(file_id="photo")]}
        )
        handler = VisionAnswerHandler(event=message, state=AsyncMock())
    if failure:
        with pytest.raises(OSError, match="generation failed"):
            await handler.handle()
    else:
        await handler.handle()
    sends = [method for method in harness.methods if isinstance(method, SendMessage)]
    if chat_type == "supergroup":
        assert sends[0].ephemeral_message_parameters is not None
        assert any(
            isinstance(method, DeleteEphemeralMessage) for method in harness.methods
        )
        if not failure:
            assert len(sends) == 2
            final = harness.methods[-1]
            assert isinstance(final, EditMessageText)
            assert final.text == "Answer"
            assert sends[1].ephemeral_message_parameters is None
    elif not failure:
        assert len(sends) == 1
        final = harness.methods[-1]
        assert isinstance(final, EditMessageText)
        assert final.text == "Answer"
