import hashlib
from typing import Dict

# Telegram ограничивает callback_data 64 байтами
CALLBACK_DATA_LIMIT = 64
_PREFIX = "p:"


class CallbackPayloads:
    """Подменяет длинные payload'ы кнопок (напр. university_<id>_<полное название вуза>)
    короткими ключами и восстанавливает исходный payload при нажатии"""

    def __init__(self):
        self._payloads: Dict[str, str] = {}

    def encode(self, payload: str) -> str:
        if len(payload.encode("utf-8")) <= CALLBACK_DATA_LIMIT and not payload.startswith(_PREFIX):
            return payload
        key = _PREFIX + hashlib.sha1(payload.encode("utf-8")).hexdigest()[:20]
        self._payloads[key] = payload
        return key

    def decode(self, data: str) -> str:
        return self._payloads.get(data, data)
