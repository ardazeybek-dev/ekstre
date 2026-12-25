"""The bank's balance column is used to check what was read."""

from datetime import date
from decimal import Decimal

import openpyxl
import pytest

from ekstre import read
from ekstre.cli import main

HEADER = "Tarih;Açıklama;Tutar;Bakiye\n"
ROWS = [
    "01.12.2026;FAST GELEN;100,00;1.100,00",
    "02.12.2026;POS ÖRNEK MARKET;(75,50) TL;1.024,50",
    "03.12.2026;EFT GİDEN;₺-24,50;1.000,00",
]


def _file(rows):
    return (HEADER + "\n".join(rows)).encode()


@pytest.mark.parametrize("rows", [ROWS, ROWS[::-1]], ids=["oldest first", "newest first"])
def test_agrees_in_either_order(rows):
    assert read(_file(rows)).balance_breaks() == []


@pytest.mark.parametrize("step", [1, -1])
def test_wrong_sign_is_found(step):
    rows = [ROWS[0], ROWS[1].replace("(75,50) TL", "75,50"), ROWS[2]][::step]
    assert [t.description for t in read(_file(rows)).balance_breaks()] == ["POS ÖRNEK MARKET"]


def test_missing_row_is_found():
    assert len(read(_file([ROWS[0], ROWS[2]])).balance_breaks()) == 1


def test_opening_balance_checks_the_first_row():
    rows = ["01.12.2026;DEVİR;;900,00", *ROWS]
    statement = read(_file(rows))
    assert statement.opening_balance == Decimal("900.00")
    assert [t.amount for t in statement.balance_breaks()] == [Decimal("100.00")]


def test_no_balance_column():
    assert read("Tarih;Açıklama;Tutar\n01.12.2026;FAST;5,00".encode()).balance_breaks() == []


def test_unreadable_date_is_reported_not_lost(tmp_path, capsys):
    data = _file([*ROWS, "32.12.2026;ATM;-5,00;995,00", "Toplam;;0,00;", ";;12,00;"])
    statement = read(data)
    assert len(statement) == 3
    assert statement.skipped_rows == [5]
    path = tmp_path / "x.csv"
    path.write_bytes(data)
    assert main([str(path)]) == 0
    assert "rows left out: 5" in capsys.readouterr().err


def test_cli_warns_about_the_balance(tmp_path, capsys):
    path = tmp_path / "x.csv"
    path.write_bytes(_file([ROWS[0], ROWS[2]]))
    assert main([str(path)]) == 0
    assert "does not agree with the amount at row 3" in capsys.readouterr().err
    path.write_bytes(_file(ROWS))
    main([str(path)])
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("encoding", ["utf-16", "cp1254", "utf-8-sig"])
def test_encodings(encoding):
    data = (HEADER + "\n".join(ROWS)).replace("₺", "").encode(encoding)
    assert len(read(data)) == 3


def test_excel_rounding_noise_is_not_a_break(tmp_path):
    book = openpyxl.Workbook()
    book.active.append(["Tarih", "Açıklama", "Tutar", "Bakiye"])
    balance = 1000.1
    for day, amount in enumerate([-75.7, 250.35, -19.9] * 4, 1):
        balance += amount  # what a formula leaves in the cell: 1079.1499999999999
        book.active.append([date(2026, 12, day), "POS MARKET", amount, balance])
    path = tmp_path / "noise.xlsx"
    book.save(path)

    statement = read(path)
    assert len(statement) == 12
    assert statement.balance_breaks() == []
    assert all(t.balance == round(t.balance, 2) for t in statement)
