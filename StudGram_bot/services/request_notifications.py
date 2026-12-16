"""Уведомления студенту о решении по заявке — приходят от backend через вебхук"""
import logging

from config import users_db, pending_registrations
from messengers.base import Button, Keyboard
from models.user import User, UserStatus
from services.bot_service import BotService

logger = logging.getLogger(__name__)

APPROVED = "Approved"
DECLINED = "Declined"


class RequestNotifier:
    def __init__(self, bot_service: BotService):
        self.bot_service = bot_service
        self.messenger = bot_service.bot
        self.id_field = bot_service.api_service.messenger_id_field

    def recipient(self, event: dict):
        """ID студента в нашем мессенджере или None, если событие не для этого бота"""
        user_id = event.get(self.id_field)
        if event.get("event") not in (APPROVED, DECLINED, "AssignmentPublished", "ScheduleChanged", "AssignmentReminder") or not user_id:
            return None
        return int(user_id)

    async def handle(self, event: dict) -> None:
        user_id = self.recipient(event)
        if user_id is None:
            return
        logger.info(f"Событие заявки {event['event']} для {self.id_field}={user_id}")
        if event["event"] == APPROVED:
            await self._approved(user_id, event)
        elif event["event"] in ("AssignmentPublished", "ScheduleChanged", "AssignmentReminder"):
            await self.messenger.send_to_user(user_id, event["message"])
        else:
            await self._declined(user_id, event)

    async def _approved(self, user_id: int, event: dict):
        user = users_db.get(user_id)
        if user is None:
            # бот мог перезапуститься и забыть студента — восстанавливаем по данным из события
            user = User(
                user_id=user_id,
                full_name=event.get("fullName") or "",
                university=event.get("institution", ""),
                group=event.get("group", ""),
                faculty=event.get("faculty"),
                system_id=event.get("studentId"),
            )
            users_db[user_id] = user
        user.application_approved = True
        user.status = UserStatus.APPROVED
        user.in_chat_mode = False
        pending_registrations.pop(user_id, None)

        text = (
            "🎉 Заявка одобрена!\n\n"
            f"Вы добавлены в группу {event.get('group')} "
            f"({event.get('faculty')}, {event.get('institution')}).\n\n"
            "Теперь доступны расписание, дисциплины с заданиями и AI-ассистент."
        )
        await self.messenger.send_to_user(user_id, text, [self.bot_service.main_menu_keyboard(user)])

    async def _declined(self, user_id: int, event: dict):
        users_db.pop(user_id, None)
        pending_registrations.pop(user_id, None)

        text = (
            "❌ Заявка отклонена\n\n"
            f"Администрация {event.get('institution')} не подтвердила вашу привязку "
            f"к группе {event.get('group')} ({event.get('faculty')}).\n\n"
            "Проверьте ФИО и группу и подайте заявку заново."
        )
        keyboard = Keyboard().row(Button(text="🔄 Подать заявку заново", payload="restart_registration"))
        await self.messenger.send_to_user(user_id, text, [keyboard])
