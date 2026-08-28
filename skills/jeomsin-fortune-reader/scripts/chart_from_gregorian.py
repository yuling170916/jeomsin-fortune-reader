#!/usr/bin/env python3
"""Create an approximate Four Pillars chart from a Gregorian local datetime.

Year and month pillars use apparent solar longitude and solar-term boundaries.
The script is deterministic and dependency-free, but charts near a solar term or
day boundary should be verified with a professional-grade Manseryeok calculator.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
import math
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from analyze_pillars import BRANCHES, STEMS


MONTH_BRANCHES = "寅卯辰巳午未申酉戌亥子丑"
SOLAR_TERM_BOUNDARIES = [315, 345, 15, 45, 75, 105, 135, 165, 195, 225, 255, 285]
TERM_NAMES = [
    "立春", "惊蛰", "清明", "立夏", "芒种", "小暑",
    "立秋", "白露", "寒露", "立冬", "大雪", "小寒",
]


def julian_day(moment_utc: datetime) -> float:
    return moment_utc.timestamp() / 86400.0 + 2440587.5


def apparent_solar_longitude(moment_utc: datetime) -> float:
    """Return apparent geocentric solar longitude in degrees."""
    jd = julian_day(moment_utc)
    t = (jd - 2451545.0) / 36525.0
    mean_longitude = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360
    mean_anomaly = math.radians(
        (357.52911 + 35999.05029 * t - 0.0001537 * t * t + t**3 / 24490000) % 360
    )
    equation = (
        (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(mean_anomaly)
        + (0.019993 - 0.000101 * t) * math.sin(2 * mean_anomaly)
        + 0.000289 * math.sin(3 * mean_anomaly)
    )
    true_longitude = mean_longitude + equation
    omega = math.radians(125.04 - 1934.136 * t)
    return (true_longitude - 0.00569 - 0.00478 * math.sin(omega)) % 360


def angular_distance(first: float, second: float) -> float:
    return abs((first - second + 180) % 360 - 180)


def gregorian_jdn(day: date) -> int:
    a = (14 - day.month) // 12
    y = day.year + 4800 - a
    m = day.month + 12 * a - 3
    return (
        day.day
        + (153 * m + 2) // 5
        + 365 * y
        + y // 4
        - y // 100
        + y // 400
        - 32045
    )


def sexagenary_pair(index: int) -> str:
    return STEMS[index % 10] + BRANCHES[index % 12]


def year_and_month_pillars(local_dt: datetime) -> tuple[str, str, float, int]:
    longitude = apparent_solar_longitude(local_dt.astimezone(timezone.utc))
    month_index = int(((longitude - 315) % 360) // 30)

    solar_year = local_dt.year
    if local_dt.month in (1, 2) and longitude < 315:
        solar_year -= 1

    year_index = (solar_year - 4) % 60
    year_pillar = sexagenary_pair(year_index)
    year_stem_index = year_index % 10
    tiger_month_stem = (year_stem_index % 5) * 2 + 2
    month_stem = STEMS[(tiger_month_stem + month_index) % 10]
    month_pillar = month_stem + MONTH_BRANCHES[month_index]
    return year_pillar, month_pillar, longitude, month_index


def day_pillar(local_dt: datetime, day_boundary: str) -> tuple[str, date]:
    effective_date = local_dt.date()
    if day_boundary == "23" and local_dt.hour >= 23:
        effective_date += timedelta(days=1)
    index = (gregorian_jdn(effective_date) + 49) % 60
    return sexagenary_pair(index), effective_date


def hour_pillar(local_dt: datetime, day_stem: str) -> str:
    branch_index = ((local_dt.hour + 1) // 2) % 12
    day_stem_index = STEMS.index(day_stem)
    rat_hour_stem = (day_stem_index % 5) * 2
    stem = STEMS[(rat_hour_stem + branch_index) % 10]
    return stem + BRANCHES[branch_index]


def boundary_warnings(local_dt: datetime, longitude: float, month_index: int, day_boundary: str) -> list[str]:
    warnings = []
    distances = [angular_distance(longitude, boundary) for boundary in SOLAR_TERM_BOUNDARIES]
    closest_index = min(range(len(distances)), key=distances.__getitem__)
    if distances[closest_index] < 0.30:
        estimated_hours = distances[closest_index] * 24.35
        warnings.append(
            f"出生时刻距{TERM_NAMES[closest_index]}边界约 {estimated_hours:.1f} 小时的太阳运行量；年柱或月柱需用可靠万岁历复核。"
        )

    minute_of_day = local_dt.hour * 60 + local_dt.minute
    boundary_minute = 0 if day_boundary == "midnight" else 23 * 60
    circular_distance = min(
        (minute_of_day - boundary_minute) % 1440,
        (boundary_minute - minute_of_day) % 1440,
    )
    if circular_distance <= 30:
        warnings.append(f"出生时间距{day_boundary}换日边界不超过 30 分钟；日柱需结合时间误差复核。")

    if getattr(local_dt, "fold", 0):
        warnings.append("该本地时间可能处于夏令时重复时段；请确认 UTC 偏移。")

    if month_index == 11 and local_dt.month == 2:
        warnings.append("当前仍处立春前的丑月区间；不要直接按公历年份或月份定柱。")
    return warnings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create Four Pillars from a Gregorian local datetime using solar-term month boundaries."
    )
    parser.add_argument("--datetime", required=True, help="公历本地时间，格式 YYYY-MM-DDTHH:MM")
    parser.add_argument("--timezone", default="Asia/Seoul", help="IANA 时区，例如 Asia/Seoul")
    parser.add_argument(
        "--day-boundary",
        choices=("midnight", "23"),
        default="midnight",
        help="换日规则：午夜或晚子时 23:00",
    )
    parser.add_argument("--pretty", action="store_true", help="格式化 JSON 输出")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        naive = datetime.fromisoformat(args.datetime)
        if naive.tzinfo is not None:
            raise ValueError("--datetime 应为不带时区偏移的本地时间；请用 --timezone 指定时区")
        tz = ZoneInfo(args.timezone)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    local_dt = naive.replace(tzinfo=tz)
    if not 1900 <= local_dt.year <= 2100:
        print(
            json.dumps({"valid": False, "error": "本地脚本仅支持 1900–2100 年"}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 2

    year, month, longitude, month_index = year_and_month_pillars(local_dt)
    day, effective_date = day_pillar(local_dt, args.day_boundary)
    hour = hour_pillar(local_dt, day[0])
    warnings = boundary_warnings(local_dt, longitude, month_index, args.day_boundary)

    payload = {
        "valid": True,
        "input": {
            "calendar": "gregorian",
            "local_datetime": local_dt.isoformat(),
            "timezone": args.timezone,
            "utc_offset": local_dt.strftime("%z"),
            "day_boundary": args.day_boundary,
        },
        "calculation": {
            "year_boundary": "立春（太阳黄经 315°）",
            "month_boundaries": "十二节，以太阳黄经每 30° 划分",
            "apparent_solar_longitude_degrees": round(longitude, 6),
            "effective_day_date": effective_date.isoformat(),
        },
        "pillars": {"year": year, "month": month, "day": day, "hour": hour},
        "boundary_warnings": warnings,
        "limitations": [
            "不支持农历日期直接输入。",
            "不校正出生地经度对应的真太阳时。",
            "接近节气、换日或历史时区边界时应使用可靠万岁历复核。",
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
