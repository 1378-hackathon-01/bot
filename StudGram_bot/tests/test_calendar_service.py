from datetime import datetime

from services.calendar_service import CalendarService


def test_weekdays_are_study_days():
    assert CalendarService.is_study_day(datetime(2025, 11, 3))   # пн
    assert CalendarService.is_study_day(datetime(2025, 11, 7))   # пт
    assert not CalendarService.is_study_day(datetime(2025, 11, 8))   # сб
    assert not CalendarService.is_study_day(datetime(2025, 11, 9))   # вс


def test_parse_date_accepts_russian_format():
    assert CalendarService.parse_date("03.11.2025") == datetime(2025, 11, 3)


def test_parse_date_rejects_invalid_input():
    assert CalendarService.parse_date("2025-11-03") is None
    assert CalendarService.parse_date("31.02.2025") is None


def test_month_calendar_has_all_days():
    days = CalendarService.get_month_calendar(2025, 11)

    assert len(days) == 30
    assert [d["day"] for d in days[:2]] == [1, 2]
    assert days[0]["is_study"] is False  # 1 ноября 2025 — суббота
