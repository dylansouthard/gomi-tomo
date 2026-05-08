#!/usr/bin/env python3
"""Build compact schedules keyed by area ID and waste type ID."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


WEEKDAYS = {
    "日": 0,
    "月": 1,
    "火": 2,
    "水": 3,
    "木": 4,
    "金": 5,
    "土": 6,
}


def clean_schedule(value: str) -> str:
    text = unicodedata.normalize("NFKC", value)
    text = text.replace("〜", "～").replace("~", "～")
    text = re.sub(r"\s+", "", text)
    return text


def parse_schedule(raw_value: str) -> dict[str, Any]:
    raw = clean_schedule(raw_value)
    if raw.startswith("第"):
        weeks = [int(value) for value in re.findall(r"第([1-5])", raw)]
        day_match = re.search(r"([日月火水木金土])$", raw)
        if not weeks or day_match is None:
            raise ValueError(f"Could not parse nth-weekday schedule: {raw}")
        return {
            "day": [WEEKDAYS[day_match.group(1)]],
            "frequency": "nth_weekday",
            "raw": raw,
            "weeks": weeks,
        }

    days = [WEEKDAYS[day] for day in re.findall(r"[日月火水木金土]", raw)]
    if not days:
        raise ValueError(f"Could not parse weekly schedule: {raw}")
    return {
        "day": days,
        "frequency": "weekly",
        "raw": raw,
    }


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_url_to_type_id(waste_types: dict[str, Any]) -> dict[str, str]:
    url_to_type_id: dict[str, str] = {}
    for type_id, waste_type in waste_types.items():
        url = waste_type["url"]
        if url in url_to_type_id:
            raise ValueError(
                f"Duplicate waste type URL {url}: {url_to_type_id[url]} and {type_id}"
            )
        url_to_type_id[url] = type_id
    return url_to_type_id


def build_schedules(
    site_schedules: dict[str, Any], waste_types: dict[str, Any]
) -> dict[str, Any]:
    url_to_type_id = build_url_to_type_id(waste_types)
    schedules: dict[str, Any] = {}

    for area_id, area in sorted(site_schedules.items(), key=lambda item: int(item[0])):
        area_schedule: dict[str, Any] = {}

        for item in area["waste_disposal_schedule"]:
            type_url = item["type"]["url"]
            type_id = url_to_type_id.get(type_url)
            if type_id is None:
                raise ValueError(
                    f"Area {area_id} uses unknown waste type URL: {type_url}"
                )
            if type_id in area_schedule:
                raise ValueError(f"Area {area_id} has duplicate waste type: {type_id}")
            area_schedule[type_id] = parse_schedule(item["schedule"])

        schedules[area_id] = area_schedule

    return schedules


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--site-schedules", type=Path, default=Path("data/site_schedules.json")
    )
    parser.add_argument("--waste-types", type=Path, default=Path("data/waste_types.json"))
    parser.add_argument("--output", type=Path, default=Path("data/schedules.json"))
    args = parser.parse_args()

    site_schedules = read_json(args.site_schedules)
    waste_types = read_json(args.waste_types)
    schedules = build_schedules(site_schedules, waste_types)

    write_json(args.output, schedules)
    print(f"Wrote {len(schedules)} area schedules to {args.output}.")


if __name__ == "__main__":
    main()
