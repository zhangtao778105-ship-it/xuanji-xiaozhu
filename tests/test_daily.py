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

    def check_terms(self, yi, ji):
        terms = yi.split("、") + ji.split("、")
        self.assertEqual(len(yi.split("、")), 3)
        self.assertEqual(len(ji.split("、")), 3)
        self.assertEqual(len(set(terms)), 6)
        self.assertTrue(all(len(term) == 2 for term in terms))
        self.assertTrue({"出门", "购物"}.issubset(terms))
        self.assertTrue({"婚嫁", "嫁娶", "结婚", "搬家", "入宅", "订婚"}.isdisjoint(terms))

    def test_all_variants_and_special_days(self):
        daily._load()
        for group in daily._DAILY_FORTUNES:
            for v in group["variants"]:
                self.check_terms(v["yi"], v["ji"])
        for level in ("上吉", "上", "中上", "平", "下", "凶"):
            self.check_terms(*daily._default_yi_ji(level)[:2])
        for day in (date(2026, 7, 12), date(2026, 8, 6), date(2026, 8, 8), date(2026, 11, 6)):
            f = daily.daily_fortune(day)
            self.check_terms(f["yi"], f["ji"])

    def test_daily_page(self):
        with patch("daily._today", return_value=date(2026, 12, 26)):
            html = app.test_client().get("/daily").get_data(as_text=True)
        for text in ("今日宜忌", 'data-todo="聊天"', "购物",
                     "今日吉方", "东北", "办公桌宜朝向北方"):
            self.assertIn(text, html)

    def test_beijing_date_boundary(self):
        self.assertEqual(xuanji_date(datetime(2026, 12, 31, 22, 59)), date(2026, 12, 31))
        self.assertEqual(xuanji_date(datetime(2026, 12, 31, 23, 0)), date(2027, 1, 1))
