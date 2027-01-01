import pytest

from app.db.models import academic_term
from app.db.models.academic_term import AcademicTermSettings
from app.db.schemas.academic_term import TermSettingsRead


@pytest.fixture
def set_year(monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    def _set(year: int) -> None:
        monkeypatch.setattr(academic_term, "calendar_year", lambda: year)

    return _set


def test_the_year_rolls_over_when_it_was_saved_as_the_calendar_year(set_year) -> None:  # type: ignore[no-untyped-def]
    set_year(2026)
    settings = AcademicTermSettings(labels=["Term 1"], current_label="Term 1")
    settings.set_current_year(2026)
    set_year(2027)
    assert settings.current_year == 2027
    assert TermSettingsRead.model_validate(settings).currentYear == 2027


def test_a_different_year_is_kept_until_it_is_set_back(set_year) -> None:  # type: ignore[no-untyped-def]
    set_year(2027)
    settings = AcademicTermSettings(labels=[])
    settings.set_current_year(2026)
    assert settings.current_year == 2026
    settings.set_current_year(2027)
    set_year(2028)
    assert settings.current_year == 2028
