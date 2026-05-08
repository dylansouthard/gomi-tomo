#!/usr/bin/env python3
"""Scrape Nishinomiya public garbage calendar schedule summaries by area ID."""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin


BASE_URL = "https://www.nishi.or.jp/homepage/gomicalendar/"


class CalendarSummaryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.display_name: str | None = None
        self.waste_disposal_schedule: list[dict[str, Any]] = []

        self._in_town_h2 = False
        self._in_town_span = False
        self._town_text: list[str] = []

        self._in_garbage_dl = False
        self._dl_depth = 0
        self._current_type: dict[str, str] | None = None

        self._in_type_link = False
        self._type_text: list[str] = []

        self._in_schedule_dd = False
        self._schedule_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        class_names = set((attr.get("class") or "").split())

        if tag == "h2" and "town-info__name" in class_names:
            self._in_town_h2 = True

        if self._in_town_h2 and tag == "span" and self.display_name is None:
            self._in_town_span = True
            self._town_text = []

        if tag == "dl" and "town-info__garbage" in class_names:
            self._in_garbage_dl = True
            self._dl_depth = 1
            self._current_type = None
            self._schedule_text = []
            return

        if self._in_garbage_dl:
            if tag == "dl":
                self._dl_depth += 1
            if tag == "a" and self._current_type is None:
                self._in_type_link = True
                self._type_text = []
                self._current_type = {
                    "displayName": "",
                    "url": urljoin(BASE_URL, attr.get("href") or ""),
                }
            if tag == "dd" and "underline" in class_names:
                self._in_schedule_dd = True
                self._schedule_text = []

    def handle_data(self, data: str) -> None:
        if self._in_town_span:
            self._town_text.append(data)
        if self._in_type_link:
            self._type_text.append(data)
        if self._in_schedule_dd:
            self._schedule_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self._in_town_span:
            self.display_name = clean_area_name("".join(self._town_text))
            self._in_town_span = False
            self._town_text = []

        if tag == "h2" and self._in_town_h2:
            self._in_town_h2 = False

        if self._in_type_link and tag == "a":
            if self._current_type is not None:
                self._current_type["displayName"] = clean_text("".join(self._type_text))
            self._in_type_link = False
            self._type_text = []

        if self._in_schedule_dd and tag == "dd":
            self._in_schedule_dd = False

        if self._in_garbage_dl and tag == "dl":
            self._dl_depth -= 1
            if self._dl_depth == 0:
                schedule = clean_text("".join(self._schedule_text))
                if self._current_type is not None:
                    self.waste_disposal_schedule.append(
                        {
                            "type": self._current_type,
                            "schedule": schedule,
                        }
                    )
                self._in_garbage_dl = False
                self._current_type = None
                self._schedule_text = []


def clean_text(value: str) -> str:
    return re.sub(r"\s+", "", value).strip()


def clean_area_name(value: str) -> str:
    text = clean_text(value)
    if text.startswith("【") and text.endswith("】"):
        return text[1:-1]
    return text


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def calendar_url(area_id: str, date: str) -> str:
    return urljoin(BASE_URL, f"calendar.html?date={date}&id={area_id}")


def fetch_html(url: str, timeout: float, user_agent: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8")


def parse_calendar_page(html: str) -> dict[str, Any]:
    parser = CalendarSummaryParser()
    parser.feed(html)
    return {
        "displayName": parser.display_name,
        "waste_disposal_schedule": parser.waste_disposal_schedule,
    }


def scrape_area_schedules(
    area_ids: dict[str, Any],
    date: str,
    sleep_seconds: float,
    timeout: float,
    user_agent: str,
    limit: int | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    scraped: dict[str, Any] = {}
    waste_types: dict[str, Any] = {}
    ordered_area_ids = sorted(area_ids, key=int)
    if limit is not None:
        ordered_area_ids = ordered_area_ids[:limit]

    for index, area_id in enumerate(ordered_area_ids, start=1):
        url = calendar_url(area_id, date)
        html = fetch_html(url, timeout=timeout, user_agent=user_agent)
        parsed = parse_calendar_page(html)
        expected_name = area_ids[area_id]["displayName"]

        schedule_items = parsed["waste_disposal_schedule"]
        for item in schedule_items:
            waste_type = item["type"]
            waste_types[waste_type["url"]] = {"displayName": waste_type["displayName"]}

        scraped[area_id] = {
            "displayName": parsed["displayName"],
            "expectedDisplayName": expected_name,
            "calendarUrl": url,
            "waste_disposal_schedule": schedule_items,
        }

        if parsed["displayName"] != expected_name:
            print(
                f"warning: id={area_id} display name mismatch: "
                f"expected {expected_name!r}, scraped {parsed['displayName']!r}",
                flush=True,
            )
        if len(schedule_items) != 6:
            print(
                f"warning: id={area_id} expected 6 schedule rows, got {len(schedule_items)}",
                flush=True,
            )

        print(
            f"[{index}/{len(ordered_area_ids)}] scraped id={area_id} {parsed['displayName']}",
            flush=True,
        )
        if index < len(ordered_area_ids) and sleep_seconds > 0:
            time.sleep(sleep_seconds)

    return scraped, waste_types


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--area-ids", type=Path, default=Path("data/public_area_ids.json"))
    parser.add_argument("--date", default="2026-5")
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output", type=Path, default=Path("data/site_schedules.json"))
    parser.add_argument(
        "--waste-types-output", type=Path, default=Path("data/site_waste_types.json")
    )
    parser.add_argument(
        "--user-agent",
        default="gomi_tomo_schedule_checker/0.1 (local development)",
    )
    args = parser.parse_args()

    area_ids = read_json(args.area_ids)
    scraped, waste_types = scrape_area_schedules(
        area_ids=area_ids,
        date=args.date,
        sleep_seconds=args.sleep,
        timeout=args.timeout,
        user_agent=args.user_agent,
        limit=args.limit,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, scraped)
    write_json(args.waste_types_output, waste_types)
    print(
        f"Wrote {len(scraped)} area schedules to {args.output} and "
        f"{len(waste_types)} waste types to {args.waste_types_output}.",
        flush=True,
    )


if __name__ == "__main__":
    main()
