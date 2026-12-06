import pytest
from maison.domain import (
    DomainError,
    money,
    iso_date,
    identifier,
    email,
    transition,
    text,
)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("0.01", 1),
        ("1250", 125000),
        ("123.45", 12345),
        ("1000000", 100000000),
        ("1.10", 110),
    ],
)
def test_money_preserves_exact_minor(value, expected):
    assert money(value) == expected


@pytest.mark.parametrize(
    "value", [0, -1, "1.001", "NaN", "Infinity", "1000000.01", None, True, {}, "word"]
)
def test_invalid_money(value):
    with pytest.raises(DomainError):
        money(value)


@pytest.mark.parametrize(
    "value", ["2026-02-29", "2026-13-01", "06-12-2026", "2026-1-01", None, 123]
)
def test_invalid_dates(value):
    with pytest.raises(DomainError):
        iso_date(value)


def test_leap_date():
    assert iso_date("2028-02-29") == "2028-02-29"


@pytest.mark.parametrize("value", [True, 0, -1, "1", 1.5, None])
def test_bad_identifiers(value):
    with pytest.raises(DomainError):
        identifier(value)


@pytest.mark.parametrize("value", ["broken", "a@b", "a b@c.test", ""])
def test_bad_email(value):
    with pytest.raises(DomainError):
        email(value)


def test_email_normalizes_case():
    assert email("  CAMILLE@example.test  ") == "camille@example.test"


@pytest.mark.parametrize("value", ["", None, " " * 10, "x" * 201])
def test_text_limits(value):
    with pytest.raises(DomainError):
        text(value, "Name")


def test_transition_requires_resolution():
    with pytest.raises(DomainError):
        transition("in_progress", "resolved", "")
    assert transition("in_progress", "resolved", " Replaced tap ") == "Replaced tap"


def test_transition_cannot_skip_work():
    with pytest.raises(DomainError):
        transition("open", "resolved", "Done")
    assert transition("resolved", "open", None) == ""
