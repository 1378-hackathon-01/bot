from typing import List, Optional

from maxapi import Bot
from maxapi.types import CallbackButton
from maxapi.utils.inline_keyboard import InlineKeyboardBuilder

from messengers.base import Keyboard


class MaxMessenger:
    """Отправка сообщений через MAX Bot API"""

    platform = "max"
    title = "MAX"

    def __init__(self, bot: Bot):
        self.bot = bot

    @staticmethod
    def _to_markup(keyboard: Keyboard):
        builder = InlineKeyboardBuilder()
        for row in keyboard.rows:
            builder.row(*(CallbackButton(text=b.text, payload=b.payload) for b in row))
        return builder.as_markup()

    async def send_message(self, chat_id: int, text: str, attachments: Optional[List[Keyboard]] = None) -> None:
        markup = [self._to_markup(k) for k in attachments] if attachments else None
        await self.bot.send_message(chat_id=chat_id, text=text, attachments=markup)

    async def send_to_user(self, user_id: int, text: str, attachments: Optional[List[Keyboard]] = None) -> None:
        markup = [self._to_markup(k) for k in attachments] if attachments else None
        await self.bot.send_message(user_id=user_id, text=text, attachments=markup)
