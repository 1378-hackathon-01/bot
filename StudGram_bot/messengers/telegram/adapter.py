import asyncio
import logging
from typing import List, Optional

from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest, TelegramNetworkError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from messengers.base import Keyboard, split_text
from messengers.telegram.callback_data import CallbackPayloads
from messengers.telegram.formatting import markdown_to_html

# запас под HTML-теги и экранирование относительно лимита Telegram в 4096 символов
TELEGRAM_TEXT_LIMIT = 3500

# Прокси до Telegram периодически подвисает на установке соединения — повторяем запрос
SEND_ATTEMPTS = 3

logger = logging.getLogger(__name__)


async def with_retries(request, attempts: int = SEND_ATTEMPTS):
    """Выполняет запрос к Telegram, повторяя его при сетевых ошибках (таймаут, обрыв прокси)"""
    for attempt in range(1, attempts + 1):
        try:
            return await request()
        except TelegramAPIError as e:
            # ответ от Telegram получен (кроме сетевых ошибок) — повтор не поможет
            if not isinstance(e, TelegramNetworkError) or attempt == attempts:
                raise
            error = e
        except (asyncio.TimeoutError, OSError) as e:
            if attempt == attempts:
                raise
            error = e
        logger.warning(f"Сетевая ошибка Telegram ({type(error).__name__}), попытка {attempt}/{attempts}")
        await asyncio.sleep(0.5 * attempt)


class TelegramMessenger:
    """Отправка сообщений через Telegram Bot API"""

    platform = "telegram"
    title = "Telegram"

    def __init__(self, bot: Bot):
        self.bot = bot
        self.payloads = CallbackPayloads()

    def _to_markup(self, attachments: Optional[List[Keyboard]]) -> Optional[InlineKeyboardMarkup]:
        rows = [row for keyboard in attachments or [] for row in keyboard.rows]
        if not rows:
            return None
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=b.text, callback_data=self.payloads.encode(b.payload)) for b in row]
            for row in rows
        ])

    async def send_to_user(self, user_id: int, text: str, attachments: Optional[List[Keyboard]] = None) -> None:
        # в Telegram ID личного чата с ботом совпадает с ID пользователя
        await self.send_message(user_id, text, attachments)

    async def send_message(self, chat_id: int, text: str, attachments: Optional[List[Keyboard]] = None) -> None:
        chunks = split_text(text, TELEGRAM_TEXT_LIMIT)
        markup = self._to_markup(attachments)
        for i, chunk in enumerate(chunks):
            is_last = i == len(chunks) - 1
            reply_markup = markup if is_last else None
            try:
                await with_retries(lambda: self.bot.send_message(
                    chat_id=chat_id, text=markdown_to_html(chunk),
                    parse_mode=ParseMode.HTML, reply_markup=reply_markup))
            except TelegramBadRequest:
                # разметка не разобралась — отправляем как есть
                await with_retries(lambda: self.bot.send_message(
                    chat_id=chat_id, text=chunk, reply_markup=reply_markup))
