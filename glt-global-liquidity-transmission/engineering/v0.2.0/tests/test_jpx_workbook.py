"""JPX foreign-flow regression: subgroup totals must be combined, never imputed."""

import sys
import unittest
from datetime import date
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fund_flows import jpx_workbook

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

START, END = date(2026, 11, 16), date(2026, 11, 20)


@unittest.skipUnless(Workbook, "openpyxl installed before live JPX collection")
class JpxWorkbookTest(unittest.TestCase):
    def workbook(self, institutions, individuals, label="個人 Individuals"):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Stocks by Investor"
        sheet.merge_cells("T4:AA4")
        sheet.merge_cells("T5:W5")
        sheet.merge_cells("X5:AA5")
        sheet["T4"], sheet["T5"], sheet["X5"] = "Foreigners", "法人 Institutions", label
        sheet["C7"] = "1,000 yen"
        for i in (20, 24):
            for j, title in enumerate(("Sales", "Purchases", "Balance", "Total")):
                sheet.cell(7, i + j, title)
        sheet["B14"] = "二市場\nTokyo & Nagoya Markets"
        sheet["C15"] = "金額 Value"
        for i, values in ((20, institutions), (24, individuals)):
            for j, value in enumerate(values):
                sheet.cell(15, i + j, value)
        buffer = BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    def test_reconciles_nov16_to_20_cash_value(self):
        raw = self.workbook(
            (30_814_944_424, 29_891_885_746, -923_058_678, 60_706_830_170),
            (77_480_738, 81_695_686, 4_214_948, 159_176_424),
        )
        result = jpx_workbook(raw, START, END)
        self.assertEqual(result["value"], -918_843_730_000)
        self.assertEqual(result["purchases"] - result["sales"], result["value"])
        self.assertEqual(result["foreign_investor_breakdown_jpy"]["individuals"]["net"], 4_214_948_000)
        self.assertIsNone(result["published_at"])

    def test_missing_subgroup_does_not_publish_partial_total(self):
        raw = self.workbook((9, 3, -6, 12), ("—", "—", "—", "—"))
        result = jpx_workbook(raw, START, END)
        self.assertEqual(result["status"], "missing")
        self.assertIsNone(result["value"])
        self.assertIsNone(result["foreign_investor_breakdown_jpy"]["individuals"])

    def test_explicit_zero_can_publish(self):
        raw = self.workbook((0, 0, 0, 0), (2, 2, 0, 4))
        self.assertEqual(jpx_workbook(raw, START, END)["value"], 0)

    def test_changed_labels_and_inconsistent_subgroup_fail_closed(self):
        for raw in (self.workbook((9, 3, -6, 12), (0, 0, 0, 0), "changed"),
                    self.workbook((9, 3, -7, 12), (0, 0, 0, 0)),
                    self.workbook((9, 3, -6, 11), (0, 0, 0, 0))):
            with self.subTest(raw_size=len(raw)), self.assertRaises(ValueError):
                jpx_workbook(raw, START, END)
