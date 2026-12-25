"""A workbook with a table on more than one sheet: one per month, or one per account."""

import io

import openpyxl
import pytest

from ekstre import StatementError, read, read_all
from ekstre.cli import main


@pytest.fixture
def three_months() -> bytes:
    book = openpyxl.Workbook()
    book.active.append(["Kapak sayfası"])
    for month in (1, 2, 3):
        sheet = book.create_sheet(f"Ay {month}")
        sheet.append(["Tarih", "Açıklama", "Tutar"])
        for day in range(1, month + 1):
            sheet.append([f"0{day}.0{month}.2026", "EFT GELEN", "5,00"])
    book.create_sheet("Boş").append(["Tarih", "Açıklama", "Tutar"])
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_the_other_sheets_are_reported(three_months):
    statement = read(three_months)
    assert (statement.sheet, len(statement)) == (2, 1)
    assert statement.unread_sheets == [3, 4]


def test_every_sheet_can_be_read(three_months):
    assert [(s.sheet, len(s)) for s in read_all(three_months)] == [(2, 1), (3, 2), (4, 3), (5, 0)]
    assert len(read(three_months, sheet=4)) == 3
    assert read(three_months, sheet=4).unread_sheets == []
    with pytest.raises(StatementError, match="Sheet 1 has no transaction table.*2, 3, 4, 5"):
        read(three_months, sheet=1)


def test_the_command_warns_and_takes_a_sheet(three_months, tmp_path, capsys):
    path = tmp_path / "months.xlsx"
    path.write_bytes(three_months)

    assert main([str(path)]) == 0
    captured = capsys.readouterr()
    assert captured.out.count("EFT GELEN") == 1
    assert "only sheet 2 was read, there are transactions on sheet 3, 4 too" in captured.err

    assert main([str(path), "--sheet", "4"]) == 0
    captured = capsys.readouterr()
    assert captured.out.count("EFT GELEN") == 3
    assert captured.err == ""

    assert main([str(path), "--sheet", "9"]) == 1
