# Один образ для обоих мессенджеров, точка входа выбирается командой контейнера:
#   python -m messengers.max       — бот в MAX (по умолчанию)
#   python -m messengers.telegram  — бот в Telegram
FROM python:3.13-slim

WORKDIR /app

COPY StudGram_bot/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY StudGram_bot/ .

ENV PYTHONUNBUFFERED=1
ENV PYTHONIOENCODING=utf-8

CMD ["python", "-m", "messengers.max"]
