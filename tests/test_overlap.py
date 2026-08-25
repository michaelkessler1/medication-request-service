from datetime import date

from app.services.medication_requests import dates_overlap


def test_closed_ranges_overlap_on_same_day() -> None:
    assert dates_overlap(date(2026, 1, 1), date(2026, 1, 10), date(2026, 1, 10), date(2026, 1, 20))


def test_adjacent_ranges_do_not_overlap() -> None:
    assert not dates_overlap(
        date(2026, 1, 1), date(2026, 1, 10), date(2026, 1, 11), date(2026, 1, 20)
    )


def test_open_ended_range_overlaps_future_start() -> None:
    assert dates_overlap(date(2026, 1, 1), None, date(2026, 6, 1), date(2026, 6, 30))


def test_disjoint_closed_ranges() -> None:
    assert not dates_overlap(
        date(2026, 1, 1), date(2026, 1, 5), date(2026, 2, 1), date(2026, 2, 5)
    )
