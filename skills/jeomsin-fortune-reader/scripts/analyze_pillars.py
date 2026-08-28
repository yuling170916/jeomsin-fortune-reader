#!/usr/bin/env python3
"""Validate Saju pillars and derive deterministic Five Element/Ten God metadata."""

from __future__ import annotations

import argparse
import json
import sys


STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

STEM_INFO = {
    "甲": ("木", "阳"), "乙": ("木", "阴"),
    "丙": ("火", "阳"), "丁": ("火", "阴"),
    "戊": ("土", "阳"), "己": ("土", "阴"),
    "庚": ("金", "阳"), "辛": ("金", "阴"),
    "壬": ("水", "阳"), "癸": ("水", "阴"),
}

HIDDEN_STEMS = {
    "子": ["癸"],
    "丑": ["己", "癸", "辛"],
    "寅": ["甲", "丙", "戊"],
    "卯": ["乙"],
    "辰": ["戊", "乙", "癸"],
    "巳": ["丙", "戊", "庚"],
    "午": ["丁", "己"],
    "未": ["己", "丁", "乙"],
    "申": ["庚", "壬", "戊"],
    "酉": ["辛"],
    "戌": ["戊", "辛", "丁"],
    "亥": ["壬", "甲"],
}

GENERATES = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
CONTROLS = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def sexagenary_index(pillar: str) -> int | None:
    for index in range(60):
        if STEMS[index % 10] + BRANCHES[index % 12] == pillar:
            return index
    return None


def ten_god(day_stem: str, other_stem: str) -> str:
    day_element, day_polarity = STEM_INFO[day_stem]
    other_element, other_polarity = STEM_INFO[other_stem]
    same_polarity = day_polarity == other_polarity

    if other_element == day_element:
        return "比肩" if same_polarity else "劫财"
    if GENERATES[day_element] == other_element:
        return "食神" if same_polarity else "伤官"
    if CONTROLS[day_element] == other_element:
        return "偏财" if same_polarity else "正财"
    if CONTROLS[other_element] == day_element:
        return "七杀" if same_polarity else "正官"
    if GENERATES[other_element] == day_element:
        return "偏印" if same_polarity else "正印"
    raise ValueError("Unreachable Five Element relationship")


def validate_pillar(label: str, value: str) -> None:
    if len(value) != 2:
        raise ValueError(f"{label}柱必须由一个天干和一个地支组成，收到：{value!r}")
    if value[0] not in STEMS:
        raise ValueError(f"{label}柱天干无效：{value[0]!r}")
    if value[1] not in BRANCHES:
        raise ValueError(f"{label}柱地支无效：{value[1]!r}")
    if sexagenary_index(value) is None:
        raise ValueError(f"{label}柱不是有效的六十甲子组合：{value}")


def stem_payload(stem: str, day_stem: str) -> dict[str, str]:
    element, polarity = STEM_INFO[stem]
    return {
        "char": stem,
        "element": element,
        "polarity": polarity,
        "ten_god": ten_god(day_stem, stem),
    }


def analyze_pillar(label: str, value: str, day_stem: str) -> dict[str, object]:
    stem, branch = value
    hidden = HIDDEN_STEMS[branch]
    main_stem = hidden[0]
    main_element, main_polarity = STEM_INFO[main_stem]
    return {
        "label": label,
        "value": value,
        "sexagenary_index": sexagenary_index(value) + 1,
        "stem": stem_payload(stem, day_stem),
        "branch": {
            "char": branch,
            "main_element": main_element,
            "main_polarity": main_polarity,
            "main_ten_god": ten_god(day_stem, main_stem),
            "hidden_stems": [stem_payload(item, day_stem) for item in hidden],
        },
    }


def count_elements(pillars: list[tuple[str, str]]) -> dict[str, dict[str, int]]:
    visible = {element: 0 for element in "木火土金水"}
    branch_main = {element: 0 for element in "木火土金水"}
    hidden_presence = {element: 0 for element in "木火土金水"}

    for _, value in pillars:
        stem, branch = value
        visible[STEM_INFO[stem][0]] += 1
        branch_main[STEM_INFO[HIDDEN_STEMS[branch][0]][0]] += 1
        for hidden_stem in HIDDEN_STEMS[branch]:
            hidden_presence[STEM_INFO[hidden_stem][0]] += 1

    return {
        "visible_stems": visible,
        "branch_main_elements": branch_main,
        "hidden_stem_presence_unweighted": hidden_presence,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate three or four Saju pillars and derive Five Element/Ten God metadata."
    )
    parser.add_argument("--year", required=True, help="年柱，例如 甲子")
    parser.add_argument("--month", required=True, help="月柱，例如 丙寅")
    parser.add_argument("--day", required=True, help="日柱，例如 戊辰")
    parser.add_argument("--hour", help="时柱，例如 庚申；时辰不详时省略")
    parser.add_argument("--pretty", action="store_true", help="格式化 JSON 输出")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pillars = [("年", args.year), ("月", args.month), ("日", args.day)]
    if args.hour:
        pillars.append(("时", args.hour))

    try:
        for label, value in pillars:
            validate_pillar(label, value)
    except ValueError as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    day_stem = args.day[0]
    day_element, day_polarity = STEM_INFO[day_stem]
    payload = {
        "valid": True,
        "chart_completeness": "four_pillars" if args.hour else "three_pillars_hour_unknown",
        "day_master": {
            "stem": day_stem,
            "element": day_element,
            "polarity": day_polarity,
        },
        "pillars": [analyze_pillar(label, value, day_stem) for label, value in pillars],
        "element_counts": count_elements(pillars),
        "interpretation_limits": [
            "元素计数不等于旺衰判断。",
            "需结合月令、根气、透干、组合及流派规则判断喜用神。",
            "本脚本不执行公历/农历到四柱的转换。",
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
