"""HTTP-сервер бота для событий от backend: POST /notify"""
import asyncio
import hmac
import logging
from typing import Optional

from aiohttp import web

from services.request_notifications import RequestNotifier

logger = logging.getLogger(__name__)

SECRET_HEADER = "X-StudGram-Secret"


def create_app(notifier: RequestNotifier, secret: Optional[str]) -> web.Application:
    tasks = set()

    async def notify(request: web.Request) -> web.Response:
        if secret and not hmac.compare_digest(request.headers.get(SECRET_HEADER, ""), secret):
            return web.json_response({"error": "unauthorized"}, status=401)
        try:
            event = await request.json()
        except ValueError:
            return web.json_response({"error": "invalid json"}, status=400)
        if not isinstance(event, dict):
            return web.json_response({"error": "invalid payload"}, status=400)

        if notifier.recipient(event) is None:
            return web.json_response({"accepted": False})

        if event.get("event") == "AssignmentReminder":
            # Подтверждаем напоминание после отправки, чтобы backend мог повторить его при ошибке.
            await notifier.handle(event)
            return web.json_response({"accepted": True})

        # отвечаем сразу, а сообщение отправляем в фоне: до Telegram можем идти через медленный прокси
        task = asyncio.create_task(_handle(notifier, event))
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return web.json_response({"accepted": True}, status=202)

    app = web.Application()
    app.router.add_post("/notify", notify)
    return app


async def _handle(notifier: RequestNotifier, event: dict):
    try:
        await notifier.handle(event)
    except Exception:
        logger.exception("Не удалось отправить уведомление о заявке")


async def start_webhook_server(notifier: RequestNotifier, secret: Optional[str], port: int) -> web.AppRunner:
    runner = web.AppRunner(create_app(notifier, secret))
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    logger.info(f"🔔 Вебхук уведомлений слушает :{port}/notify")
    return runner
