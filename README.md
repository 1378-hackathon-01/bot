# StudGram bot

Бот StudGram для мессенджеров MAX и Telegram. Логика общая, мессенджер-специфичен только тонкий адаптер.

```
StudGram_bot/
├── services/, handlers/, templates/, models/   — общая логика бота (не знает о мессенджере)
├── messengers/base.py                          — Button / Keyboard / протокол Messenger
├── messengers/max/                             — интеграция с MAX (maxapi)
└── messengers/telegram/                        — интеграция с Telegram (aiogram 3)
```

`BotService` отправляет сообщения через объект `Messenger` (`send_message(chat_id, text, attachments=[Keyboard])`),
а адаптер переводит клавиатуру в формат мессенджера. Студент в backend ищется/создаётся по
`students/{platform}/{id}` и полю `maxId` / `telegramId`.

## Запуск

```bash
cd StudGram_bot
pip install -r requirements.txt
cp .env.example .env    # API_TOKEN, MAX_BOT_TOKEN, TELEGRAM_BOT_TOKEN, OPENROUTER_TOKEN, API_BASE_URL

python -m messengers.max        # бот в MAX (без MAX_BOT_TOKEN — сразу завершается)
python -m messengers.telegram   # бот в Telegram
```

В Docker это два контейнера из одного образа: `bot-max` и `bot-telegram` (см. корневой `docker-compose.yml`).

## Тесты

```bash
cd StudGram_bot && pip install -r requirements-dev.txt && pytest
```
