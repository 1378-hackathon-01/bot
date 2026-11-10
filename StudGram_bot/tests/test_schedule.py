import asyncio
from datetime import datetime
from unittest.mock import AsyncMock

from services.studgram_api import StudGramAPIService, lesson_to_view
from templates.messages import MessageTemplates

API_LESSON = {
    "id": "0150a2f3-92a8-4951-a795-7a5c3b7ea84d",
    "subjectTitle": "Технологии разработки ПО",
    "subjectAbbreviation": "ТРПО",
    "dayOfWeek": 1,
    "startTime": "09:50:00",
    "endTime": "11:20:00",
    "weekParity": "Every",
    "room": "5-427",
    "teacher": "Иванов И.И.",
}


def test_lesson_to_view_maps_api_fields():
    view = lesson_to_view(API_LESSON)

    assert view == {
        "subject": "Технологии разработки ПО",
        "teacher": "Иванов И.И.",
        "time": "09:50-11:20",
        "room": "5-427",
        "online_link": "",
    }


def test_lesson_to_view_handles_missing_optional_fields():
    view = lesson_to_view({"subjectAbbreviation": "БД", "startTime": "13:00:00", "endTime": "14:30:00"})

    assert view["subject"] == "БД"
    assert view["teacher"] == ""
    assert view["room"] == ""
    assert view["time"] == "13:00-14:30"


def test_get_schedule_requests_student_schedule_for_date():
    service = StudGramAPIService()
    service.client.request = AsyncMock(return_value=[API_LESSON])

    schedule = asyncio.run(service.get_schedule("student-1", datetime(2025, 11, 3)))

    service.client.request.assert_awaited_once_with("GET", "students/student-1/schedule?date=2025-11-03")
    assert [lesson["time"] for lesson in schedule] == ["09:50-11:20"]


def test_get_schedule_returns_empty_list_on_api_error():
    service = StudGramAPIService()
    service.client.request = AsyncMock(return_value=None)

    assert asyncio.run(service.get_schedule("student-1", datetime(2025, 11, 3))) == []


def test_schedule_template_skips_empty_teacher_and_room():
    text = MessageTemplates.get_schedule(
        [lesson_to_view({"subjectTitle": "Базы данных", "startTime": "13:00:00", "endTime": "14:30:00"})],
        datetime(2025, 11, 3),
    )

    assert "Базы данных" in text
    assert "13:00-14:30" in text
    assert "Преподаватель" not in text
    assert "Аудитория" not in text


def test_schedule_template_for_free_day():
    text = MessageTemplates.get_schedule([], datetime(2025, 11, 4))

    assert "04.11.2025 (Вторник)" in text
    assert "Пар нет" in text
