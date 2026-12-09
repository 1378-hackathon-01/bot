import os
import sys
from dotenv import load_dotenv

# Настраиваем кодировку для Windows
if sys.platform == "win32":
    os.system('chcp 65001 > nul')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL") or "http://localhost:5222/api"

API_TOKEN = os.getenv("API_TOKEN")
MAX_BOT_TOKEN = os.getenv("MAX_BOT_TOKEN")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
# прокси до api.telegram.org, если он недоступен напрямую: socks5://host:port или http://host:port
PROXY_URL = os.getenv("PROXY_URL")

# HTTP-сервер для уведомлений от backend (одобрение/отклонение заявки)
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT") or 8081)
# секрет в заголовке X-StudGram-Secret; по умолчанию backend использует API-токен инициализации
BOT_WEBHOOK_SECRET = os.getenv("BOT_WEBHOOK_SECRET") or API_TOKEN
OPENROUTER_TOKEN = os.getenv("OPENROUTER_TOKEN")

# Временное хранилище (в продакшене заменить на БД)
users_db = {}
pending_registrations = {}
active_chats = {}