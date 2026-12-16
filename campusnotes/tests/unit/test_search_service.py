"""Unit tests - Component 4: search service (search_materials, FR-15, FR-16)."""
from app.services import search_materials
from tests.conftest import make_course, make_material, make_user


def setup_data():
    user = make_user()
    calc = make_course("MAT1071", "Calculus I")
    stat = make_course("MAT2061", "Olasılık ve İstatistik")
    make_material(calc, user, "Week 1 limits notes")
    make_material(calc, user, "Midterm 2025")
    make_material(stat, user, "İstatistik final 2025")
    return calc, stat


def titles(results):
    return sorted(m.title for m in results)


def test_search_finds_by_title_in_any_letter_case(app):
    setup_data()
    assert titles(search_materials("LIMITS")) == ["Week 1 limits notes"]
    assert titles(search_materials("midterm")) == ["Midterm 2025"]


def test_search_finds_by_course_name(app):
    setup_data()
    assert titles(search_materials("calculus")) == ["Midterm 2025", "Week 1 limits notes"]


def test_search_with_no_match_returns_empty_list(app):
    setup_data()
    assert search_materials("physics") == []


def test_empty_search_returns_empty_list(app):
    setup_data()
    assert search_materials("") == []
    assert search_materials("   ") == []


def test_search_works_with_turkish_capital_letters(app):
    # Our course names are Turkish: "istatistik" must find "İstatistik",
    # and "OLASILIK" must find "Olasılık" (US-13: "in any letter case")
    setup_data()
    assert titles(search_materials("istatistik")) == ["İstatistik final 2025"]
    assert titles(search_materials("OLASILIK")) == ["İstatistik final 2025"]
