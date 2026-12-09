"""Общий для всех мессенджеров интерфейс отправки сообщений и клавиатур.

Логика бота (services/bot_service.py) работает только с этими типами,
а адаптеры в messengers/max и messengers/telegram переводят их в API конкретного мессенджера.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Protocol


@dataclass(frozen=True)
class Button:
    """Инлайн-кнопка: текст и payload, который вернётся в callback"""
    text: str
    payload: str


@dataclass
class Keyboard:
    """Инлайн-клавиатура из рядов кнопок"""
    rows: List[List[Button]] = field(default_factory=list)

    def row(self, *buttons: Button) -> "Keyboard":
        self.rows.append(list(buttons))
        return self

    def as_markup(self) -> "Keyboard":
        return self


class Messenger(Protocol):
    """Транспорт, через который BotService общается с пользователем"""

    platform: str
    """Код мессенджера в API StudGram: max / telegram (students/{platform}/{id}, поле {platform}Id)"""

    title: str
    """Название мессенджера для показа пользователю"""

    async def send_message(self, chat_id: int, text: str, attachments: Optional[List[Keyboard]] = None) -> None:
        ...

    async def send_to_user(self, user_id: int, text: str, attachments: Optional[List[Keyboard]] = None) -> None:
        """Личное сообщение по ID пользователя в мессенджере (когда chat_id неизвестен)"""
        ...


def split_text(text: str, limit: int) -> List[str]:
    """Режет длинный текст на части не длиннее limit, по возможности по переводам строк"""
    if len(text) <= limit:
        return [text]

    chunks = []
    rest = text
    while len(rest) > limit:
        cut = rest.rfind("\n", 0, limit)
        if cut <= 0:
            cut = limit
        chunks.append(rest[:cut])
        rest = rest[cut:].lstrip("\n")
    if rest:
        chunks.append(rest)
    return chunks
