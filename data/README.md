# Nishinomiya Garbage Collection JSON

Generated from `gomi_syusyubi.xlsx` plus the town ID links from Nishinomiya City's public garbage calendar index.

- `waste_types.json`: type ID dictionary for the Excel categories.
- `public_area_ids.json`: current public calendar IDs scraped from the city index page.
- `schedules.json`: Excel schedules keyed by public ID. Direct matches use the scraped public ID; candidate matches have `match: "candidate_promoted"`. If one current public ID spans multiple different Excel schedules, the record uses `collectionVariants` and `needsManualReview: true` instead of a single `collections` object.
- `unmatched_areas.json`: Excel rows that could not be safely keyed directly to a current public ID because the city site groups/splits the area differently. This now includes candidate public IDs scraped from the city index, plus confidence and notes.
- `unmatched_area_candidates.json`: Same contents as `unmatched_areas.json`, provided as an explicit candidate-ID lookup file.
- `schedule_review_items.json`: Public IDs where candidate promotion found multiple different Excel schedules under one current public ID.
- `public_ids_missing_excel_schedule.json`: Current public IDs that do not have an Excel-backed schedule after candidate promotion.
- `candidate_site_checks.json`: Current city calendar summary rows fetched for multi-candidate, multi-source, and missing-Excel public IDs.
- `site_schedules.json`: Full current-site scrape for every public area ID, keyed by public ID.
- `site_waste_types.json`: Current-site waste type dictionary keyed by the city detail-page URL.
- `conversion_summary.json`: counts, source paths, and weekday numbering.

Weekday numbers use JavaScript-style numbering: `0=Sunday`, `1=Monday`, ..., `6=Saturday`.

Note: the workbook uses the older-looking category set (`資源A`, `資源B`, `ペットボトル`, etc.). The current public calendar page for 2026 uses newer labels such as `びん`, `資源（古着のみ共通指定袋）`, `プラスチック資源`, and `缶・ペットボトル`. The public IDs are current, but the schedules in `schedules.json` are from the Excel workbook.
