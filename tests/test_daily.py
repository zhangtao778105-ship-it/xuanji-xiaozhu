"""每日运势回归检查。基准为页面改版前的 7ea7f9b。"""
import unittest
from collections import Counter
from datetime import date, datetime, timedelta
from unittest.mock import patch

import daily
from app import app
from utils import xuanji_date


class DailyTests(unittest.TestCase):
    def test_level_groups(self):
        daily._load()
        counts = Counter(daily._judge_level(gua["name_cn"])
                         for _, gua in daily._HEX_BY_ID.values())
        self.assertEqual(counts, {"上吉": 8, "上": 12, "中上": 16,
                                  "平": 14, "下": 8, "凶": 6})

    def test_2026_calendar(self):
        # 日期对应固定的卦象。年内各等级天数不等于按比例分配。
        counts = Counter()
        for offset in range(365):
            day = date(2026, 1, 1) + timedelta(days=offset)
            result = daily.daily_fortune(day)
            counts[result["level"]] += 1
            for key in ("yi", "ji", "direction"):
                self.assertTrue(result[key], (day, key))
            self.assertTrue(result["direction"]["primary"], day)
            self.assertTrue(result["direction"]["seat"], day)
        self.assertEqual(counts, {"上吉": 35, "上": 62, "中上": 97,
                                  "平": 77, "下": 47, "凶": 47})

    def test_daily_page(self):
        with patch("daily._today", return_value=date(2026, 12, 26)):
            html = app.test_client().get("/daily").get_data(as_text=True)
        for text in ("今日宜忌", 'data-todo="联系旧友"', "夜归独行",
                     "今日吉方", "东北", "办公桌宜朝向北方"):
            self.assertIn(text, html)

    def test_beijing_date_boundary(self):
        self.assertEqual(xuanji_date(datetime(2026, 12, 31, 22, 59)), date(2026, 12, 31))
        self.assertEqual(xuanji_date(datetime(2026, 12, 31, 23, 0)), date(2027, 1, 1))
