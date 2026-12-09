"""Обработка входящих текстовых сообщений — общая для MAX и Telegram"""
import logging
from typing import Optional

from config import users_db, pending_registrations, active_chats
from handlers.commands import CommandHandler
from models.user import CalendarState
from services.bot_service import BotService
from services.university_service import UniversityService

logger = logging.getLogger(__name__)

COMMAND_SYNONYMS = {
    'расписание': ['расписание'],
    'календарь': ['календарь'],
    'задания': ['задания', 'домашние задания', 'дз'],
    'мой профиль': ['мой профиль', 'профиль', 'мои данные'],
    'предыдущий месяц': ['предыдущий месяц', 'пред месяц'],
    'следующий месяц': ['следующий месяц', 'след месяц'],
    'сегодня': ['сегодня', 'текущий день'],
    'назад': ['назад'],
    'меню': ['меню', 'главное меню', '/menu'],
}

EXIT_CHAT_WORDS = ['меню', 'назад', '/menu']


def match_command(text: str) -> str:
    """Приводит синоним команды к её каноническому имени (или возвращает текст как есть)"""
    lowered = text.lower()
    for command, synonyms in COMMAND_SYNONYMS.items():
        if lowered in synonyms:
            return command
    return text


class MessageHandler:
    """Маршрутизация текстовых сообщений: регистрация, AI-чат, команды меню"""

    def __init__(self, bot_service: BotService):
        self.bot_service = bot_service
        self.commands = CommandHandler(bot_service)

    async def handle_start(self, chat_id: int, user_id: int):
        """Первый запуск бота (/start в Telegram, bot_started в MAX)"""
        active_chats[chat_id] = user_id
        if user_id in users_db:
            user = users_db[user_id]
            user.in_chat_mode = False
            await self.bot_service.send_main_menu(chat_id, user)
        else:
            await self.bot_service.start_registration(chat_id, user_id)

    async def handle_text(self, chat_id: int, user_id: int, text: str, image_url: Optional[str] = None):
        text = (text or "").strip()
        active_chats[chat_id] = user_id

        try:
            user = users_db.get(user_id)

            if user and user.in_chat_mode and text.lower() not in EXIT_CHAT_WORDS:
                if image_url:
                    handled = await self.bot_service.handle_ai_message_with_image(chat_id, user, text, image_url)
                else:
                    handled = await self.bot_service.handle_ai_message(chat_id, user, text)
                if handled:
                    return

            if user_id in pending_registrations:
                await self._handle_registration(chat_id, user_id, text)
                return

            if not user:
                await self.bot_service.start_registration(chat_id, user_id)
                return

            if user.calendar_state == CalendarState.SELECTING_DATE:
                handled = await self.bot_service.handle_date_selection(chat_id, user, text)
                if handled:
                    return

            await self.commands.handle_command(chat_id, user, match_command(text))

        except Exception as e:
            logger.exception(f"Ошибка обработки сообщения: {e}")
            await self.bot_service.bot.send_message(chat_id=chat_id, text="❌ Произошла ошибка. Попробуйте позже.")

    async def _handle_registration(self, chat_id: int, user_id: int, text: str):
        reg_data = pending_registrations[user_id]
        logger.info(f"Регистрация пользователя {user_id}, шаг: {reg_data.get('step')}")

        if reg_data["step"] != "full_name":
            await self.bot_service.bot.send_message(
                chat_id=chat_id,
                text="👆 Выберите вариант кнопкой выше или отправьте /start, чтобы начать заново."
            )
            return

        is_valid, validation_msg = UniversityService.validate_full_name(text)
        if not is_valid:
            await self.bot_service.bot.send_message(chat_id=chat_id, text=f"❌ {validation_msg}")
            return

        reg_data["full_name"] = text
        reg_data["step"] = "university"
        await self.bot_service.send_university_selection(chat_id, user_id)
