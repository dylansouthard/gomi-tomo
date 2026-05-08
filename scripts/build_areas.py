#!/usr/bin/env python3
"""Build area metadata with kana and romaji search readings."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import unicodedata
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


JAPAN_POST_HYOGO_ZIP_URL = "https://www.post.japanpost.jp/zipcode/dl/kogaki/zip/28hyogo.zip"

MANUAL_KANA = {
    "塩瀬町名塩": "シオセチョウナジオ",
    "越水": "コシミズ",
}

NUMBER_KANA = {
    "0": "ゼロ",
    "1": "イチ",
    "2": "ニ",
    "3": "サン",
    "4": "ヨン",
    "5": "ゴ",
    "6": "ロク",
    "7": "ナナ",
    "8": "ハチ",
    "9": "キュウ",
    "10": "ジュウ",
}

KATAKANA_ROMAJI = {
    "ア": "a",
    "イ": "i",
    "ウ": "u",
    "エ": "e",
    "オ": "o",
    "カ": "ka",
    "キ": "ki",
    "ク": "ku",
    "ケ": "ke",
    "コ": "ko",
    "サ": "sa",
    "シ": "shi",
    "ス": "su",
    "セ": "se",
    "ソ": "so",
    "タ": "ta",
    "チ": "chi",
    "ツ": "tsu",
    "テ": "te",
    "ト": "to",
    "ナ": "na",
    "ニ": "ni",
    "ヌ": "nu",
    "ネ": "ne",
    "ノ": "no",
    "ハ": "ha",
    "ヒ": "hi",
    "フ": "fu",
    "ヘ": "he",
    "ホ": "ho",
    "マ": "ma",
    "ミ": "mi",
    "ム": "mu",
    "メ": "me",
    "モ": "mo",
    "ヤ": "ya",
    "ユ": "yu",
    "ヨ": "yo",
    "ラ": "ra",
    "リ": "ri",
    "ル": "ru",
    "レ": "re",
    "ロ": "ro",
    "ワ": "wa",
    "ヲ": "o",
    "ン": "n",
    "ガ": "ga",
    "ギ": "gi",
    "グ": "gu",
    "ゲ": "ge",
    "ゴ": "go",
    "ザ": "za",
    "ジ": "ji",
    "ズ": "zu",
    "ゼ": "ze",
    "ゾ": "zo",
    "ダ": "da",
    "ヂ": "ji",
    "ヅ": "zu",
    "デ": "de",
    "ド": "do",
    "バ": "ba",
    "ビ": "bi",
    "ブ": "bu",
    "ベ": "be",
    "ボ": "bo",
    "パ": "pa",
    "ピ": "pi",
    "プ": "pu",
    "ペ": "pe",
    "ポ": "po",
    "ァ": "a",
    "ィ": "i",
    "ゥ": "u",
    "ェ": "e",
    "ォ": "o",
}

DIGRAPH_ROMAJI = {
    "キャ": "kya",
    "キュ": "kyu",
    "キョ": "kyo",
    "シャ": "sha",
    "シュ": "shu",
    "ショ": "sho",
    "チャ": "cha",
    "チュ": "chu",
    "チョ": "cho",
    "ニャ": "nya",
    "ニュ": "nyu",
    "ニョ": "nyo",
    "ヒャ": "hya",
    "ヒュ": "hyu",
    "ヒョ": "hyo",
    "ミャ": "mya",
    "ミュ": "myu",
    "ミョ": "myo",
    "リャ": "rya",
    "リュ": "ryu",
    "リョ": "ryo",
    "ギャ": "gya",
    "ギュ": "gyu",
    "ギョ": "gyo",
    "ジャ": "ja",
    "ジュ": "ju",
    "ジョ": "jo",
    "ビャ": "bya",
    "ビュ": "byu",
    "ビョ": "byo",
    "ピャ": "pya",
    "ピュ": "pyu",
    "ピョ": "pyo",
    "ファ": "fa",
    "フィ": "fi",
    "フェ": "fe",
    "フォ": "fo",
}


def clean_name(value: str) -> str:
    text = unicodedata.normalize("NFKC", value)
    text = text.replace("〜", "～").replace("~", "～").replace("･", "・")
    text = text.replace("（", "(").replace("）", ")")
    return re.sub(r"\s+", "", text)


def derive_search_name(display_name: str) -> str:
    name = clean_name(display_name)
    name = re.sub(r"\(.*?\)", "", name)

    if "字" in name:
        name = name.split("字", 1)[0]

    if "・" in name:
        name = name.split("・", 1)[0]

    match = re.match(r"^(.+?町)(?=[0-9])", name)
    if match:
        return match.group(1)

    match = re.match(r"^([^0-9]+)", name)
    if match:
        name = match.group(1)

    if "～" in name:
        name = name.split("～", 1)[0]

    return name


def load_postal_kana(postal_zip: Path | None) -> dict[str, str]:
    if postal_zip is not None:
        zip_bytes = postal_zip.read_bytes()
    else:
        with urllib.request.urlopen(JAPAN_POST_HYOGO_ZIP_URL, timeout=30) as response:
            zip_bytes = response.read()

    postal_kana: dict[str, str] = {}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        csv_name = archive.namelist()[0]
        rows = csv.reader(io.StringIO(archive.read(csv_name).decode("cp932")))
        for row in rows:
            if row[7] != "西宮市" or row[8] == "以下に掲載がない場合":
                continue
            town = clean_name(row[8])
            kana = normalize_kana(row[5])
            postal_kana.setdefault(town, kana)

    return postal_kana


def normalize_kana(value: str) -> str:
    kana = clean_name(value)
    kana = re.sub(
        r"[0-9]+",
        lambda match: NUMBER_KANA.get(match.group(0), "".join(NUMBER_KANA[d] for d in match.group(0))),
        kana,
    )
    return kana


def choose_kana(
    display_name: str, search_name: str, postal_kana: dict[str, str]
) -> tuple[str | None, str | None]:
    if search_name in MANUAL_KANA:
        return MANUAL_KANA[search_name], "manual"

    if search_name in postal_kana:
        return postal_kana[search_name], "japan_post"

    normalized_display = clean_name(display_name)
    prefix_matches = [
        town for town in postal_kana if normalized_display.startswith(town)
    ]
    if prefix_matches:
        town = max(prefix_matches, key=len)
        return postal_kana[town], "japan_post_prefix"

    starts_with_search_name = [
        town for town in postal_kana if town.startswith(search_name)
    ]
    if starts_with_search_name:
        town = min(starts_with_search_name, key=len)
        return postal_kana[town], "japan_post_broader"

    return None, None


def romanize_kana(kana: str) -> str:
    result: list[str] = []
    index = 0

    while index < len(kana):
        char = kana[index]
        if char == "ッ":
            next_piece = romanize_kana(kana[index + 1 : index + 3])
            if next_piece:
                result.append(next_piece[0])
            index += 1
            continue
        if char == "ー":
            if result:
                result.append(result[-1][-1])
            index += 1
            continue

        two = kana[index : index + 2]
        if two in DIGRAPH_ROMAJI:
            result.append(DIGRAPH_ROMAJI[two])
            index += 2
            continue

        if char in KATAKANA_ROMAJI:
            result.append(KATAKANA_ROMAJI[char])
        elif char.isdigit():
            result.append(char)
        else:
            result.append(char.lower())
        index += 1

    romaji = "".join(result)
    romaji = normalize_long_vowels(romaji)
    return romaji


def normalize_long_vowels(romaji: str) -> str:
    replacements = [
        ("shou", "sho"),
        ("chou", "cho"),
        ("jou", "jo"),
        ("kyou", "kyo"),
        ("gyou", "gyo"),
        ("ryou", "ryo"),
        ("nyou", "nyo"),
        ("hyou", "hyo"),
        ("myou", "myo"),
        ("byou", "byo"),
        ("pyou", "pyo"),
        ("kou", "ko"),
        ("sou", "so"),
        ("tou", "to"),
        ("dou", "do",
        ),
        ("nou", "no"),
        ("hou", "ho"),
        ("mou", "mo"),
        ("you", "yo"),
        ("rou", "ro"),
        ("gou", "go"),
        ("zou", "zo"),
        ("bou", "bo"),
        ("pou", "po"),
        ("oo", "o"),
        ("uu", "u"),
    ]
    for before, after in replacements:
        romaji = romaji.replace(before, after)
    return romaji


def romanize_search_name(search_name: str, kana: str) -> str:
    town_count = search_name.count("町")
    if town_count == 0:
        return capitalize_romaji(romanize_kana(kana))

    town_token = "チョウ" if kana.count("チョウ") >= town_count else "マチ"
    suffix = "-cho" if town_token == "チョウ" else "-machi"
    parts = kana.split(town_token)
    romanized_parts = [romanize_kana(part) for part in parts]

    result = romanized_parts[0]
    for part in romanized_parts[1:]:
        result += suffix
        if part:
            result += " " + part

    return capitalize_romaji(result)


def capitalize_romaji(value: str) -> str:
    return " ".join(part[:1].upper() + part[1:] for part in value.split(" "))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--areas", type=Path, default=Path("data/areas.json"))
    parser.add_argument("--postal-zip", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/areas.json"))
    parser.add_argument(
        "--review-output", type=Path, default=Path("data/area_reading_review.json")
    )
    args = parser.parse_args()

    areas = read_json(args.areas)
    postal_kana = load_postal_kana(args.postal_zip)

    enriched: dict[str, Any] = {}
    review: list[dict[str, Any]] = []

    for area_id, area in sorted(areas.items(), key=lambda item: int(item[0])):
        display_name = area["displayName"]
        search_name = derive_search_name(display_name)
        search_kana, source = choose_kana(display_name, search_name, postal_kana)

        record = {
            "displayName": display_name,
            "searchName": search_name,
        }
        if search_kana is not None:
            record["searchKana"] = search_kana
            record["searchRomaji"] = romanize_search_name(search_name, search_kana)
            record["readingSource"] = source
        else:
            review.append(
                {
                    "areaId": area_id,
                    "displayName": display_name,
                    "searchName": search_name,
                    "reason": "no_kana_source",
                }
            )

        enriched[area_id] = record

    write_json(args.output, enriched)
    write_json(args.review_output, review)
    print(
        f"Wrote {len(enriched)} areas to {args.output}; "
        f"{len(review)} need reading review."
    )


if __name__ == "__main__":
    main()
