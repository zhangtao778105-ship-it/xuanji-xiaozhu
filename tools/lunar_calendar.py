"""从离线年历重建 data/lunar_months.json，运行方法见 README。

香港天文台公历与农历对照表（1901—2100 年）
https://www.hko.gov.hk/tc/gts/time/calendar/text/files/T2027c.txt
1900 年参考 Tilman Aretz, The Chinese Lunar Calendar, 1900 年表
https://www.taiwan-database.net/PDFs/B-LUNAR.pdf#page=17
"""
import argparse
import json
import re
from datetime import date, timedelta
from pathlib import Path

MONTHS = "正 二 三 四 五 六 七 八 九 十 十一 十二".split()
DAYS = ("初一 初二 初三 初四 初五 初六 初七 初八 初九 初十 "
        "十一 十二 十三 十四 十五 十六 十七 十八 十九 二十 "
        "廿一 廿二 廿三 廿四 廿五 廿六 廿七 廿八 廿九 三十").split()
ROW = re.compile(r"^(\d+)年\s*(\d+)月\s*(\d+)日\s*(\S+)", re.MULTILINE)


def build(directory):
    # 公历 1900 年 1 月 1 日为上年腊月初一。九月前还有一个闰八月。
    starts = [("1900-01-01", 1899, 12, False)]
    first = date(1900, 1, 31)
    for number, length in enumerate((29, 30, 29, 29, 30, 29, 30, 30, 29, 30, 30, 29), 1):
        starts.append((first.isoformat(), 1900, number if number <= 8 else number - 1, number == 9))
        first += timedelta(days=length)

    expected = date(1901, 1, 1)
    start, year, month, leap = starts[-1]
    first = date.fromisoformat(start)
    for y in range(1901, 2101):
        text = (directory / f"{y}.txt").read_text(encoding="utf-8-sig")
        for yyyy, mm, dd, label in ROW.findall(text):
            current = date(int(yyyy), int(mm), int(dd))
            if current != expected or current.year != y:
                raise ValueError(f"年历不连续，期望 {expected}，得到 {current}")
            offset = (current - first).days
            # 天文台用月名标记初一，其余日期使用农历日名。
            if label.endswith("月"):
                is_leap = label.startswith("閏")
                new_month = MONTHS.index(label.removeprefix("閏")[:-1]) + 1
                if offset not in (29, 30) or (is_leap and leap):
                    raise ValueError(f"{current} 月长或闰月异常")
                if new_month != (month if is_leap else month % 12 + 1):
                    raise ValueError(f"{current} 月序异常")
                if new_month == 1 and not is_leap:
                    year += 1
                first, month, leap = current, new_month, is_leap
                starts.append((first.isoformat(), year, month, leap))
            elif not 1 <= offset < 30 or DAYS[offset] != label:
                raise ValueError(f"{current} 农历日名异常：{label}")
            expected += timedelta(days=1)
    if expected != date(2101, 1, 1):
        raise ValueError("年历未覆盖至 2100 年末")
    return starts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="含 1901.txt 至 2100.txt 的年历目录")
    args = parser.parse_args()
    records = build(args.directory)
    target = Path(__file__).resolve().parents[1] / "data" / "lunar_months.json"
    target.write_text("[\n  " + ",\n  ".join(map(json.dumps, records)) + "\n]\n", encoding="utf-8")
    print(f"{len(records)} 条月初记录已写入 {target}")
