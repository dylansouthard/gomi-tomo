#!/usr/bin/env python3
"""Fetch current Nishinomiya calendar pages for candidate/manual-review IDs."""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


class TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []

    def handle_data(self, data: str) -> None:
        self.text.append(data)

    def clean_text(self) -> str:
        return re.sub(r"\s+", "", "".join(self.text))


class SummaryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._capture: str | None = None
        self._text: list[str] = []
        self._current_name: str | None = None
        self.items: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"dt", "dd"}:
            self._capture = tag
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._capture is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != self._capture:
            return

        text = re.sub(r"\s+", "", "".join(self._text))
        if self._capture == "dt":
            self._current_name = text
        elif self._capture == "dd" and self._current_name is not None:
            self.items.append({"displayName": self._current_name, "raw": text})
            self._current_name = None

        self._capture = None
        self._text = []


def html_text(fragment: str) -> str:
    parser = TextParser()
    parser.feed(fragment)
    return parser.clean_text()


def parse_current_calendar_page(html: str) -> dict[str, Any]:
    title_match = re.search(r'<p class="this-month"><span>(.*?)</span>', html, re.S)
    town_name = html_text(title_match.group(1)) if title_match else None

    box_start = html.find('<div class="town-info__box clear">')
    box_end = html.find("</div><!-- /.town-info -->", box_start)
    summary_html = html[box_start:box_end] if box_start >= 0 and box_end >= 0 else ""
    summary_parser = SummaryParser()
    summary_parser.feed(summary_html)

    return {
        "displayName": town_name,
        "currentSiteCollections": summary_parser.items,
    }


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_check_reasons(data_dir: Path) -> dict[str, set[str]]:
    public_area_ids = read_json(data_dir / "public_area_ids.json")
    schedules = read_json(data_dir / "schedules.json")
    candidates = read_json(data_dir / "unmatched_area_candidates.json")

    reasons: dict[str, set[str]] = {}
    candidate_ref_counts: dict[str, int] = {}
    for candidate in candidates:
        for public_id in candidate["candidatePublicIds"]:
            key = str(public_id)
            candidate_ref_counts[key] = candidate_ref_counts.get(key, 0) + 1
        if len(candidate["candidatePublicIds"]) != 1:
            for public_id in candidate["candidatePublicIds"]:
                reasons.setdefault(str(public_id), set()).add("candidate_count_not_one")

    for public_id, count in candidate_ref_counts.items():
        if count > 1:
            reasons.setdefault(public_id, set()).add("public_id_has_multiple_excel_sources")

    for public_id in public_area_ids:
        if public_id not in schedules:
            reasons.setdefault(public_id, set()).add("missing_from_excel_backed_schedules")

    return reasons


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--output", type=Path, default=Path("data/candidate_site_checks.json")
    )
    args = parser.parse_args()

    public_area_ids = read_json(args.data_dir / "public_area_ids.json")
    reasons = build_check_reasons(args.data_dir)
    checked: dict[str, Any] = {}

    for public_id in sorted(reasons, key=int):
        url = public_area_ids[public_id]["calendarUrl"]
        with urllib.request.urlopen(url, timeout=30) as response:
            html = response.read().decode("utf-8")
        parsed = parse_current_calendar_page(html)
        checked[public_id] = {
            "calendarUrl": url,
            "expectedDisplayName": public_area_ids[public_id]["displayName"],
            "reasons": sorted(reasons[public_id]),
            **parsed,
        }

    write_json(
        args.output,
        {
            "checkedPublicIdCount": len(checked),
            "checkedPublicIds": checked,
        },
    )
    print(f"Wrote {args.output} with {len(checked)} checked public IDs.")


if __name__ == "__main__":
    main()
