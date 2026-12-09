import logging
from services.bot_service import BotService
from config import active_chats

logger = logging.getLogger(__name__)

async def handle_callback(bot_service: BotService, chat_id: int, user_id: int, payload: str):
    """Обрабатывает нажатия на кнопки (общая логика для MAX и Telegram)"""
    logger.info(f"Callback в чате {chat_id} от {user_id}: '{payload}'")
    active_chats[chat_id] = user_id

    try:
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
