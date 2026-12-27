"""农历公历对照和八字命盘显示回归测试。"""
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from app import app
from utils import solar_to_lunar


class LunarTests(unittest.TestCase):
    def test_new_year_and_calendar_limits(self):
        cases = {
            "1900-01-01": (1899, 12, 1, False),
            "1900-01-30": (1899, 12, 30, False),
            "1900-01-31": (1900, 1, 1, False),
            "1901-01-01": (1900, 11, 11, False),
            "2000-02-04": (1999, 12, 29, False),
            "2000-02-05": (2000, 1, 1, False),
            "2027-02-05": (2026, 12, 29, False),
            "2027-02-06": (2027, 1, 1, False),
            "2051-02-11": (2051, 1, 1, False),
            "2100-12-31": (2100, 12, 1, False),
        }
        for solar, lunar in cases.items():
            with self.subTest(solar=solar):
                self.assertEqual(solar_to_lunar(date.fromisoformat(solar)), lunar)

    def test_leap_month_boundaries(self):
        cases = {
            "1900-09-24": (1900, 8, 1, True),
            "2017-08-21": (2017, 6, 30, True),
            "2017-08-22": (2017, 7, 1, False),
            "2025-07-24": (2025, 6, 30, False),
            "2025-07-25": (2025, 6, 1, True),
            "2025-08-22": (2025, 6, 29, True),
            "2025-08-23": (2025, 7, 1, False),
            "2033-12-22": (2033, 11, 1, True),
        }
        for solar, lunar in cases.items():
            with self.subTest(solar=solar):
                self.assertEqual(solar_to_lunar(date.fromisoformat(solar)), lunar)

    def test_all_day_transitions(self):
        current = date(1900, 1, 1)
        prev = solar_to_lunar(current)
        while current < date(2100, 12, 31):
            current += timedelta(days=1)
            year, month, day, leap = prev
            result = solar_to_lunar(current)
            if result[2] != 1:
                self.assertEqual(result, (year, month, day + 1, leap), current)
            elif result[3]:
                self.assertIn(day, (29, 30), current)
                self.assertFalse(leap, current)
                self.assertEqual(result, (year, month, 1, True), current)
            else:
                self.assertIn(day, (29, 30), current)
                self.assertEqual(result, (year + month // 12, month % 12 + 1, 1, False), current)
            prev = result

    @patch.dict("os.environ", {"AI_API_ENABLED": "false"})
    def test_bazi_result_page(self):
        client = app.test_client()
        for solar, lunar in [("2000-02-05", "2000年正月初一"),
                             ("2027-02-06", "2027年正月初一"),
                             ("2025-07-25", "2025年闰六月初一")]:
            with self.subTest(solar=solar):
                year, month, day = solar.split("-")
                response = client.post("/bazi/result", data=dict(year=year, month=month, day=day))
                self.assertIn("农历" + lunar, response.get_data(as_text=True))

    def test_out_of_range_does_not_display_solar_as_lunar(self):
        for d in (date(1899, 12, 31), date(2101, 1, 1)):
            with self.assertRaises(ValueError):
                solar_to_lunar(d)
            page = app.test_client().post("/bazi/result", data=dict(year=d.year, month=d.month, day=d.day))
            self.assertNotIn("命盘已排", page.get_data(as_text=True))
            self.assertIn("1900", page.get_data(as_text=True))
