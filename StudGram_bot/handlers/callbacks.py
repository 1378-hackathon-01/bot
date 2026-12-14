import logging
from services.bot_service import BotService
from uuid import UUID
from config import active_chats, users_db

logger = logging.getLogger(__name__)

async def handle_callback(bot_service: BotService, chat_id: int, user_id: int, payload: str):
    """Обрабатывает нажатия на кнопки (общая логика для MAX и Telegram)"""
    logger.info(f"Callback в чате {chat_id} от {user_id}: '{payload}'")
    active_chats[chat_id] = user_id

    try:
        if payload.startswith("done_"):
            user = users_db.get(user_id)
            if not user or not user.system_id:
                await bot_service.bot.send_message(chat_id, "Откройте /start и повторите попытку.")
                return
            try:
                assignment_id = str(UUID(payload[5:]))
            except ValueError:
                await bot_service.bot.send_message(chat_id, "Некорректный номер задания.")
                return
            completed = await bot_service.api_service.complete_assignment(user.system_id, assignment_id)
            text = "Задание отмечено выполненным." if completed else "Не удалось отметить задание. Обновите список."
            await bot_service.bot.send_message(chat_id, text)
            return
        handled = await bot_service.handle_callback(payload, chat_id)

        if not handled:
            logger.error(f"Не удалось обработать callback: {payload}")
            await bot_service.bot.send_message(chat_id=chat_id, text="❌ Не удалось обработать действие")

    except Exception as e:
        logger.error(f"Ошибка обработки callback: {e}")
        await bot_service.bot.send_message(
            chat_id=chat_id,
            text="⚠️ Произошла ошибка при обработке действия. Попробуйте позже."
        )
