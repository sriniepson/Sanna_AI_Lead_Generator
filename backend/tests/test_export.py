import io

from openpyxl import load_workbook

from app.services.exporter import COLUMNS, to_csv, to_xlsx
from tests.test_scoring import mk


def test_exports_preserve_fields():
    l = mk(source_url="https://osm/x", score=80, priority_band="Hot")
    assert b"Acme Clinic" in to_csv([l]) and b"https://osm/x" in to_csv([l])
    ws = load_workbook(io.BytesIO(to_xlsx([l]))).active
    assert [c.value for c in ws[1]] == COLUMNS and ws.cell(2, 2).value == "Acme Clinic"
