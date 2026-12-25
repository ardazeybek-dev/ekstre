from datetime import date, datetime
from decimal import Decimal

import pytest

from ekstre import fold, parse_amount, parse_date


@pytest.mark.parametrize(
    ("raw", "folded"),
    [
        ("AÇIKLAMA", "aciklama"),
        ("İŞLEM TUTARI", "islem tutari"),
        ("İşlem  Tarihi", "islem tarihi"),
        ("Valör", "valor"),
        ("BORÇ", "borc"),
        (None, ""),
    ],
)
def test_fold(raw, folded):
    assert fold(raw) == folded


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("-22.936,29", "-22936.29"),
        ("1.250,00 TL", "1250.00"),
        ("1.250,00-", "-1250.00"),
        ("(75,50)", "-75.50"),
        ("+300", "300"),
        ("₺ 12,5", "12.5"),
        ("1,234,567.89", "1234567.89"),
        ("1.234.567", "1234567"),
        ("12.500", "12500"),
        ("12.5", "12.5"),
        ("1\xa0250,00", "1250.00"),
        (45000.0, "45000.0"),
        (0.1, "0.1"),
        (7, "7"),
    ],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", [None, "", "TL", "Toplam", True, "-"])
def test_parse_amount_none(raw):
    assert parse_amount(raw) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("03.11.2026", date(2026, 11, 3)),
        ("3/11/2026", date(2026, 11, 3)),
        ("03-11-26", date(2026, 11, 3)),
        ("2026-11-03", date(2026, 11, 3)),
        ("03.11.2026 14:32", date(2026, 11, 3)),
        ("03.11.2026 14:32:05", date(2026, 11, 3)),
        (datetime(2026, 11, 3, 9, 0), date(2026, 11, 3)),
        (date(2026, 11, 3), date(2026, 11, 3)),
    ],
)
def test_parse_date(raw, expected):
    assert parse_date(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "Toplam", "31.02.2026", "Borç: 2.312,40", 45000])
def test_parse_date_none(raw):
    assert parse_date(raw) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("₺-75,50", "-75.50"),
        ("TL -75,50", "-75.50"),
        ("-₺75,50", "-75.50"),
        ("(75,50) TL", "-75.50"),
        ("75,50- TL", "-75.50"),
        ("\u221275,50", "-75.50"),
        ("\u201375,50", "-75.50"),
        ("75,50 (B)", "-75.50"),
        ("75,50 TL B", "-75.50"),
        ("75,50 (A)", "75.50"),
        ("75,50 A", "75.50"),
        ("+75,50 TL", "75.50"),
        ("₺75,50", "75.50"),
        ("75,50 USD", "75.50"),
        ("75,50 ALTIN B", "75.50"),
    ],
)
def test_sign_next_to_the_currency_or_flag(raw, expected):
    assert parse_amount(raw) == Decimal(expected)


@pytest.mark.parametrize(
    "raw",
    [
        "25 Aralık 2026",
        "25 ARALIK 2026 14:30",
        "25-Ara-2026",
        "25.12.2026 - 14:30",
        "2026-12-25T14:30:05.123",
        "2026-12-25T14:30:05",
    ],
)
def test_other_date_layouts(raw):
    assert parse_date(raw) == date(2026, 12, 25)


@pytest.mark.parametrize("raw", ["25 Foo 2026", "Toplam 3 2026", "31 Şubat 2026", "Mayıs 2026"])
def test_not_dates(raw):
    assert parse_date(raw) is None


def test_every_month_name():
    names = [
        "Ocak",
        "Şubat",
        "Mart",
        "Nisan",
        "Mayıs",
        "Haziran",
        "Temmuz",
        "Ağustos",
        "Eylül",
        "Ekim",
        "Kasım",
        "Aralık",
    ]
    for month, name in enumerate(names, 1):
        assert parse_date(f"3 {name} 2026") == date(2026, month, 3)
        assert parse_date(f"3-{name[:3].upper()}-2026") == date(2026, month, 3)


@pytest.mark.parametrize(
    "raw, expected",
    [
        (0.1 + 0.2, "0.3"),
        (1079.1499999999999, "1079.15"),
        (-0.07, "-0.07"),
        (123456789012.35, "123456789012.35"),
        ("1,250,000", "1250000"),
        ("1.250.000", "1250000"),
    ],
)
def test_numeric_cells_and_repeated_separators(raw, expected):
    assert parse_amount(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", [float("nan"), float("inf")])
def test_a_float_that_is_no_number(raw):
    assert parse_amount(raw) is None
