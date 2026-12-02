from aiogram.types import InlineKeyboardButton

from .download import CallbackIdentifier, DownloadCallbackData

PREFIX = "vk2"


class VKDownloadButtonCallbackData(DownloadCallbackData, prefix=PREFIX, sep="|"):
    vk_id: CallbackIdentifier


class VKDownloadButtonBuilder:
    @staticmethod
    def build(callback_data: VKDownloadButtonCallbackData) -> InlineKeyboardButton:
        return InlineKeyboardButton(
            text=callback_data.action.label, callback_data=callback_data.pack()
        )
