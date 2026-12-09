"""Запуск бота StudGram в MAX: python -m messengers.max"""
import asyncio
import logging

from maxapi import Bot, Dispatcher
from maxapi.types import BotStarted, MessageCallback, MessageCreated

from config import MAX_BOT_TOKEN, BOT_WEBHOOK_SECRET, WEBHOOK_PORT
from handlers import MessageHandler, handle_callback
from messengers.max.adapter import MaxMessenger
from services.bot_service import BotService
from services.request_notifications import RequestNotifier
from services.studgram_api import StudGramAPIService
from messengers.webhook import start_webhook_server

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

dp = Dispatcher()


def build(bot: Bot):
    bot_service = BotService(MaxMessenger(bot))
    message_handler = MessageHandler(bot_service)
    notifier = RequestNotifier(bot_service)

    @dp.bot_started()
    async def on_bot_started(event: BotStarted):
        logger.info(f"Бот запущен для пользователя {event.from_user.user_id} в чате {event.chat_id}")
        await message_handler.handle_start(event.chat_id, event.from_user.user_id)

    @dp.message_created()
    async def on_message(event: MessageCreated):
        body = event.message.body
        text = body.text if body and body.text else ""

        image_url = None
        for attachment in getattr(event.message, 'attachments', None) or []:
            if getattr(attachment, 'type', None) == "image":
                image_url = getattr(attachment, 'url', None)
                break

        logger.info(f"Сообщение от {event.from_user.first_name} ({event.from_user.user_id}): '{text}'")
        await message_handler.handle_text(event.chat.chat_id, event.from_user.user_id, text, image_url)

    @dp.message_callback()
    async def on_callback(event: MessageCallback):
        await handle_callback(bot_service, event.chat.chat_id, event.from_user.user_id, event.callback.payload)

    return notifier


async def main():
    bot = Bot(MAX_BOT_TOKEN)
    notifier = build(bot)
    await start_webhook_server(notifier, BOT_WEBHOOK_SECRET, WEBHOOK_PORT)

    institutions = await StudGramAPIService().get_institutions()
    if institutions:
        logger.info(f"✅ Подключение к API успешно. Доступно {len(institutions)} учебных заведений")
    else:
        logger.warning("⚠️ Не удалось подключиться к API StudGram")

    logger.info("🤖 StudGram Bot (MAX) запущен и готов к работе!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    if not MAX_BOT_TOKEN:
        logger.warning("MAX_BOT_TOKEN не задан — бот MAX не запускается")
        raise SystemExit(0)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
