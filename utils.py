# -*- coding: utf-8 -*-
"""通用工具模块 — 编码、农历转换等"""

import sys
import io
import json
import os
from bisect import bisect_right
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from config import TIMEZONE

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')


def xuanji_date(now=None):
    """返回统一的玄机日期：北京时间 23:00 后按子时规则算次日。"""
    try:
        tz = ZoneInfo(TIMEZONE)
    except Exception:
        tz = ZoneInfo("Asia/Shanghai")

    if now is None:
        now = datetime.now(tz)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    else:
        now = now.astimezone(tz)

    if now.hour >= 23:
        return (now + timedelta(days=1)).date()
    return now.date()


def fix_encoding():
    """修复 Windows 终端 UTF-8 编码"""
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def load_json(filename):
    """从 data/ 目录加载 JSON 文件"""
    path = os.path.join(DATA_DIR, filename)
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


TIANGAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DIZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
SHENGXIAO = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]
JIEQI_APPROX = [
    ("立春", 2, 4), ("惊蛰", 3, 6), ("清明", 4, 5),
    ("立夏", 5, 6), ("芒种", 6, 6), ("小暑", 7, 7),
    ("立秋", 8, 8), ("白露", 9, 8), ("寒露", 10, 8),
    ("立冬", 11, 7), ("大雪", 12, 7), ("小寒", 1, 6),
]


# 月初资料来自香港天文台年历及 1900 年补表，见 tools/lunar_calendar.py。
@lru_cache(maxsize=1)
def _lunar_months():
    rows = load_json("lunar_months.json")
    dates = tuple(date.fromisoformat(row[0]).toordinal() for row in rows)
    return dates, rows


def solar_to_lunar(d):
    """将公历日期转换为 (农历年, 月, 日, 是否闰月)，支持 1900—2100 年。"""
    if not 1900 <= d.year <= 2100:
        raise ValueError(f"日期 {d} 超出支持范围（1900—2100 年）")

    starts, months = _lunar_months()
    ordinal = d.toordinal()
    # 找到不晚于生日的最后一个初一。正月和闰月均直接使用表中标记。
    index = bisect_right(starts, ordinal) - 1
    _, year, month, leap = months[index]
    day = ordinal - starts[index] + 1
    if index < 0 or not 1 <= day <= 30:
        raise ValueError(f"农历月初数据未覆盖 {d}")
    return year, month, day, leap


def get_lunar_month_ganzhi(year_gz_idx, month_num):
    """五虎遁年起月法：由年干和农历月份数求月干支索引"""
    # 年干索引
    year_gan_idx = year_gz_idx % 10
    # 子月（大雪后）开始，寅月为第1个月
    # 五虎遁：甲己之年丙作首，乙庚之年戊为头...
    month_gan_offset = [2, 4, 6, 8, 0]  # 甲己→丙寅, 乙庚→戊寅, etc.
    base_gan = month_gan_offset[year_gan_idx % 5]
    # 月支索引：寅=2开始
    month_zhi_idx = (month_num + 1) % 12  # 正月=寅(2)
    month_gan_idx = (base_gan + month_num - 1) % 10
    return month_gan_idx * 12 + month_zhi_idx  # 返回60甲子中位置简化为gan*12+zhi


def ganzhi_to_str(gz_idx):
    """60甲子索引转干支字符串"""
    if gz_idx < 60:
        return TIANGAN[gz_idx % 10] + DIZHI[gz_idx % 12]
    # 简化版：直接算
    g = gz_idx % 10
    z = gz_idx % 12
    return TIANGAN[g] + DIZHI[z]


def get_12_day_officer(day_gan):
    """十二建星（建除满平定执破危成收开闭）"""
    pass  # 暂不实现


def get_local_ip():
    """获取本机局域网IP"""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip
