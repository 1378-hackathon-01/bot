import asyncio

from aiohttp.test_utils import TestClient, TestServer

from config import users_db, pending_registrations
from messengers.webhook import SECRET_HEADER, create_app
from models.user import User, UserStatus
from services.bot_service import BotService
from services.request_notifications import RequestNotifier


class FakeMessenger:
    platform = "telegram"
    title = "Telegram"

    def __init__(self):
        self.to_users = []

    async def send_message(self, chat_id, text, attachments=None):
        raise AssertionError("уведомление должно идти по ID пользователя")

    async def send_to_user(self, user_id, text, attachments=None):
        self.to_users.append((user_id, text, [b.payload for k in attachments or [] for r in k.rows for b in r]))


def event(kind, **extra):
    return {"event": kind, "studentId": "s-1", "fullName": "Иванов Иван", "telegramId": 555,
            "institution": "ЛЭТИ", "faculty": "ФКТИ", "group": "1378", **extra}


def make_notifier():
    messenger = FakeMessenger()
    return RequestNotifier(BotService(messenger)), messenger


def teardown_function():
    users_db.pop(555, None)
    pending_registrations.pop(555, None)


def test_approved_restores_forgotten_user_and_sends_full_menu():
    notifier, messenger = make_notifier()

    asyncio.run(notifier.handle(event("Approved")))

    user = users_db[555]
    assert user.application_approved and user.status == UserStatus.APPROVED
    assert user.system_id == "s-1" and user.group == "1378"
    user_id, text, payloads = messenger.to_users[0]
    assert user_id == 555 and "1378" in text
    assert "menu_schedule" in payloads


def test_approved_updates_existing_user():
    notifier, _ = make_notifier()
    users_db[555] = User(user_id=555, full_name="Иванов Иван", university="ЛЭТИ", group="1378",
                         system_id="s-1", in_chat_mode=True)

    asyncio.run(notifier.handle(event("Approved")))

    assert users_db[555].application_approved and not users_db[555].in_chat_mode


def test_declined_forgets_user_and_offers_new_request():
    notifier, messenger = make_notifier()
    users_db[555] = User(user_id=555, full_name="Иванов Иван", university="ЛЭТИ", group="1378", system_id="s-1")

    asyncio.run(notifier.handle(event("Declined")))

    assert 555 not in users_db
    _, text, payloads = messenger.to_users[0]
    assert "отклонена" in text and payloads == ["restart_registration"]


def test_event_for_other_messenger_is_ignored():
    notifier, messenger = make_notifier()
    assert notifier.recipient(event("Approved", telegramId=None, maxId=777)) is None
    assert notifier.recipient(event("Unknown")) is None


def post(app, payload, headers=None):
    async def run():
        async with TestClient(TestServer(app)) as client:
            resp = await client.post("/notify", json=payload, headers=headers or {})
            body = await resp.json()
            await asyncio.sleep(0.05)  # даём фоновой отправке завершиться
            return resp.status, body
    return asyncio.run(run())


def test_webhook_rejects_wrong_secret():
    notifier, messenger = make_notifier()
    status, _ = post(create_app(notifier, "secret"), event("Approved"), {SECRET_HEADER: "wrong"})
    assert status == 401 and not messenger.to_users


def test_webhook_accepts_and_notifies():
    notifier, messenger = make_notifier()
    status, body = post(create_app(notifier, "secret"), event("Approved"), {SECRET_HEADER: "secret"})
    assert status == 202 and body == {"accepted": True}
    assert messenger.to_users[0][0] == 555


def test_webhook_skips_event_without_our_id():
    notifier, messenger = make_notifier()
    status, body = post(create_app(notifier, "secret"), event("Approved", telegramId=None),
                        {SECRET_HEADER: "secret"})
    assert status == 200 and body == {"accepted": False} and not messenger.to_users


def test_group_events_deliver_message_without_changing_student_registration():
    notifier, messenger = make_notifier()
    for kind in ("AssignmentPublished", "ScheduleChanged"):
        asyncio.run(notifier.handle(event(kind, message="Обновление группы")))
    assert messenger.to_users == [(555, "Обновление группы", [])] * 2
    assert 555 not in users_db


def test_deadline_reminder_confirms_messenger_delivery():
    notifier, messenger = make_notifier()
    status, body = post(create_app(notifier, "secret"), event("AssignmentReminder", message="До завтра"),
                        {SECRET_HEADER: "secret"})
    assert status == 200 and body == {"accepted": True}
    assert messenger.to_users == [(555, "До завтра", [])]


def test_failed_reminder_can_be_retried():
    from unittest.mock import AsyncMock

    notifier, messenger = make_notifier()
    messenger.send_to_user = AsyncMock(side_effect=RuntimeError("Messenger unavailable"))

    async def run():
        async with TestClient(TestServer(create_app(notifier, "secret"))) as client:
            response = await client.post("/notify", json=event("AssignmentReminder", message="До завтра"),
                                         headers={SECRET_HEADER: "secret"})
            assert response.status >= 500

    asyncio.run(run())
