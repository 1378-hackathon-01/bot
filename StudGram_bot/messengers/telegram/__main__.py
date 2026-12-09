"""Запуск бота StudGram в Telegram: python -m messengers.telegram"""
import asyncio
import base64
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command, CommandStart
from aiogram.types import BotCommand, CallbackQuery, Message

from config import TELEGRAM_BOT_TOKEN, PROXY_URL, BOT_WEBHOOK_SECRET, WEBHOOK_PORT
from handlers import MessageHandler, handle_callback
from messengers.telegram.adapter import TelegramMessenger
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

# Короткий таймаут запроса: при зависшем соединении лучше быстро повторить (см. adapter.with_retries),
# чем ждать стандартные 60 секунд
REQUEST_TIMEOUT = 10

dp = Dispatcher()


async def answer_quietly(query: CallbackQuery):
    """Убирает «часики» на кнопке; ошибка сети здесь не должна мешать обработке нажатия"""
    try:
        await query.answer()
    except Exception as e:
        logger.warning(f"Не удалось ответить на callback: {e}")


def build(bot: Bot):
    messenger = TelegramMessenger(bot)
    bot_service = BotService(messenger)
    message_handler = MessageHandler(bot_service)
    notifier = RequestNotifier(bot_service)

    @dp.message(CommandStart())
    async def on_start(message: Message):
        await message_handler.handle_start(message.chat.id, message.from_user.id)

    @dp.message(Command("menu"))
    async def on_menu(message: Message):
        await message_handler.handle_text(message.chat.id, message.from_user.id, "/menu")

    @dp.message(F.photo)
    async def on_photo(message: Message):
        # Картинку передаём в AI как data URL, чтобы не светить токен бота в ссылке на файл
        photo = await bot.download(message.photo[-1])
        image_url = "data:image/jpeg;base64," + base64.b64encode(photo.getvalue()).decode()
        await message_handler.handle_text(message.chat.id, message.from_user.id, message.caption or "", image_url)

    @dp.message(F.text)
    async def on_text(message: Message):
        logger.info(f"Сообщение от {message.from_user.full_name} ({message.from_user.id}): '{message.text}'")
        await message_handler.handle_text(message.chat.id, message.from_user.id, message.text)

    @dp.callback_query()
    async def on_callback(query: CallbackQuery):
        asyncio.create_task(answer_quietly(query))
        payload = messenger.payloads.decode(query.data or "")
        await handle_callback(bot_service, query.message.chat.id, query.from_user.id, payload)

    return notifier


async def main():
    if not TELEGRAM_BOT_TOKEN:
        raise SystemExit("Не задан TELEGRAM_BOT_TOKEN")

    if PROXY_URL:
        logger.info("Telegram API через прокси из PROXY_URL")
        session = AiohttpSession(proxy=PROXY_URL, timeout=REQUEST_TIMEOUT)
    else:
        session = AiohttpSession(timeout=REQUEST_TIMEOUT)
    bot = Bot(TELEGRAM_BOT_TOKEN, session=session)
    notifier = build(bot)
    await start_webhook_server(notifier, BOT_WEBHOOK_SECRET, WEBHOOK_PORT)

    institutions = await StudGramAPIService("telegram").get_institutions()
    if institutions:
        logger.info(f"✅ Подключение к API успешно. Доступно {len(institutions)} учебных заведений")
    else:
        logger.warning("⚠️ Не удалось подключиться к API StudGram")

    try:
        await bot.set_my_commands([
            BotCommand(command="start", description="Начать / регистрация"),
            BotCommand(command="menu", description="Главное меню"),
        ])
    except Exception as e:
        logger.warning(f"Не удалось установить меню команд: {e}")
    logger.info("🤖 StudGram Bot (Telegram) запущен и готов к работе!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
