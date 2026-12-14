import asyncio
from unittest.mock import AsyncMock

import pytest

from config import users_db
from handlers.messages import match_command
from messengers.base import Button, Keyboard, split_text
from messengers.telegram.callback_data import CALLBACK_DATA_LIMIT, CallbackPayloads
from messengers.telegram.formatting import markdown_to_html
from models.user import User, UserStatus
from services.bot_service import BotService
from services.studgram_api import StudGramAPIService


class FakeMessenger:
    platform = "telegram"
    title = "Telegram"

    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, attachments=None):
        self.sent.append((chat_id, text, attachments))


def test_split_text_keeps_short_text():
    assert split_text("привет", 10) == ["привет"]


def test_split_text_cuts_by_newlines_within_limit():
    text = "\n".join(f"строка {i}" for i in range(100))
    chunks = split_text(text, 50)
    assert all(len(c) <= 50 for c in chunks)
    assert "\n".join(chunks) == text


def test_split_text_cuts_long_line_hard():
    chunks = split_text("а" * 25, 10)
    assert chunks == ["а" * 10, "а" * 10, "а" * 5]


def test_short_payload_is_passed_as_is():
    payloads = CallbackPayloads()
    assert payloads.encode("menu_schedule") == "menu_schedule"
    assert payloads.decode("menu_schedule") == "menu_schedule"


def test_long_cyrillic_payload_is_shortened_and_restored():
    payloads = CallbackPayloads()
    payload = "university_123456789_Санкт-Петербургский_государственный_электротехнический_университет"
    data = payloads.encode(payload)
    assert len(data.encode("utf-8")) <= CALLBACK_DATA_LIMIT
    assert payloads.decode(data) == payload


def test_keyboard_rows():
    kb = Keyboard().row(Button("A", "a"), Button("B", "b")).row(Button("C", "c"))
    assert kb.as_markup() is kb
    assert [[b.payload for b in row] for row in kb.rows] == [["a", "b"], ["c"]]


@pytest.mark.parametrize("text,command", [
    ("ДЗ", "задания"),
    ("/menu", "меню"),
    ("Главное меню", "меню"),
    ("что-то своё", "что-то своё"),
])
def test_match_command(text, command):
    assert match_command(text) == command


@pytest.mark.parametrize("platform,field", [("max", "maxId"), ("telegram", "telegramId")])
def test_api_uses_messenger_specific_student_id(platform, field):
    service = StudGramAPIService(platform)
    service.client.request = AsyncMock(side_effect=[None, {"id": "student-1"}])

    student_id = asyncio.run(service.register_student(42, "Иванов Иван"))

    assert student_id == "student-1"
    lookup, create = service.client.request.call_args_list
    assert lookup.args == ("GET", f"students/{platform}/42")
    assert create.args == ("POST", "students", {field: 42, "fullName": "Иванов Иван"})


def test_api_rejects_unknown_platform():
    with pytest.raises(ValueError):
        StudGramAPIService("icq")


def test_main_menu_for_approved_user_goes_through_messenger():
    messenger = FakeMessenger()
    service = BotService(messenger)
    user = User(user_id=7, full_name="Иванов Иван", university="ЛЭТИ", group="1378",
                status=UserStatus.APPROVED, system_id="s-1", application_approved=True)
    users_db[7] = user
    try:
        asyncio.run(service.send_main_menu(100, user))
    finally:
        users_db.pop(7, None)

    chat_id, _, attachments = messenger.sent[-1]
    payloads = [b.payload for row in attachments[0].rows for b in row]
    assert chat_id == 100
    assert payloads == ["menu_schedule", "menu_subjects", "menu_assignments", "menu_chatbot", "menu_profile"]


@pytest.mark.parametrize("text,expected", [
    ("**1. БД**", "<b>1. БД</b>"),
    ("*Сокр.: БД*", "<i>Сокр.: БД</i>"),
    ("**Дисциплины** (3):\n*Содержание:* a < b & c", "<b>Дисциплины</b> (3):\n<i>Содержание:</i> a &lt; b &amp; c"),
    ("2 * 3 = 6", "2 * 3 = 6"),
])
def test_markdown_to_html(text, expected):
    assert markdown_to_html(text) == expected


def test_with_retries_repeats_network_errors():
    from aiogram.exceptions import TelegramNetworkError
    from aiogram.methods import SendMessage
    from messengers.telegram.adapter import with_retries

    method = SendMessage(chat_id=1, text="x")
    calls = AsyncMock(side_effect=[TelegramNetworkError(method, "timeout"), asyncio.TimeoutError(), "ok"])
    assert asyncio.run(with_retries(calls)) == "ok"
    assert calls.call_count == 3


def test_with_retries_does_not_repeat_bad_request():
    from aiogram.exceptions import TelegramBadRequest
    from aiogram.methods import SendMessage
    from messengers.telegram.adapter import with_retries

    calls = AsyncMock(side_effect=TelegramBadRequest(SendMessage(chat_id=1, text="x"), "bad"))
    with pytest.raises(TelegramBadRequest):
        asyncio.run(with_retries(calls))
    assert calls.call_count == 1
