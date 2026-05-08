#!/usr/bin/env python3
"""Create browser-readable static data files from the canonical JSON files."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
FRONTEND_DATA_DIR = ROOT / "frontend" / "data"

DATASETS = {
    "areas": ("areas.json", "areas.js"),
    "schedules": ("schedules.json", "schedules.js"),
    "wasteTypes": ("waste_types.json", "waste_types.js"),
}


def main() -> None:
    FRONTEND_DATA_DIR.mkdir(parents=True, exist_ok=True)

    for dataset_name, (json_name, js_name) in DATASETS.items():
        source_path = DATA_DIR / json_name
        target_path = FRONTEND_DATA_DIR / js_name
        with source_path.open(encoding="utf-8") as source_file:
            data = json.load(source_file)

        serialized = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
        target_path.write_text(
            "\n".join(
                [
                    "window.GOMI_TOMO_DATA = window.GOMI_TOMO_DATA || {};",
                    f"window.GOMI_TOMO_DATA.{dataset_name} = {serialized};",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        print(f"Wrote {target_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
