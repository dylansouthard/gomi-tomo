#!/usr/bin/env python3
"""Convert Nishinomiya garbage collection Excel data into API-ready JSON.

The workbook stores phonetic guide text and many merged cells, so this script
parses the XLSX XML directly and normalizes those details before extracting
area schedules.
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
import urllib.request
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
import xml.etree.ElementTree as ET


BASE_URL = "https://www.nishi.or.jp/homepage/gomicalendar/"
INDEX_URL = urljoin(BASE_URL, "index.html")

SPREADSHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"a": SPREADSHEET_NS, "r": REL_NS}

WEEKDAYS = {
    "日": 0,
    "月": 1,
    "火": 2,
    "水": 3,
    "木": 4,
    "金": 5,
    "土": 6,
}

WASTE_TYPES = {
    "burnable": {"displayName": "もやすごみ"},
    "non_burnable": {"displayName": "もやさないごみ"},
    "resource_a": {"displayName": "資源A（新聞等）"},
    "resource_b": {"displayName": "資源B（雑誌等）"},
    "other_plastic": {"displayName": "その他プラ"},
    "pet_bottle": {"displayName": "ペットボトル"},
}

LEFT_BLOCK = {
    "name": "B",
    "detail": "C",
    "types": [
        ("D", "burnable"),
        ("E", "non_burnable"),
        ("F", "resource_a"),
        ("G", "resource_b"),
        ("H", "other_plastic"),
        ("I", "pet_bottle"),
    ],
}

RIGHT_BLOCK = {
    "name": "L",
    "detail": "M",
    "types": [
        ("N", "burnable"),
        ("O", "non_burnable"),
        ("P", "resource_a"),
        ("Q", "resource_b"),
        ("R", "other_plastic"),
        ("S", "pet_bottle"),
    ],
}


@dataclass(frozen=True)
class PublicArea:
    public_id: int
    display_name: str
    url: str


class TownIndexParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_link = False
        self._href = ""
        self._text: list[str] = []
        self.areas: list[PublicArea] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        self._in_link = True
        self._href = dict(attrs).get("href") or ""
        self._text = []

    def handle_data(self, data: str) -> None:
        if self._in_link:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != "a" or not self._in_link:
            return
        display_name = "".join(self._text).strip()
        match = re.search(r"[?&]id=(\d+)", self._href)
        if display_name and match:
            self.areas.append(
                PublicArea(
                    public_id=int(match.group(1)),
                    display_name=clean_display_name(display_name),
                    url=urljoin(BASE_URL, self._href),
                )
            )
        self._in_link = False
        self._href = ""
        self._text = []


def clean_display_name(value: str | None) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", value)
    text = text.replace("〜", "～").replace("~", "～")
    text = text.replace("－", "-").replace("‐", "-").replace("―", "-")
    return re.sub(r"\s+", "", text).strip()


def normalize_name(value: str | None) -> str:
    text = clean_display_name(value)
    replacements = {
        "ヶ": "ケ",
        "号棟": "棟",
        "西宮北IC 西": "西宮北IC西",
    }
    for before, after in replacements.items():
        text = text.replace(before, after)
    return text


def loose_name(value: str | None) -> str:
    text = normalize_name(value)
    for char in ("・", "(", ")", "（", "）"):
        text = text.replace(char, "")
    return text


AREA_CANDIDATE_OVERRIDES: dict[str, dict[str, Any]] = {
    normalize_name("上大市2丁目"): {
        "publicIds": [72],
        "confidence": "high",
        "matchKind": "contained_in_public_area",
        "note": "Current site groups 上大市2丁目 with 上大市4丁目.",
    },
    normalize_name("上大市3丁目"): {
        "publicIds": [71],
        "confidence": "high",
        "matchKind": "contained_in_public_area",
        "note": "Current site groups 上大市3丁目 with 上大市1丁目・5丁目.",
    },
    normalize_name("上大市4丁目"): {
        "publicIds": [72],
        "confidence": "high",
        "matchKind": "contained_in_public_area",
        "note": "Current site groups 上大市4丁目 with 上大市2丁目.",
    },
    normalize_name("上大市5丁目"): {
        "publicIds": [71],
        "confidence": "high",
        "matchKind": "contained_in_public_area",
        "note": "Current site groups 上大市5丁目 with 上大市1丁目・3丁目.",
    },
    normalize_name("愛宕山1～19・20番一部(西)"): {
        "publicIds": [7],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 愛宕山 ID; Excel splits 愛宕山 into west/east rows.",
    },
    normalize_name("愛宕山20番一部(東)"): {
        "publicIds": [7],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 愛宕山 ID; Excel splits 愛宕山 into west/east rows.",
    },
    normalize_name("甲子園一番町～六番町"): {
        "publicIds": [115, 116, 117],
        "confidence": "medium",
        "matchKind": "boundary_overlap",
        "note": "Current ID 117 covers 甲子園六番町～八番町, crossing this Excel row and the Excel 七番町・八番町 row.",
    },
    normalize_name("甲子園七番町・八番町"): {
        "publicIds": [117],
        "confidence": "medium",
        "matchKind": "boundary_overlap",
        "note": "Current ID 117 also includes 甲子園六番町, which belongs to a different Excel row.",
    },
    normalize_name("上ケ原七番町～九番町"): {
        "publicIds": [44, 45],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits this Excel area into 七番町 and 八番町・九番町.",
    },
    normalize_name("岡田山1・5～7番"): {
        "publicIds": [62],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 岡田山 ID; Excel splits 岡田山 into three rows.",
    },
    normalize_name("甲東園1丁目・2丁目"): {
        "publicIds": [133, 134],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 甲東園1丁目・2丁目 into separate IDs.",
    },
    normalize_name("岡田山2～4番一部(東)"): {
        "publicIds": [62],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 岡田山 ID; Excel splits 岡田山 into three rows.",
    },
    normalize_name("岡田山2～4番一部(西)"): {
        "publicIds": [62],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 岡田山 ID; Excel splits 岡田山 into three rows.",
    },
    normalize_name("上甲子園1丁目～5丁目"): {
        "publicIds": [74, 75],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits this into 上甲子園1丁目～3丁目 and 4丁目・5丁目.",
    },
    normalize_name("上大市1丁目"): {
        "publicIds": [71],
        "confidence": "high",
        "matchKind": "contained_in_public_area",
        "note": "Current site groups 上大市1丁目 with 上大市3丁目・5丁目.",
    },
    normalize_name("塩瀬町名塩上記以外の塩瀬センター東"): {
        "publicIds": [163],
        "confidence": "high",
        "matchKind": "name_variant",
        "note": "Current site label is 塩瀬町名塩・上記以外塩瀬センター東.",
    },
    normalize_name("高須町1丁目1番13～18号棟・5番"): {
        "publicIds": [195, 197],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 1番13～18棟 and 5番 into separate IDs.",
    },
    normalize_name("高須町2丁目1番19・21～24・31・32号棟"): {
        "publicIds": [198],
        "confidence": "high",
        "matchKind": "name_variant",
        "note": "Current site omits the Excel wording 1番 and 号 from this label.",
    },
    normalize_name("高須町2丁目1番20・25～30号棟"): {
        "publicIds": [199],
        "confidence": "high",
        "matchKind": "name_variant",
        "note": "Current site omits the Excel wording 1番 and 号 from this label.",
    },
    normalize_name("段上町1丁目～3丁目"): {
        "publicIds": [207, 208],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits this into 1丁目 and 2丁目・3丁目.",
    },
    normalize_name("高木東町"): {
        "publicIds": [191, 192],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 高木東町 into 1～15番 and 16～39番.",
    },
    normalize_name("丸橋町"): {
        "publicIds": [319, 320],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 丸橋町 into 1～7番 and 8番.",
    },
    normalize_name("鳴尾町1丁目～5丁目"): {
        "publicIds": [257, 258],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits odd/even丁目 groups.",
    },
    normalize_name("薬師町"): {
        "publicIds": [337, 338],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 薬師町 into two numbered ranges.",
    },
    normalize_name("山口町上山口すみれ台北"): {
        "publicIds": [342],
        "confidence": "high",
        "matchKind": "name_variant",
        "note": "Current site label is 山口町上山口・すみれ台より北.",
    },
    normalize_name("長田町"): {
        "publicIds": [233, 234],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 長田町 into 1～3番 and 4・5番.",
    },
    normalize_name("名塩山荘(光陽台)"): {
        "publicIds": [245],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 名塩山荘 ID.",
    },
    normalize_name("山口町金仙寺上記以外"): {
        "publicIds": [348],
        "confidence": "high",
        "matchKind": "public_area_is_broader",
        "note": "Current site label is the broader 山口町金仙寺.",
    },
    normalize_name("山口町下山口176号東(北六甲台北付近)"): {
        "publicIds": [351],
        "confidence": "high",
        "matchKind": "name_variant",
        "note": "Current site label is 山口町下山口・176号東(北六甲台北).",
    },
    normalize_name("山口町下山口176号西(山口町名来付近)"): {
        "publicIds": [352, 353, 355, 356],
        "confidence": "low",
        "matchKind": "renamed_or_split_area",
        "note": "No current public label says 176号西 or 山口町名来付近 under 下山口. These are the current 下山口 landmark areas left after direct 176号東 and ななくさ matches.",
    },
    normalize_name("山口町下山口176号南(ななくさ学園北)"): {
        "publicIds": [354],
        "confidence": "high",
        "matchKind": "name_variant",
        "note": "Current site label is 山口町下山口・ななくさ学園近辺.",
    },
    normalize_name("山口町下山口1丁目・2丁目"): {
        "publicIds": [357],
        "confidence": "medium",
        "matchKind": "boundary_overlap",
        "note": "Current ID 357 also includes 山口町下山口4丁目.",
    },
    normalize_name("山口町下山口4丁目"): {
        "publicIds": [357],
        "confidence": "medium",
        "matchKind": "boundary_overlap",
        "note": "Current ID 357 groups 1丁目・2丁目・4丁目.",
    },
    normalize_name("山口町下山口5丁目"): {
        "publicIds": [360, 361],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 5丁目 into 1～12番 and 13～17番.",
    },
    normalize_name("生瀬高台(城山台)"): {
        "publicIds": [253],
        "confidence": "medium",
        "matchKind": "public_area_is_broader",
        "note": "Current site has one broad 生瀬高台 ID.",
    },
    normalize_name("山口町中野上記以外"): {
        "publicIds": [362],
        "confidence": "high",
        "matchKind": "public_area_is_broader",
        "note": "Current site label is the broader 山口町中野; 山口町中野1丁目～3丁目 has its own ID.",
    },
    normalize_name("能登町"): {
        "publicIds": [273, 274],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 能登町 into 1・2・5～14番 and 3・4番.",
    },
    normalize_name("浜甲子園1丁目～4丁目"): {
        "publicIds": [281, 282],
        "confidence": "high",
        "matchKind": "excel_area_is_broader",
        "note": "Current site splits 浜甲子園 into 1丁目 and 2丁目～4丁目.",
    },
}


def shared_string_text(si: ET.Element) -> str:
    parts: list[str] = []
    for child in si:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "t":
            parts.append(child.text or "")
        elif tag == "r":
            text = child.find("a:t", NS)
            if text is not None:
                parts.append(text.text or "")
        # Ignore rPh phonetic guide nodes.
    return "".join(parts)


def col_to_num(col: str) -> int:
    number = 0
    for char in col:
        number = number * 26 + ord(char) - 64
    return number


def num_to_col(number: int) -> str:
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def split_cell_ref(ref: str) -> tuple[str, int]:
    match = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not match:
        raise ValueError(f"Bad cell reference: {ref}")
    return match.group(1), int(match.group(2))


def cells_in_range(cell_range: str) -> list[str]:
    if ":" in cell_range:
        start, end = cell_range.split(":", 1)
    else:
        start = end = cell_range
    start_col, start_row = split_cell_ref(start)
    end_col, end_row = split_cell_ref(end)
    cells: list[str] = []
    for row in range(start_row, end_row + 1):
        for col_num in range(col_to_num(start_col), col_to_num(end_col) + 1):
            cells.append(f"{num_to_col(col_num)}{row}")
    return cells


def read_xlsx_cells(path: Path) -> dict[str, str | None]:
    with zipfile.ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_by_id = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared_strings = [
                shared_string_text(si) for si in shared_root.findall("a:si", NS)
            ]

        first_sheet = workbook.find("a:sheets/a:sheet", NS)
        if first_sheet is None:
            raise ValueError("Workbook has no worksheets")
        rel_id = first_sheet.attrib[f"{{{REL_NS}}}id"]
        sheet_path = "xl/" + rel_by_id[rel_id].lstrip("/")
        worksheet = ET.fromstring(archive.read(sheet_path))

        values: dict[str, str | None] = {}
        for row in worksheet.findall("a:sheetData/a:row", NS):
            for cell in row.findall("a:c", NS):
                ref = cell.attrib["r"]
                value_node = cell.find("a:v", NS)
                value = None if value_node is None else value_node.text
                if cell.attrib.get("t") == "s" and value is not None:
                    value = shared_strings[int(value)]
                values[ref] = value

        merge_cells = worksheet.find("a:mergeCells", NS)
        if merge_cells is not None:
            for merge_cell in merge_cells.findall("a:mergeCell", NS):
                cell_range = merge_cell.attrib["ref"]
                first_ref = cell_range.split(":", 1)[0]
                value = values.get(first_ref)
                for ref in cells_in_range(cell_range):
                    values[ref] = value

        return values


def cell(values: dict[str, str | None], col: str, row: int) -> str:
    return values.get(f"{col}{row}") or ""


def compose_area_name(base: str, detail: str) -> str:
    base = clean_display_name(base)
    detail = clean_display_name(detail)
    if not base or normalize_name(base) == "町名":
        return ""
    if not detail or normalize_name(detail) == normalize_name(base):
        return base
    return f"{base}{detail}"


def parse_schedule_rule(raw_value: str) -> list[dict[str, Any]]:
    raw = clean_display_name(raw_value)
    if not raw:
        return []
    if raw.startswith("第"):
        weeks = [int(value) for value in re.findall(r"第([1-5])", raw)]
        day_match = re.search(r"([日月火水木金土])$", raw)
        if not weeks or day_match is None:
            raise ValueError(f"Could not parse nth-weekday schedule: {raw}")
        return [
            {
                "frequency": "nth_weekday",
                "weeks": weeks,
                "day": [WEEKDAYS[day_match.group(1)]],
                "raw": raw,
            }
        ]

    days = [WEEKDAYS[day] for day in re.findall(r"[日月火水木金土]", raw)]
    if not days:
        raise ValueError(f"Could not parse weekly schedule: {raw}")
    return [{"frequency": "weekly", "day": days, "raw": raw}]


def extract_workbook_areas(xlsx_path: Path) -> list[dict[str, Any]]:
    values = read_xlsx_cells(xlsx_path)
    areas: list[dict[str, Any]] = []

    for row in range(9, 205):
        for block in (LEFT_BLOCK, RIGHT_BLOCK):
            area_name = compose_area_name(
                cell(values, block["name"], row),
                cell(values, block["detail"], row),
            )
            if not area_name:
                continue

            collections: dict[str, list[dict[str, Any]]] = {}
            for schedule_col, type_id in block["types"]:
                raw_schedule = cell(values, schedule_col, row)
                rules = parse_schedule_rule(raw_schedule)
                if rules:
                    collections[type_id] = rules

            if not collections:
                continue

            areas.append(
                {
                    "sourceName": area_name,
                    "sourceRow": row,
                    "collections": collections,
                }
            )

    return areas


def read_public_index(index_html: Path | None, fetch_index: bool) -> list[PublicArea]:
    if index_html is not None:
        html = index_html.read_text(encoding="utf-8")
    elif fetch_index:
        with urllib.request.urlopen(INDEX_URL, timeout=30) as response:
            html = response.read().decode("utf-8")
    else:
        return []

    parser = TownIndexParser()
    parser.feed(html)
    return sorted(parser.areas, key=lambda area: area.public_id)


def build_public_matchers(public_areas: list[PublicArea]) -> tuple[dict[str, PublicArea], dict[str, PublicArea]]:
    by_normalized = {normalize_name(area.display_name): area for area in public_areas}

    loose_groups: dict[str, list[PublicArea]] = {}
    for area in public_areas:
        loose_groups.setdefault(loose_name(area.display_name), []).append(area)
    by_loose = {
        key: areas[0] for key, areas in loose_groups.items() if len(areas) == 1
    }

    return by_normalized, by_loose


def attach_public_ids(
    workbook_areas: list[dict[str, Any]],
    public_areas: list[PublicArea],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    by_normalized, by_loose = build_public_matchers(public_areas)
    schedules: dict[str, Any] = {}
    unmatched: list[dict[str, Any]] = []
    used_keys: set[str] = set()

    for index, area in enumerate(workbook_areas, start=1):
        source_name = area["sourceName"]
        public_area = by_normalized.get(normalize_name(source_name))
        match_type = "exact" if public_area is not None else "unmatched"

        if public_area is None:
            public_area = by_loose.get(loose_name(source_name))
            match_type = "loose" if public_area is not None else "unmatched"

        if public_area is not None:
            area_key = str(public_area.public_id)
            public_id: int | None = public_area.public_id
            display_name = public_area.display_name
            public_name: str | None = public_area.display_name
            public_url: str | None = public_area.url
        else:
            area_key = f"xlsx-{index:03d}"
            public_id = None
            display_name = source_name
            public_name = None
            public_url = None

        if area_key in used_keys:
            raise ValueError(f"Duplicate output area key: {area_key}")
        used_keys.add(area_key)

        record = {
            "displayName": display_name,
            "sourceName": source_name,
            "publicId": public_id,
            "publicName": public_name,
            "publicUrl": public_url,
            "match": match_type,
            "collections": area["collections"],
        }
        schedules[area_key] = record

        if public_area is None:
            unmatched.append(
                {
                    "areaKey": area_key,
                    "sourceName": source_name,
                    "sourceRow": area["sourceRow"],
                }
            )

    return schedules, unmatched


def build_unmatched_area_candidates(
    unmatched: list[dict[str, Any]],
    public_areas: list[PublicArea],
) -> list[dict[str, Any]]:
    public_by_id = {area.public_id: area for area in public_areas}
    enriched: list[dict[str, Any]] = []

    for area in unmatched:
        override = AREA_CANDIDATE_OVERRIDES.get(normalize_name(area["sourceName"]))
        candidate_ids = [] if override is None else override["publicIds"]
        candidates = []
        for public_id in candidate_ids:
            public_area = public_by_id.get(public_id)
            if public_area is None:
                raise ValueError(
                    f"Candidate public ID {public_id} for {area['sourceName']} "
                    "was not found in the scraped public index"
                )
            candidates.append(
                {
                    "publicId": public_area.public_id,
                    "displayName": public_area.display_name,
                    "calendarUrl": public_area.url,
                }
            )

        enriched.append(
            {
                **area,
                "candidatePublicIds": [candidate["publicId"] for candidate in candidates],
                "candidates": candidates,
                "candidateConfidence": None
                if override is None
                else override["confidence"],
                "matchKind": None if override is None else override["matchKind"],
                "note": None if override is None else override["note"],
            }
        )

    return enriched


def promote_candidate_schedules(
    schedules: dict[str, Any],
    unmatched_with_candidates: list[dict[str, Any]],
    public_areas: list[PublicArea],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    public_by_id = {area.public_id: area for area in public_areas}
    promoted = dict(schedules)
    candidate_sources_by_public_id: dict[int, list[dict[str, Any]]] = {}

    for candidate_area in unmatched_with_candidates:
        source_key = candidate_area["areaKey"]
        source_record = promoted.pop(source_key)
        for candidate in candidate_area["candidates"]:
            candidate_sources_by_public_id.setdefault(candidate["publicId"], []).append(
                {
                    "sourceAreaKey": source_key,
                    "sourceName": source_record["sourceName"],
                    "sourceRow": candidate_area["sourceRow"],
                    "collections": source_record["collections"],
                    "candidateConfidence": candidate_area["candidateConfidence"],
                    "matchKind": candidate_area["matchKind"],
                    "note": candidate_area["note"],
                }
            )

    review_items: list[dict[str, Any]] = []

    for public_id, source_records in sorted(candidate_sources_by_public_id.items()):
        public_area = public_by_id[public_id]
        distinct_collections: dict[str, dict[str, Any]] = {}
        collection_sources: dict[str, list[dict[str, Any]]] = {}

        for source_record in source_records:
            key = json.dumps(
                source_record["collections"], ensure_ascii=False, sort_keys=True
            )
            distinct_collections.setdefault(key, source_record["collections"])
            collection_sources.setdefault(key, []).append(
                {
                    "sourceAreaKey": source_record["sourceAreaKey"],
                    "sourceName": source_record["sourceName"],
                    "sourceRow": source_record["sourceRow"],
                }
            )

        source_names = [record["sourceName"] for record in source_records]
        source_rows = sorted({record["sourceRow"] for record in source_records})
        candidate_confidences = sorted(
            {record["candidateConfidence"] for record in source_records}
        )
        match_kinds = sorted({record["matchKind"] for record in source_records})
        notes = sorted({record["note"] for record in source_records})
        needs_manual_review = len(distinct_collections) > 1

        record: dict[str, Any] = {
            "displayName": public_area.display_name,
            "sourceName": source_names[0] if len(source_names) == 1 else None,
            "sourceNames": source_names,
            "sourceRows": source_rows,
            "publicId": public_area.public_id,
            "publicName": public_area.display_name,
            "publicUrl": public_area.url,
            "match": "candidate_promoted",
            "candidateConfidence": candidate_confidences[0]
            if len(candidate_confidences) == 1
            else candidate_confidences,
            "matchKind": match_kinds[0] if len(match_kinds) == 1 else match_kinds,
            "candidateNotes": notes,
            "needsManualReview": needs_manual_review,
        }

        if needs_manual_review:
            record["collectionVariants"] = [
                {
                    "sourceAreas": collection_sources[key],
                    "collections": collections,
                }
                for key, collections in distinct_collections.items()
            ]
            review_items.append(
                {
                    "publicId": public_area.public_id,
                    "displayName": public_area.display_name,
                    "reason": "multiple_excel_schedules_for_one_public_id",
                    "sourceNames": source_names,
                    "variantCount": len(distinct_collections),
                }
            )
        else:
            record["collections"] = next(iter(distinct_collections.values()))

        promoted[str(public_id)] = record

    return promoted, review_items


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--xlsx", type=Path, default=Path("gomi_syusyubi.xlsx"))
    parser.add_argument("--index-html", type=Path)
    parser.add_argument("--fetch-index", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()

    workbook_areas = extract_workbook_areas(args.xlsx)
    public_areas = read_public_index(args.index_html, args.fetch_index)
    schedules, unmatched = attach_public_ids(workbook_areas, public_areas)
    unmatched_with_candidates = build_unmatched_area_candidates(unmatched, public_areas)
    promoted_schedules, schedule_review_items = promote_candidate_schedules(
        schedules, unmatched_with_candidates, public_areas
    )
    public_ids_missing_excel_schedule = [
        {
            "publicId": area.public_id,
            "displayName": area.display_name,
            "calendarUrl": area.url,
        }
        for area in public_areas
        if str(area.public_id) not in promoted_schedules
    ]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "waste_types.json", WASTE_TYPES)
    write_json(
        args.output_dir / "public_area_ids.json",
        {
            str(area.public_id): {
                "displayName": area.display_name,
                "calendarUrl": area.url,
            }
            for area in public_areas
        },
    )
    write_json(args.output_dir / "schedules.json", promoted_schedules)
    write_json(args.output_dir / "unmatched_areas.json", unmatched_with_candidates)
    write_json(args.output_dir / "unmatched_area_candidates.json", unmatched_with_candidates)
    write_json(args.output_dir / "schedule_review_items.json", schedule_review_items)
    write_json(
        args.output_dir / "public_ids_missing_excel_schedule.json",
        public_ids_missing_excel_schedule,
    )
    write_json(
        args.output_dir / "conversion_summary.json",
        {
            "weekdayNumbering": {
                "0": "Sunday",
                "1": "Monday",
                "2": "Tuesday",
                "3": "Wednesday",
                "4": "Thursday",
                "5": "Friday",
                "6": "Saturday",
            },
            "workbookAreaCount": len(workbook_areas),
            "publicAreaCount": len(public_areas),
            "publicIdMatchedCount": sum(
                1 for record in promoted_schedules.values() if record["publicId"] is not None
            ),
            "publicIdExactOrLooseMatchedCount": sum(
                1
                for record in promoted_schedules.values()
                if record["match"] in {"exact", "loose"}
            ),
            "publicIdCandidatePromotedCount": sum(
                1
                for record in promoted_schedules.values()
                if record["match"] == "candidate_promoted"
            ),
            "unmatchedWorkbookAreaCount": len(unmatched),
            "unmatchedWithCandidateIdsCount": sum(
                1 for area in unmatched_with_candidates if area["candidatePublicIds"]
            ),
            "unmatchedWithoutCandidateIdsCount": sum(
                1 for area in unmatched_with_candidates if not area["candidatePublicIds"]
            ),
            "publicScheduleReviewItemCount": len(schedule_review_items),
            "publicIdsMissingExcelScheduleCount": len(public_ids_missing_excel_schedule),
            "publicIdsMissingExcelSchedule": [
                item["publicId"] for item in public_ids_missing_excel_schedule
            ],
            "sources": {
                "workbook": str(args.xlsx),
                "publicIndex": str(args.index_html) if args.index_html else INDEX_URL,
            },
        },
    )

    print(
        f"Wrote {len(promoted_schedules)} schedule records; "
        f"{len(workbook_areas) - len(unmatched)} direct public ID matches, "
        f"{sum(1 for record in promoted_schedules.values() if record['match'] == 'candidate_promoted')} "
        f"candidate public ID promotions, {len(schedule_review_items)} review items."
    )


if __name__ == "__main__":
    main()
