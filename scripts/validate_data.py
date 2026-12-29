#!/usr/bin/env python3
"""Validate the generated CET-4 dataset (standard library only).

Run from the repository root:
    python scripts/validate_data.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

REQUIRED_ENTRY_KEYS = {
    "id", "word", "word_lower", "phonetic", "phonetics", "pos", "translations",
    "definitions", "forms", "collins", "oxford_3000", "frequency", "syllabus",
    "also_cet6_headword", "also_in_cet6_family", "ecdict_cet4_tag", "ecdict_cet6_tag",
}
VALID_ROLES = {"headword", "derivative", "headword+derivative"}

errors: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        errors.append(msg)


def main() -> int:
    metadata = json.loads((DATA / "metadata.json").read_text(encoding="utf-8"))
    entries = json.loads((DATA / "cet4_words.json").read_text(encoding="utf-8"))
    official = json.loads((DATA / "official_syllabus.json").read_text(encoding="utf-8"))

    check(metadata["schema_version"] == "1.0.0", "unexpected schema_version")
    check(metadata["official_table"]["rows_extracted"] == len(official),
          "metadata rows_extracted != official_syllabus.json length")
    check(len(official) == 5377, f"official rows expected 5377, got {len(official)}")
    check(sum(1 for r in official if r["level"] == "cet4") == 4114, "official CET-4 rows != 4114")
    check(sum(1 for r in official if r["level"] == "cet6") == 1263, "official CET-6 rows != 1263")
    check(sum(1 for r in official if r["starred"]) == 1263, "starred flag mismatch")
    check(all(r["primary_raw"] and r["primary_forms"] for r in official),
          "official row with empty primary")
    check(all(len(r["related_forms_by_cell"]) == len(r["related_raw"]) for r in official),
          "related_forms_by_cell length mismatch")

    ds = metadata["cet4_dataset"]
    check(len(entries) == ds["total_words"], "metadata total_words mismatch")
    check(len(entries) == 6292, f"expected 6292 entries, got {len(entries)}")
    core = sum(1 for e in entries if e["syllabus"]["is_core_headword"])
    check(core == ds["core_headwords"] == 4126, f"core headword count mismatch: {core}")
    check(len(entries) - core == ds["derivative_only"], "derivative-only count mismatch")

    ids: set[str] = set()
    words_lower: set[str] = set()
    words_exact: set[str] = set()
    all_lower = {e["word_lower"] for e in entries}
    for e in entries:
        w = e.get("word", "")
        missing = REQUIRED_ENTRY_KEYS - set(e)
        check(not missing, f"{w!r}: missing keys {sorted(missing)}")
        check(bool(w) and w == w.strip(), f"invalid word: {w!r}")
        check(not any(c in w for c in "()/"), f"unexpanded notation in word: {w!r}")
        check(w.lower() == e["word_lower"], f"word_lower mismatch: {w!r}")
        check(e["id"] == e["id"].lower() and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", e["id"]) is not None,
              f"invalid id slug: {e['id']!r} for {w!r}")
        check(e["id"] not in ids, f"duplicate id: {e['id']}")
        check(e["word_lower"] not in words_lower, f"duplicate word_lower: {e['word_lower']}")
        check(w not in words_exact, f"duplicate word: {w}")
        ids.add(e["id"])
        words_lower.add(e["word_lower"])
        words_exact.add(w)

        check(e["phonetic"] == "" or (e["phonetic"].startswith("/") and e["phonetic"].endswith("/")),
              f"{w}: malformed phonetic {e['phonetic']!r}")
        check(isinstance(e["phonetics"], list) and all(p.startswith("/") and p.endswith("/") for p in e["phonetics"]),
              f"{w}: malformed phonetics list")
        check(len(e["translations"]) > 0, f"{w}: no Chinese translations")
        for t in e["translations"]:
            check(bool(t.get("meaning", "").strip()), f"{w}: empty translation meaning")
            check("\\r" not in t["meaning"] and "\\n" not in t["meaning"], f"{w}: literal escape in translation")
        for d in e["definitions"]:
            check(bool(d.get("text", "").strip()), f"{w}: empty definition")
        check(isinstance(e["pos"], list), f"{w}: pos must be a list")
        check(isinstance(e["forms"], dict), f"{w}: forms must be an object")
        check(isinstance(e["oxford_3000"], bool), f"{w}: oxford_3000 must be bool")
        freq = e["frequency"]
        check(set(freq) == {"bnc", "contemporary"}, f"{w}: bad frequency object")
        for k, v in freq.items():
            check(v is None or (isinstance(v, int) and v > 0), f"{w}: bad frequency {k}={v!r}")

        s = e["syllabus"]
        check(s["level"] == "cet4", f"{w}: syllabus.level must be cet4")
        check(s["role"] in VALID_ROLES, f"{w}: bad role {s['role']}")
        check(s["is_core_headword"] == ("headword" in s["role"]), f"{w}: is_core_headword mismatch")
        check(len(s["official_forms"]) > 0, f"{w}: no official form")
        check(len(s["pages"]) > 0 and all(isinstance(p, int) and 16 <= p <= 144 for p in s["pages"]),
              f"{w}: bad pages {s['pages']}")
        check(all(isinstance(x, int) for x in s["homograph_indices"]), f"{w}: bad homograph indices")
        check(all(rw.lower() in all_lower for rw in s["related_words"]), f"{w}: related word not in dataset")
        check(w.lower() not in {rw.lower() for rw in s["related_words"]}, f"{w}: related to itself")

    # Exports must stay in sync with the JSON master.
    jsonl_lines = (DATA / "cet4_words.jsonl").read_text(encoding="utf-8").splitlines()
    check(len(jsonl_lines) == len(entries), "jsonl line count mismatch")
    if len(jsonl_lines) == len(entries):
        check(json.loads(jsonl_lines[0]) == entries[0], "jsonl first record mismatch")
        check(json.loads(jsonl_lines[-1]) == entries[-1], "jsonl last record mismatch")

    with (DATA / "cet4_words.csv").open(encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    check(len(csv_rows) == len(entries), "csv row count mismatch")
    if csv_rows:
        check(csv_rows[0]["word"] == entries[0]["word"], "csv first word mismatch")
        check(all(r["translations"] for r in csv_rows), "csv row with empty translations")

    core_txt = (DATA / "cet4_headwords.txt").read_text(encoding="utf-8").splitlines()
    all_txt = (DATA / "cet4_words.txt").read_text(encoding="utf-8").splitlines()
    check(len(core_txt) == core, "cet4_headwords.txt line count mismatch")
    check(len(all_txt) == len(entries), "cet4_words.txt line count mismatch")
    check(core_txt == [e["word"] for e in entries if e["syllabus"]["is_core_headword"]],
          "cet4_headwords.txt content mismatch")

    anki_lines = (DATA / "cet4_anki.tsv").read_text(encoding="utf-8").splitlines()
    check(len(anki_lines) == len(entries), "anki tsv line count mismatch")
    check(all(len(line.split("\t")) == 3 for line in anki_lines), "anki tsv must have 3 tab-separated columns")

    tsv_lines = (DATA / "cet4_words.tsv").read_text(encoding="utf-8").splitlines()
    check(len(tsv_lines) == len(entries) + 1, "words tsv line count mismatch")

    manifest = json.loads((DATA / "by_letter" / "manifest.json").read_text(encoding="utf-8"))
    check(sum(x["count"] for x in manifest["letters"]) == len(entries), "by_letter counts do not sum to total")
    for item in manifest["letters"]:
        p = DATA / item["file"]
        check(p.exists(), f"missing by_letter file {item['file']}")
        if p.exists():
            arr = json.loads(p.read_text(encoding="utf-8"))
            check(len(arr) == item["count"], f"{item['file']} count mismatch")

    # Web data bundle
    data_js = (ROOT / "web" / "data.js").read_text(encoding="utf-8")
    check('window.CET4_WORDS = [' in data_js, "web/data.js missing CET4_WORDS")
    check(f'"total": {len(entries)}' in data_js or f'"total":{len(entries)}' in data_js,
          "web/data.js total mismatch")

    # Every word shown in the web page must carry a mnemonic emoji (scripts/visuals.py).
    m = re.search(r"window\.CET4_WORDS = (\[.*?\]);\n", data_js, re.S)
    check(m is not None, "web/data.js: cannot parse CET4_WORDS array")
    if m:
        web_entries = json.loads(m.group(1))
        check(len(web_entries) == len(entries), "web/data.js entry count mismatch")
        no_visual = [e.get("word") for e in web_entries if not e.get("visual")]
        check(not no_visual, f"web/data.js entries without visual emoji: {no_visual[:8]}")

    # Every mnemonic emoji must resolve to an embedded open-source Twemoji SVG data URI
    # (web/visuals/*.svg -> window.CET4_VISUALS in data.js), so cards show real pictures offline.
    import base64

    def _vis_key(emoji: str) -> str:
        return "-".join(f"{ord(ch):x}" for ch in emoji if ord(ch) != 0xFE0F)

    vm = re.search(r"window\.CET4_VISUALS = (\{.*?\});\n", data_js, re.S)
    check(vm is not None, "web/data.js: cannot parse CET4_VISUALS map")
    if vm and m:
        visuals = json.loads(vm.group(1))
        check(len(visuals) > 0, "web/data.js: CET4_VISUALS is empty")
        used = {_vis_key(e["visual"]) for e in web_entries}
        missing = sorted(used - set(visuals))
        check(not missing, f"web/data.js: emoji without embedded picture: {missing[:8]}")
        bad = []
        for key in used & set(visuals):
            uri = visuals[key]
            if not uri.startswith("data:image/svg+xml;base64,"):
                bad.append(key); continue
            try:
                svg = base64.b64decode(uri.split(",", 1)[1]).decode("utf-8")
            except Exception:
                bad.append(key); continue
            if "<svg" not in svg[:400]:
                bad.append(key)
        check(not bad, f"web/data.js: invalid embedded SVG data URI for: {sorted(bad)[:8]}")
        svg_files = {p.stem for p in (ROOT / "web" / "visuals").glob("*.svg")}
        check(used <= svg_files, f"web/visuals missing source SVG for: {sorted(used - svg_files)[:8]}")
        print(f"web pictures: {len(used)} unique Twemoji SVG assets embedded")

    # Badge colour categories and CLDR Chinese cue words (window.CET4_VISUAL_INFO).
    im = re.search(r"window\.CET4_VISUAL_INFO = (\{.*?\});\n", data_js, re.S)
    check(im is not None, "web/data.js: cannot parse CET4_VISUAL_INFO map")
    if im and vm and m:
        info = json.loads(im.group(1))
        used = {_vis_key(e["visual"]) for e in web_entries}
        check(set(info) == used, "web/data.js: CET4_VISUAL_INFO keys do not match embedded pictures")
        cats = {"nature", "animal", "food", "person", "mood", "body", "travel", "tech",
                "money", "law", "art", "home", "action", "symbol"}
        bad_info = [k for k, v in info.items()
                    if v.get("cat") not in cats or not isinstance(v.get("cue"), str) or not v["cue"].strip()]
        check(not bad_info, f"web/data.js: invalid badge/cue info for: {bad_info[:8]}")
        print(f"web badge styles: {len(info)} categorized pictures with Chinese cue words")

    # Single-file portable page: must be fully self-contained (no external script/stylesheet),
    # otherwise opening it from a zip archive or after copying only the .html breaks.
    standalone_path = ROOT / "web" / "standalone.html"
    check(standalone_path.exists(), "web/standalone.html missing (run build_dataset.py)")
    if standalone_path.exists():
        standalone = standalone_path.read_text(encoding="utf-8")
        check('window.CET4_WORDS = [' in standalone, "web/standalone.html missing embedded CET4_WORDS")
        check('window.CET4_VISUALS = {' in standalone, "web/standalone.html missing embedded CET4_VISUALS")
        check('window.CET4_VISUAL_INFO = {' in standalone, "web/standalone.html missing embedded CET4_VISUAL_INFO")
        check("data:image/svg+xml;base64," in standalone, "web/standalone.html missing embedded SVG pictures")
        check('src="./data.js"' not in standalone, "web/standalone.html must not reference external data.js")
        check(f'"total": {len(entries)}' in standalone or f'"total":{len(entries)}' in standalone,
              "web/standalone.html total mismatch")
        check(standalone.count("<script") == 2, "web/standalone.html should contain exactly two inline scripts")
        check(standalone.rstrip().endswith("</html>"), "web/standalone.html looks truncated")

    # Metadata consistency
    check(metadata["official_table"]["cet4_primary_rows"] == 4114, "official CET-4 row count metadata")
    check(metadata["official_table"]["cet6_starred_rows"] == 1263, "official CET-6 row count metadata")
    check(metadata["cet4_dataset"]["with_chinese_translation"] == len(entries),
          "every entry must have a Chinese translation")
    check(len(metadata["sources"]["official_syllabus"]["pdf_sha256"]) == 64,
          "missing PDF sha256")
    check(len(metadata["sources"]["ecdict"]["archive_sha256"]) == 64,
          "missing ECDICT archive sha256")

    # Regression guards for known extraction pitfalls.
    for bad in ("instalation", "-sation", "ise", "ld", "mou", "littre", "mettre"):
        check(bad not in words_lower, f"known non-standard form leaked into dataset: {bad!r}")
    check("instal(l)ation" in (DATA / "official_syllabus.json").read_text(encoding="utf-8"),
          "official form instal(l)ation should stay in provenance")

    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for err in errors[:50]:
            print(" -", err)
        return 1
    print(
        "OK: "
        f"{len(entries)} CET-4 entries ({core} core headwords + {len(entries) - core} derivative-only); "
        f"{len(official)} official rows (4114 CET-4 / 1263 CET-6); all exports and metadata are consistent."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
