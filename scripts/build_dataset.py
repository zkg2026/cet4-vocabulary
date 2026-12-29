#!/usr/bin/env python3
"""Build the open CET-4 vocabulary dataset from primary sources.

Inputs (see docs/DATA_SOURCES.md):
  1. Official CET syllabus PDF (2016 revision), published by NEEA / CET Committee.
  2. ECDICT stardict.csv (MIT License, https://github.com/skywind3000/ECDICT).

Usage:
  python scripts/build_dataset.py --pdf sources/cet-syllabus-2016.pdf \
      --ecdict sources/stardict.csv --out .
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

try:
    import pymupdf
except ImportError:  # pragma: no cover
    try:
        import fitz as pymupdf  # type: ignore
    except ImportError:
        sys.exit("Please install build dependencies: pip install -r requirements-build.txt")

csv.field_size_limit(10**8)

OFFICIAL_URL = "https://cet.neea.edu.cn/res/Home/1704/55b02330ac17274664f06d9d3db8249d.pdf"
OFFICIAL_PAGE = "https://cet.neea.edu.cn/html1/folder/16113/1588-1.htm"
ECDICT_URL = "https://github.com/skywind3000/ECDICT"
ECDICT_COMMIT = "c1643ac0235c55445b07b0bbe551c0f26899afbc"

# PDF page indices (0-based): pages 21..149 of the PDF = printed pages 16..144.
VOCAB_FIRST_PAGE = 20
VOCAB_LAST_PAGE = 148
PDF_TO_PRINTED_OFFSET = 4

EXPECTED_ROWS = 5377
EXPECTED_CET4_ROWS = 4114
EXPECTED_CET6_ROWS = 1263

# Cells that the PDF encodes as two adjacent grid cells separated by a blank span.
# Verified visually against the original PDF.
SPLIT_CELL_OVERRIDES = {
    "advertisement/ad advertising": ["advertisement/ad", "advertising"],
    "esthetic/aesthetic esthetics/aesthetics": ["esthetic/aesthetic", "esthetics/aesthetics"],
    "inquiry/enquiry inquisitive": ["inquiry/enquiry", "inquisitive"],
    "refrigerator/fridge refrigeration": ["refrigerator/fridge", "refrigeration"],
    "standardize/-ise standardization/-sation": [
        "standardize/-ise",
        "standardization/-sation",
    ],
}

# Words printed with a visual word space that the PDF text layer stores without a space.
# Verified visually against the original PDF.
PHRASE_FIXES = {
    "accordingto": "according to",
    "oughtto": "ought to",
    "owingto": "owing to",
    "babyboom": "baby boom",
    "babyboomer": "baby boomer",
}

# Entries where ECDICT is missing, outdated, or gives a specialist homograph
# instead of the everyday CET-4 sense. These are project-maintained glosses.
_POS_TAGS = {
    "n.": ["n"], "v.": ["v"], "vt.": ["vt"], "vi.": ["vi"],
    "adj.": ["adj"], "adv.": ["adv"], "prep.": ["prep."], "conj.": ["conj."],
    "pron.": ["pron."], "num.": ["num"], "int.": ["int"], "art.": ["art"],
    "abbr.": ["abbr"],
}


def _manual(phonetic, pos, meaning, definition="", forms=None, tags=("n.",)):
    pos_clean = pos.strip()
    pos_list = []
    for token in re.split(r"\s*/\s*", pos_clean):
        for t in _POS_TAGS.get(token, []):
            if t not in pos_list:
                pos_list.append(t)
    return {
        "phonetic": phonetic,
        "phonetics": [phonetic] if phonetic else [],
        "pos": pos_list,
        "translations": [{"pos": pos_clean, "meaning": meaning}],
        "definitions": [{"pos": tags[0], "text": definition}] if definition else [],
        "forms": forms or {},
        "collins": None,
        "oxford_3000": False,
        "frequency": {"bnc": None, "contemporary": None},
        "ecdict_cet4": False,
        "ecdict_cet6": False,
        "source_note": "Project-maintained supplement (ECDICT entry missing or unsuitable for the CET-4 sense).",
    }


MANUAL_ENTRIES = {
    "a": _manual("/ə; eɪ/", "art.", "一（个）；每一（个）；任一（个）", tags=("art",)),
    "an": _manual("/ən; æn/", "art.", "一（个）；每一（个）；任一（个）", tags=("art",)),
    "app": _manual("/æp/", "n.", "应用程序；应用软件（application 的缩写）", "an application program, especially one for a mobile device"),
    "online": _manual("/ˌɒnˈlaɪn/", "adj. / adv.", "在线的；联网的；在线地", "connected to or available through a computer network"),
    "smartphone": _manual("/ˈsmɑːtfəʊn/", "n.", "智能手机", "a mobile phone with advanced computing features"),
    "blog": _manual("/blɒɡ/", "n. / v.", "博客；网络日志；写博客", "a personal website or web page on which an individual records opinions or diary entries", tags=("n",)),
    "email": _manual("/ˈiːmeɪl/", "n. / vt.", "电子邮件；给……发电子邮件", "a message distributed by electronic means from one computer user to one or more recipients", tags=("n",)),
    "download": _manual("/ˌdaʊnˈləʊd/", "v. / n.", "下载；下载的文件", "copy (data) from one computer system to another, typically over the internet", tags=("v",)),
    "laptop": _manual("/ˈlæptɒp/", "n.", "笔记本电脑；便携式电脑", "a portable microcomputer small enough to use on one's lap"),
    "cyberspace": _manual("/ˈsaɪbəspeɪs/", "n.", "网络空间；赛博空间", "the notional environment in which communication over computer networks occurs"),
    "air-conditioning": _manual("/ˈeə kəndɪʃənɪŋ/", "n.", "空调系统；空气调节", "a system for controlling the humidity, ventilation, and temperature in a building or vehicle"),
    "air-conditioner": _manual("/ˈeə kəndɪʃənə/", "n.", "空调；空气调节器", "an appliance for controlling the humidity, ventilation, and temperature in a room or vehicle"),
    "high-tech": _manual("/ˌhaɪ ˈtek/", "adj.", "高科技的；尖端技术的", "employing, requiring, or involved in high technology", tags=("adj",)),
    "knowhow": _manual("/ˈnəʊhaʊ/", "n.", "专门知识；专门技能；诀窍（常写作 know-how）", "the knowledge and skill required to do something correctly"),
    "jetlag": _manual("/ˈdʒetlæɡ/", "n.", "时差反应（常写作 jet lag）", "extreme tiredness and other physical effects felt by a person after a long flight across different time zones"),
    "hotdog": _manual("/ˈhɒtdɒɡ/", "n.", "热狗（常写作 hot dog）", "a frankfurter served in a long slit bun"),
    "freshman": _manual("/ˈfreʃmən/", "n.", "大学一年级新生；新手", "a first-year student at university or college", forms={"plural": "freshmen"}),
    "bbq": _manual("/ˈbɑːbɪkjuː/", "n. / v.", "烧烤；烧烤野餐；烧烤（barbecue 的缩写）", "a meal or gathering at which meat, fish, or other food is cooked out of doors", tags=("n",)),
    "axe": _manual("/æks/", "n. / vt.", "斧；斧头；大幅削减（人员、经费、计划等）", "a tool with a heavy bladed head mounted across a handle", forms={"plural": "axes"}),
    "tv": _manual("/ˌtiːˈviː/", "n.", "电视；电视机（television 的缩写）", "television", tags=("n",)),
    "coup d'état": _manual("/kuː deɪˈtɑː/", "n.", "政变", "a sudden and decisive change of government illegally or by force"),
}

POS_NORMALIZE = {
    "a.": "adj.",
    "adj.": "adj.",
    "ad.": "adv.",
    "adv.": "adv.",
    "interj.": "int.",
    "int.": "int.",
    "n.": "n.",
    "v.": "v.",
    "vt.": "vt.",
    "vi.": "vi.",
    "prep.": "prep.",
    "conj.": "conj.",
    "pron.": "pron.",
    "num.": "num.",
    "art.": "art.",
    "aux.": "aux.",
    "pl.": "pl.",
    "pref.": "pref.",
    "suf.": "suf.",
    "abbr.": "abbr.",
    "det.": "det.",
    "modal.": "modal.",
}

POS_RE = re.compile(
    r"^(vt\.vi\.|vt\.&vi\.|aux\.|vt\.|vi\.|v\.|n\.|adj\.|a\.|adv\.|ad\.|prep\.|conj\.|"
    r"pron\.|num\.|int\.|interj\.|art\.|pl\.|pref\.|suf\.|abbr\.|det\.|modal\.)\s*",
    re.IGNORECASE,
)
DOMAIN_RE = re.compile(r"^(?:\[([^\]]{1,12})\]|【([^】]{1,12})】)\s*")
BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")

FORM_KEYS = {
    "p": "past_tense",
    "d": "past_participle",
    "i": "present_participle",
    "3": "third_person_singular",
    "s": "plural",
    "r": "comparative",
    "t": "superlative",
}
COARSE_POS = {
    "n.": "n",
    "v.": "v",
    "vt.": "vt",
    "vi.": "vi",
    "adj.": "adj",
    "adv.": "adv",
    "prep.": "prep.",
    "conj.": "conj.",
    "pron.": "pron.",
    "num.": "num.",
    "int.": "int.",
    "art.": "art.",
    "aux.": "aux",
    "abbr.": "abbr",
    "pl.": "n",
    "det.": "det",
    "modal.": "modal",
    "pref.": "pref",
    "suf.": "suf",
}


# ---------------------------------------------------------------------------
# 1. Extract the official syllabus word table from the PDF
# ---------------------------------------------------------------------------

def norm_pdf_text(text: str) -> str:
    text = (
        text.replace("Ｇ", "-")
        .replace("\U001001b3", "'")
        .replace("★", "")
    )
    return unicodedata.normalize("NFKC", text)


def extract_official_rows(pdf_path: Path) -> list[dict]:
    """Return all official rows from printed pages 16-144.

    The table is a grid of 42 rows per page. Column 0 is the alphabetical
    headword (marked with a star for CET-6); following columns contain related
    / derived words belonging to the same word family. Superscript digits
    distinguish homographs (e.g. wind1, wind2).
    """
    doc = pymupdf.open(str(pdf_path))
    rows: list[dict] = []

    for pno in range(VOCAB_FIRST_PAGE, VOCAB_LAST_PAGE + 1):
        page = doc[pno]
        d = page.get_text("dict")
        line_items: list[dict] = []
        sup_spans: list[tuple[float, float, str]] = []

        for block in d["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    size = round(span["size"], 2)
                    x0, y0 = span["bbox"][0], span["bbox"][1]
                    if size == 5.34 and 65 < y0 < 684 and x0 < 500:
                        sup_spans.append(
                            (x0, span["origin"][1], unicodedata.normalize("NFKC", span["text"]))
                        )

                # Keep whitespace-only spans too: the PDF uses them to separate
                # adjacent grid cells that PyMuPDF groups into one line object.
                norm = [
                    s
                    for s in line["spans"]
                    if round(s["size"], 2) == 9.7
                    and 65 < s["bbox"][1] < 684
                    and s["bbox"][0] < 500
                ]
                if not norm:
                    continue
                text = norm_pdf_text("".join(s["text"] for s in norm)).strip()
                if not text:
                    continue
                letter_spans = [s for s in norm if s["text"].strip() and "★" not in s["text"]]
                if not letter_spans:
                    continue
                oy = sum(s["origin"][1] for s in letter_spans) / len(letter_spans)
                x0 = min(s["bbox"][0] for s in letter_spans)
                star = any("★" in s["text"] for s in line["spans"])
                line_items.append({"oy": oy, "x0": x0, "text": text, "star": star})

        # Group lines whose baselines differ only by punctuation kerning.
        line_items.sort(key=lambda z: z["oy"])
        groups: list[dict] = []
        for item in line_items:
            if groups and abs(item["oy"] - groups[-1]["oy"]) < 2.8:
                groups[-1]["items"].append(item)
            else:
                groups.append({"oy": item["oy"], "items": [item]})
        groups.sort(key=lambda g: g["oy"])

        # Column anchors of the five-column grid. A cell broken across several
        # PDF line objects (e.g. "fulfil(" + "l)", "mo(u)" + "ld") shares the
        # same nearest anchor and is merged back together.
        anchors = [81.0, 168.6, 250.8, 333.0, 415.2]

        def zone_of(x: float) -> int:
            return min(range(5), key=lambda i: abs(x - anchors[i]))

        page_rows: list[dict] = []
        for group in groups:
            items = sorted(group["items"], key=lambda z: z["x0"])
            star = any(i["star"] for i in items)
            zone_parts: dict[int, list[tuple[float, str]]] = collections.defaultdict(list)
            for item in items:
                text = item["text"]
                z = zone_of(item["x0"])
                if text in SPLIT_CELL_OVERRIDES:
                    for offset, part in enumerate(SPLIT_CELL_OVERRIDES[text]):
                        zone_parts[z + offset].append((item["x0"], PHRASE_FIXES.get(part, part)))
                else:
                    zone_parts[z].append((item["x0"], PHRASE_FIXES.get(text, text)))
            cells: list[str] = []
            cell_x0: list[float] = []
            cell_zones: list[int] = []
            for z in sorted(zone_parts):
                parts = sorted(zone_parts[z], key=lambda p: p[0])
                merged = WS_RE.sub(" ", "".join(p[1] for p in parts)).strip()
                if not merged:
                    continue
                cells.append(merged)
                cell_x0.append(parts[0][0])
                cell_zones.append(z)
            page_rows.append(
                {
                    "page_pdf": pno + 1,
                    "page_printed": pno + 1 - PDF_TO_PRINTED_OFFSET,
                    "star": star,
                    "cells": cells,
                    "cell_sups": [[] for _ in cells],
                    "_x0": cell_x0,
                    "_zones": cell_zones,
                    "_oy": group["oy"],
                }
            )

        # Attach superscripts (homograph numbers) to the cell in the same grid column.
        for sx, sy, st in sup_spans:
            if not st.strip():
                continue
            target_row = min(page_rows, key=lambda r: abs(r["_oy"] - sy - 4.5))
            sz = zone_of(sx)
            if sz in target_row["_zones"]:
                idx = target_row["_zones"].index(sz)
            else:
                candidates = [i for i, x in enumerate(target_row["_x0"]) if x <= sx + 1.0]
                idx = max(candidates, key=lambda i: target_row["_x0"][i]) if candidates else 0
            target_row["cell_sups"][idx].append(st.strip())

        for pr in page_rows:
            sups0 = [s for s in pr["cell_sups"][0] if s.isdigit()]
            homograph = int(sups0[0]) if sups0 else None
            pr.pop("_x0")
            pr.pop("_zones")
            pr.pop("_oy")
            pr["homograph_index"] = homograph
            rows.append(pr)

    # The last page contains leftover typesetter counters ("5418", "2551") in
    # the body font; they are not vocabulary entries.
    rows = [
        r
        for r in rows
        if not (r["page_pdf"] == 149 and all(c.isdigit() for c in r["cells"]))
    ]

    # Sanity checks against the verified extraction.
    assert len(rows) == EXPECTED_ROWS, f"expected {EXPECTED_ROWS} rows, got {len(rows)}"
    n_cet6 = sum(1 for r in rows if r["star"])
    assert n_cet6 == EXPECTED_CET6_ROWS, f"expected {EXPECTED_CET6_ROWS} starred rows, got {n_cet6}"
    assert len(rows) - n_cet6 == EXPECTED_CET4_ROWS
    assert all(len(r["cells"]) == len(r["cell_sups"]) for r in rows)
    return rows


# ---------------------------------------------------------------------------
# 2. Load ECDICT (MIT) and clean phonetics / senses / forms
# ---------------------------------------------------------------------------

def load_ecdict(csv_path: Path):
    meta: dict[str, dict] = {}
    bnc_best: dict[str, int] = {}

    def score(row: dict) -> int:
        s = 0
        if row.get("translation"):
            s += 4
        if row.get("definition"):
            s += 2
        if row.get("phonetic"):
            s += 1
        tags = (row.get("tag") or "").split()
        if "cet4" in tags:
            s += 2
        if "cet6" in tags:
            s += 1
        if row.get("bnc") not in ("", "0", None):
            s += 1
        return s

    with csv_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            w = (row.get("word") or "").strip().lower()
            if not w:
                continue
            b = row.get("bnc") or "0"
            if b.isdigit() and int(b) > 0:
                bnc_best[w] = min(bnc_best.get(w, 10**9), int(b))
            if not (row.get("translation") or row.get("definition")):
                continue
            old = meta.get(w)
            if old is None or score(row) > old["_score"]:
                meta[w] = {
                    "word": row["word"],
                    "phonetic": row.get("phonetic") or "",
                    "definition": row.get("definition") or "",
                    "translation": row.get("translation") or "",
                    "tag": row.get("tag") or "",
                    "collins": row.get("collins") or "",
                    "oxford": row.get("oxford") or "",
                    "bnc": row.get("bnc") or "",
                    "frq": row.get("frq") or "",
                    "exchange": row.get("exchange") or "",
                    "_score": score(row),
                }
    return meta, bnc_best


def strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn"
    )


def ecdict_lookup(word: str, meta: dict[str, dict]):
    """Look up a word with conservative spelling-variant fallbacks only."""
    wl = word.lower().strip()
    candidates = [wl]
    plain = strip_accents(wl)
    if plain != wl:
        candidates.append(plain)
    if "-" in wl:
        candidates.extend([wl.replace("-", " "), wl.replace("-", "")])
    if " " in wl:
        candidates.extend([wl.replace(" ", "-"), wl.replace(" ", "")])
    if wl.endswith("."):
        candidates.append(wl[:-1])
    for c in candidates:
        if c in meta:
            return meta[c], c
    return None, None


def clean_phonetic(raw: str) -> tuple[str, list[str]]:
    if not raw or not raw.strip():
        return "", []
    s = raw.strip()
    s = (
        s.replace("ә", "ə")  # Cyrillic schwa -> IPA schwa
        .replace("є", "ɛ")  # Cyrillic ie -> IPA open-mid front vowel
        .replace("^", "ɡ")  # legacy encoding for IPA script g
        .replace("\\", "")
    )
    s = s.replace("'", "ˈ").replace(":", "ː")
    # A comma directly followed by a sound marks secondary stress; ", " separates variants.
    s = re.sub(r",(?=\S)", "ˌ", s)
    # ECDICT uses "." both as a syllable boundary (әk.selә'reiʃәn) and, without a space,
    # as a separator between two pronunciations (ә'bju:s.ә'bju:z, bæθ.bɑ:θ, liv.laiv).
    # Treat "." as a pronunciation separator only when it sits between two stressed
    # segments, or when the entry carries no stress mark at all; a leading dot
    # (".tʃildrәn") is a compound boundary and is simply dropped below.
    if "." in s:
        has_stress = "'" in s
        pieces: list[str] = []
        last = 0
        for m in re.finditer(r"\.", s):
            i = m.start()
            before, after = s[:i], s[i + 1:]
            internal = bool(before.strip()) and bool(after.strip())
            if internal and (not has_stress or ("'" in before and "'" in after)):
                pieces.append(s[last:i])
                pieces.append(" | ")
                last = i + 1
        if pieces:
            pieces.append(s[last:])
            s = "".join(pieces)
    parts = re.split(r"\s*\|\s*|\s*[.;]\s+|,\s+", s)
    out: list[str] = []
    for part in parts:
        p = part.strip().strip("/").strip()
        p = p.replace(".", "")
        p = WS_RE.sub(" ", p)
        if not p or p.endswith("-"):
            continue
        out.append(f"/{p}/")
    out = list(dict.fromkeys(out))
    return (out[0] if out else ""), out


def normalize_pos_label(label: str) -> str:
    low = label.lower()
    if low == "vt.vi.":
        return "vt./vi."
    if low == "vt.&vi.":
        return "vt./vi."
    return POS_NORMALIZE.get(low, label)


def parse_chinese_senses(raw: str) -> list[dict]:
    if not raw:
        return []
    text = raw.replace("\\r", "").replace("\\n", "\n").replace("\\t", " ")
    text = BR_RE.sub("\n", text)
    lines = []
    for line in text.split("\n"):
        line = TAG_RE.sub("", line).strip()
        if line:
            lines.extend(x.strip() for x in re.split(r"\s*[;；]\s*", line) if x.strip())

    parsed: list[dict] = []
    for line in lines:
        domains: list[str] = []
        m = DOMAIN_RE.match(line)
        while m:
            domains.append(m.group(1) or m.group(2) or "")
            line = line[m.end() :].strip()
            m = DOMAIN_RE.match(line)
        if not line:
            continue
        pos = ""
        pm = POS_RE.match(line)
        if pm:
            pos = normalize_pos_label(pm.group(1))
            line = line[pm.end() :].strip()
        meaning = WS_RE.sub(" ", line).strip(" ,;；，。")
        if not meaning:
            continue
        parsed.append(
            {
                "pos": pos,
                "meaning": meaning,
                "domain": domains[0] if domains else "",
            }
        )

    # Prefer general, learner-oriented senses; drop surname-only glosses and
    # specialist domain glosses when general senses exist.
    general = [p for p in parsed if not p["domain"] and "人名" not in p["meaning"]]
    if not general:
        general = [p for p in parsed if not p["domain"]]
    if not general:
        general = parsed

    out: list[dict] = []
    seen = set()
    for p in general:
        key = (p["pos"], p["meaning"])
        if key in seen:
            continue
        seen.add(key)
        out.append({"pos": p["pos"], "meaning": p["meaning"]})
    return out


WORDNET_POS = {"n.": "n", "v.": "v", "a.": "adj", "s.": "adj", "r.": "adv"}


def parse_definitions(raw: str) -> list[dict]:
    if not raw:
        return []
    text = raw.replace("\\n", "\n")
    out: list[dict] = []
    for line in text.split("\n"):
        line = TAG_RE.sub("", line).strip()
        if not line:
            continue
        m = re.match(r"^(n\.|v\.|a\.|s\.|r\.)\s*(.+)$", line)
        if m:
            pos = WORDNET_POS[m.group(1)]
            body = m.group(2).strip()
        else:
            pos, body = "", line
        body = WS_RE.sub(" ", body).strip()
        if body:
            out.append({"pos": pos, "text": body})
    return out[:8]


def parse_forms(exchange: str) -> dict[str, str]:
    forms: dict[str, str] = {}
    if not exchange:
        return forms
    for item in exchange.split("/"):
        if ":" not in item:
            continue
        k, v = item.split(":", 1)
        if k in FORM_KEYS and v.strip():
            forms.setdefault(FORM_KEYS[k], v.strip())
    return forms


def parse_int(value: str):
    value = (value or "").strip()
    return int(value) if value.isdigit() and int(value) > 0 else None


def build_sense_record(word: str, meta: dict[str, dict], bnc_best: dict[str, int]):
    if word.lower() in MANUAL_ENTRIES:
        return dict(MANUAL_ENTRIES[word.lower()])
    row, _ = ecdict_lookup(word, meta)
    if row is None:
        return None
    phonetic, phonetics = clean_phonetic(row["phonetic"])
    translations = parse_chinese_senses(row["translation"])
    definitions = parse_definitions(row["definition"])
    pos_tags: list[str] = []
    for item in translations:
        label = item["pos"]
        if not label:
            continue
        for part in re.split(r"[/&]", label):
            part = part.strip()
            tag = COARSE_POS.get(part, part.rstrip("."))
            if tag and tag not in pos_tags:
                pos_tags.append(tag)
    if not pos_tags:
        for item in definitions:
            if item["pos"] and item["pos"] not in pos_tags:
                pos_tags.append(item["pos"])
    tags = set(row["tag"].split())
    collins = parse_int(row["collins"])
    return {
        "phonetic": phonetic,
        "phonetics": phonetics,
        "translations": translations,
        "definitions": definitions,
        "pos": pos_tags,
        "forms": parse_forms(row["exchange"]),
        "collins": collins,
        "oxford_3000": row["oxford"] == "1",
        "frequency": {
            "bnc": bnc_best.get(word.lower()) or parse_int(row["bnc"]),
            "contemporary": parse_int(row["frq"]),
        },
        "ecdict_cet4": "cet4" in tags,
        "ecdict_cet6": "cet6" in tags,
    }


# ---------------------------------------------------------------------------
# 3. Expand official spelling notation
# ---------------------------------------------------------------------------

def paren_expand(text: str) -> list[str]:
    """Expand optional parenthetical spellings: labo(u)r -> labor, labour."""
    m = re.search(r"\(([^()]*)\)", text)
    if not m:
        return [text]
    if text == "coup(d'état)":
        return ["coup", "coup d'état"]
    before, inner, after = text[: m.start()], m.group(1), text[m.end() :]
    out = paren_expand(before + after) + paren_expand(before + inner + after)
    return list(dict.fromkeys(out))


def split_slash(text: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    cur = ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "/" and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def expand_cell(raw: str, meta: dict[str, dict], bnc_best: dict[str, int]) -> tuple[list[str], list[str]]:
    """Expand one official cell into dictionary-valid forms.

    Returns (valid_forms, all_forms). Non-standard intermediate spellings
    (e.g. "instalation" from official "instal(l)ation") stay in all_forms for
    provenance but are not emitted as standalone vocabulary entries.
    """
    parts = split_slash(raw)
    if len(parts) == 1:
        all_forms = paren_expand(parts[0])
    elif len(parts) == 2:
        left, right = parts
        if raw == "sober/-re":
            # Official PDF prints "sober/-re" (probably a typo for somber/-bre).
            # Conservatively emit only "sober" rather than inventing a variant.
            all_forms = ["sober"]
        elif raw == "Celsius/-cius":
            all_forms = ["Celsius", "celsius"]
        elif right.startswith("-"):
            base = paren_expand(left)[0]
            suffix = right[1:]
            # Prefer the longest valid prefix among spellings attested in BNC;
            # this rejects obscure homographs such as "littre"/"mettre" while
            # still allowing rare British variants (globalise) when no
            # corpus-attested alternative exists.
            cands_bnc = []
            cands_all = []
            for k in range(1, len(base) + 1):
                cand = (base[:k] + suffix).lower()
                if cand in meta:
                    cands_all.append(k)
                    if bnc_best.get(cand, 0) > 0:
                        cands_bnc.append(k)
            best_k = max(cands_bnc) if cands_bnc else (max(cands_all) if cands_all else None)
            if best_k is None:
                all_forms = paren_expand(left)
            else:
                variant = base[:best_k] + suffix
                all_forms = list(dict.fromkeys(paren_expand(left) + [variant]))
        else:
            out: list[str] = []
            for l in paren_expand(left):
                for r in paren_expand(right):
                    out.extend([l, r])
            all_forms = list(dict.fromkeys(out))
    else:
        out = []
        for p in parts:
            out.extend(expand_cell(p, meta, bnc_best)[1])
        all_forms = list(dict.fromkeys(out))

    valid = []
    for form in all_forms:
        form = WS_RE.sub(" ", form).strip()
        if not form or "(" in form or ")" in form or form.startswith("/"):
            continue
        if form.lower() in MANUAL_ENTRIES or ecdict_lookup(form, meta)[0] is not None:
            valid.append(form)
    return list(dict.fromkeys(valid)), all_forms


# ---------------------------------------------------------------------------
# 4. Assemble dataset
# ---------------------------------------------------------------------------

def ascii_slug(text: str) -> str:
    text = strip_accents(text.lower())
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "entry"


def entry_to_text(entry: dict) -> str:
    if entry["translations"]:
        return "；".join(
            f"{t['pos']} {t['meaning']}".strip() for t in entry["translations"]
        )
    return ""


def build(args):
    out_dir = Path(args.out).resolve()
    pdf_path = Path(args.pdf).resolve()
    ecdict_path = Path(args.ecdict).resolve()

    print("[1/5] Extracting official syllabus rows from PDF ...")
    official_rows = extract_official_rows(pdf_path)
    print(f"      {len(official_rows)} rows: {sum(not r['star'] for r in official_rows)} CET-4, "
          f"{sum(r['star'] for r in official_rows)} CET-6 (starred)")

    print("[2/5] Loading ECDICT (MIT) ...")
    meta, bnc_best = load_ecdict(ecdict_path)
    print(f"      {len(meta):,} usable ECDICT records")

    print("[3/5] Expanding official spellings and merging senses ...")
    official_entries = []
    cet4_accum: dict[str, dict] = {}
    cet6_accum: dict[str, dict] = {}
    anomaly_notes = []

    def accumulate(accum, key, display, role, raw, row, family_head=None, related_keys=None):
        item = accum.setdefault(
            key,
            {
                "forms_seen": collections.Counter(),
                "roles": set(),
                "official_forms": [],
                "homograph_indices": [],
                "pages": [],
                "family_heads": [],
                "related_keys": set(),
                "raw_related": set(),
            },
        )
        item["forms_seen"][display] += 1
        item["roles"].add(role)
        if raw not in item["official_forms"]:
            item["official_forms"].append(raw)
        if row["page_printed"] not in item["pages"]:
            item["pages"].append(row["page_printed"])
        if role == "headword" and row.get("homograph_index") is not None:
            if row["homograph_index"] not in item["homograph_indices"]:
                item["homograph_indices"].append(row["homograph_index"])
        if family_head and family_head not in item["family_heads"]:
            item["family_heads"].append(family_head)
        if related_keys:
            item["related_keys"].update(related_keys)

    for idx, row in enumerate(official_rows, start=1):
        raw_cells = row["cells"]
        cells_valid = []
        cells_all = []
        for raw in raw_cells:
            valid, all_forms = expand_cell(raw, meta, bnc_best)
            cells_valid.append(valid)
            cells_all.append(all_forms)
            dropped = [f for f in all_forms if f not in valid]
            if dropped:
                anomaly_notes.append(
                    {"page": row["page_printed"], "raw": raw, "kept": valid, "not_emitted": dropped}
                )

        primary_valid = cells_valid[0]
        related_valid = [f for cell in cells_valid[1:] for f in cell]
        official_entries.append(
            {
                "id": f"official-{idx:04d}",
                "page_printed": row["page_printed"],
                "page_pdf": row["page_pdf"],
                "level": "cet6" if row["star"] else "cet4",
                "starred": bool(row["star"]),
                "homograph_index": row.get("homograph_index"),
                "primary_raw": raw_cells[0],
                "primary_forms": primary_valid,
                "related_raw": raw_cells[1:],
                "related_forms": related_valid,
                "related_forms_by_cell": [
                    {"raw": raw, "forms": valid}
                    for raw, valid in zip(raw_cells[1:], cells_valid[1:])
                ],
                "all_raw": raw_cells,
                "all_forms": cells_all,
            }
        )

        if row["star"]:
            for form in primary_valid:
                accumulate(cet6_accum, form.lower(), form, "headword", raw_cells[0], row)
            for cell_idx, valid in enumerate(cells_valid[1:], start=1):
                for form in valid:
                    accumulate(
                        cet6_accum,
                        form.lower(),
                        form,
                        "derivative",
                        raw_cells[cell_idx],
                        row,
                        family_head=raw_cells[0],
                        related_keys={f.lower() for f in primary_valid + related_valid if f != form},
                    )
            continue

        family_keys = {f.lower() for f in primary_valid + related_valid}
        for form in primary_valid:
            key = form.lower()
            accumulate(
                cet4_accum,
                key,
                form,
                "headword",
                raw_cells[0],
                row,
                family_head=raw_cells[0],
                related_keys=family_keys - {key},
            )
        for cell_idx, valid in enumerate(cells_valid[1:], start=1):
            for form in valid:
                key = form.lower()
                accumulate(
                    cet4_accum,
                    key,
                    form,
                    "derivative",
                    raw_cells[cell_idx],
                    row,
                    family_head=raw_cells[0],
                    related_keys=family_keys - {key},
                )

    # Canonical display form: prefer the lower-case spelling if the official
    # list actually contains it (e.g. "biblical" from "Biblical/biblical"),
    # otherwise keep the official capitalisation (e.g. "April").
    def choose_display(key: str, forms_seen: collections.Counter) -> str:
        if key in forms_seen:
            return key
        return sorted(forms_seen.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]

    display_map = {
        key: choose_display(key, acc["forms_seen"]) for key, acc in cet4_accum.items()
    }

    # Assign stable, ASCII-safe ids.
    used_slugs: dict[str, int] = {}
    entries: list[dict] = []
    missing_meta = []
    for key in sorted(cet4_accum, key=lambda k: (strip_accents(k), k)):
        acc = cet4_accum[key]
        word = display_map[key]
        sense = build_sense_record(word, meta, bnc_best)
        if sense is None:
            missing_meta.append(word)
            continue
        slug = ascii_slug(word)
        if slug in used_slugs:
            used_slugs[slug] += 1
            slug = f"{slug}-{used_slugs[slug]}"
        else:
            used_slugs[slug] = 1

        roles = acc["roles"]
        if "headword" in roles and "derivative" in roles:
            role = "headword+derivative"
        elif "headword" in roles:
            role = "headword"
        else:
            role = "derivative"

        related = sorted(
            (display_map[k] for k in acc["related_keys"] if k in display_map),
            key=lambda w: (strip_accents(w.lower()), w),
        )
        cet6_head = key in cet6_accum and "headword" in cet6_accum[key]["roles"]
        cet6_family = key in cet6_accum
        entry = {
            "id": slug,
            "word": word,
            "word_lower": key,
            "phonetic": sense["phonetic"],
            "phonetics": sense["phonetics"],
            "pos": sense.get("pos", []),
            "translations": sense["translations"],
            "definitions": sense["definitions"],
            "forms": sense["forms"],
            "collins": sense["collins"],
            "oxford_3000": sense["oxford_3000"],
            "frequency": sense["frequency"],
            "syllabus": {
                "level": "cet4",
                "role": role,
                "is_core_headword": "headword" in roles,
                "official_forms": acc["official_forms"],
                "homograph_indices": sorted(acc["homograph_indices"]),
                "family_heads": acc["family_heads"],
                "related_words": related,
                "pages": sorted(acc["pages"]),
            },
            "also_cet6_headword": cet6_head,
            "also_in_cet6_family": cet6_family,
            "ecdict_cet4_tag": sense.get("ecdict_cet4", False),
            "ecdict_cet6_tag": sense.get("ecdict_cet6", False),
        }
        if "source_note" in sense:
            entry["source_note"] = sense["source_note"]
        entries.append(entry)

    if missing_meta:
        raise SystemExit(f"Missing dictionary metadata for: {missing_meta}")

    # Bonus: starred CET-6 headwords (not part of the CET-4 dataset).
    cet6_words = []
    for key in sorted(cet6_accum, key=lambda k: (strip_accents(k), k)):
        acc = cet6_accum[key]
        if "headword" in acc["roles"]:
            cet6_words.append(
                {
                    "word": display_map.get(key, choose_display(key, acc["forms_seen"])),
                    "official_forms": acc["official_forms"],
                    "homograph_indices": sorted(acc["homograph_indices"]),
                    "pages": sorted(acc["pages"]),
                    "related_words": sorted(
                        {display_map.get(k, k) for k in acc["related_keys"] if k in cet4_accum},
                        key=lambda w: w.lower(),
                    ),
                }
            )

    print(f"      CET-4 entries: {len(entries)} "
          f"(core headwords: {sum(e['syllabus']['is_core_headword'] for e in entries)}, "
          f"derivative-only: {sum(e['syllabus']['role'] == 'derivative' for e in entries)})")
    print(f"      Starred CET-6 headwords (bonus): {len(cet6_words)}")

    # ------------------------------------------------------------------
    # 5. Write data files
    # ------------------------------------------------------------------
    print("[4/5] Writing JSON / JSONL / CSV / TXT / Anki / Markdown / web data ...")
    data_dir = out_dir / "data"
    by_letter_dir = data_dir / "by_letter"
    wordlists_dir = out_dir / "wordlists"
    web_dir = out_dir / "web"
    for d in (data_dir, by_letter_dir, wordlists_dir, web_dir):
        d.mkdir(parents=True, exist_ok=True)

    def dump_json(path: Path, obj, indent=None):
        with path.open("w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=indent)
            f.write("\n")

    dump_json(data_dir / "cet4_words.json", entries, indent=2)

    with (data_dir / "cet4_words.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")

    # CSV (flat, spreadsheet-friendly)
    csv_fields = [
        "id", "word", "phonetic", "pos", "translations", "definitions", "forms",
        "collins", "oxford_3000", "bnc_rank", "contemporary_rank", "role",
        "is_core_headword", "official_forms", "homograph_indices", "related_words",
        "also_cet6_headword", "ecdict_cet4_tag", "ecdict_cet6_tag", "pages",
    ]
    with (data_dir / "cet4_words.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for e in entries:
            writer.writerow(
                {
                    "id": e["id"],
                    "word": e["word"],
                    "phonetic": e["phonetic"],
                    "pos": "/".join(e["pos"]),
                    "translations": entry_to_text(e),
                    "definitions": " | ".join(d["text"] for d in e["definitions"]),
                    "forms": "; ".join(f"{k}={v}" for k, v in e["forms"].items()),
                    "collins": e["collins"] or "",
                    "oxford_3000": "true" if e["oxford_3000"] else "false",
                    "bnc_rank": e["frequency"]["bnc"] or "",
                    "contemporary_rank": e["frequency"]["contemporary"] or "",
                    "role": e["syllabus"]["role"],
                    "is_core_headword": "true" if e["syllabus"]["is_core_headword"] else "false",
                    "official_forms": " | ".join(e["syllabus"]["official_forms"]),
                    "homograph_indices": ",".join(str(x) for x in e["syllabus"]["homograph_indices"]),
                    "related_words": " | ".join(e["syllabus"]["related_words"]),
                    "also_cet6_headword": "true" if e["also_cet6_headword"] else "false",
                    "ecdict_cet4_tag": "true" if e["ecdict_cet4_tag"] else "false",
                    "ecdict_cet6_tag": "true" if e["ecdict_cet6_tag"] else "false",
                    "pages": ",".join(str(x) for x in e["syllabus"]["pages"]),
                }
            )

    core_words = [e["word"] for e in entries if e["syllabus"]["is_core_headword"]]
    all_words = [e["word"] for e in entries]
    (data_dir / "cet4_headwords.txt").write_text("\n".join(core_words) + "\n", encoding="utf-8")
    (data_dir / "cet4_words.txt").write_text("\n".join(all_words) + "\n", encoding="utf-8")
    with (data_dir / "cet4_words.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("word\tphonetic\tpos\tchinese\tenglish\trole\n")
        for e in entries:
            f.write(
                "\t".join(
                    [
                        e["word"],
                        e["phonetic"],
                        "/".join(e["pos"]),
                        entry_to_text(e),
                        " | ".join(d["text"] for d in e["definitions"][:3]),
                        e["syllabus"]["role"],
                    ]
                )
                + "\n"
            )

    # Anki TSV: Front<TAB>Back<TAB>Tags (import as Basic, 3 fields, allow HTML).
    with (data_dir / "cet4_anki.tsv").open("w", encoding="utf-8", newline="\n") as f:
        for e in entries:
            back_parts = []
            if e["phonetic"]:
                back_parts.append(e["phonetic"])
            back_parts.append("<br>".join(
                f"<b>{t['pos']}</b> {t['meaning']}" if t["pos"] else t["meaning"]
                for t in e["translations"]
            ))
            if e["definitions"]:
                back_parts.append("<br>".join(
                    f"{d['pos']}. {d['text']}" if d["pos"] else d["text"]
                    for d in e["definitions"][:2]
                ))
            if e["forms"]:
                back_parts.append("；".join(f"{k}: {v}" for k, v in e["forms"].items()))
            tags = "cet4::core" if e["syllabus"]["is_core_headword"] else "cet4::derivative"
            f.write(f"{e['word']}\t{'<br>'.join(back_parts)}\t{tags}\n")

    # Bonus: starred CET-6 headwords
    dump_json(data_dir / "cet6_starred_headwords.json", cet6_words, indent=2)
    (data_dir / "cet6_starred_headwords.txt").write_text(
        "\n".join(w["word"] for w in cet6_words) + "\n", encoding="utf-8"
    )

    # Full official table (including CET-6 starred rows) for provenance.
    dump_json(data_dir / "official_syllabus.json", official_entries, indent=2)

    # By-letter slices
    letter_groups: dict[str, list[dict]] = collections.defaultdict(list)
    for e in entries:
        first = strip_accents(e["word_lower"])[:1]
        letter_groups[first if "a" <= first <= "z" else "other"].append(e)
    manifest_letters = []
    for letter in sorted(letter_groups):
        fname = f"{letter}.json"
        dump_json(by_letter_dir / fname, letter_groups[letter])
        manifest_letters.append(
            {
                "letter": letter.upper(),
                "file": f"by_letter/{fname}",
                "count": len(letter_groups[letter]),
            }
        )
    dump_json(data_dir / "by_letter" / "manifest.json", {"letters": manifest_letters}, indent=2)

    # Human-readable Markdown word lists (one file per letter)
    for letter in sorted(letter_groups):
        lines = [
            f"# {letter.upper()} — CET-4 词汇表",
            "",
            f"共 **{len(letter_groups[letter])}** 个词条（含核心词与大纲派生词）。",
            "",
            "| 单词 | 音标 | 词性与中文释义 | 类型 |",
            "| --- | --- | --- | --- |",
        ]
        for e in letter_groups[letter]:
            meaning = entry_to_text(e).replace("|", "\\|")
            lines.append(
                f"| **{e['word']}** | {e['phonetic']} | {meaning} | "
                f"{'核心词' if e['syllabus']['is_core_headword'] else '派生词'} |"
            )
        (wordlists_dir / f"{letter.upper()}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Index for wordlists
    idx_lines = [
        "# CET-4 词汇表（按字母）",
        "",
        "| 字母 | 词条数 | 核心词 | 派生词 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for m in manifest_letters:
        es = letter_groups[m["letter"].lower()]
        core = sum(1 for e in es if e["syllabus"]["is_core_headword"])
        idx_lines.append(f"| [{m['letter']}]({m['letter']}.md) | {len(es)} | {core} | {len(es) - core} |")
    (wordlists_dir / "README.md").write_text("\n".join(idx_lines) + "\n", encoding="utf-8")

    # Web data.js (works offline with file:// via <script src>)
    meta_summary = {
        "name": "CET-4 Open Vocabulary",
        "version": "1.0.0",
        "total": len(entries),
        "core": len(core_words),
        "derivative_only": len(entries) - len(core_words),
    }
    # One mnemonic emoji per entry (deterministic, offline; see scripts/visuals.py).
    # Only the web bundle carries the `visual` field, so the core data schema stays unchanged.
    from visuals import build_visuals
    import visual_style as visual_style

    visual_map, visual_stats = build_visuals(entries)
    web_entries = [dict(e, visual=visual_map[e["id"]]) for e in entries]
    print(f"      mnemonic pictures attached to {len(web_entries)} entries: {visual_stats}")

    # Open-source Twemoji SVG artwork (CC-BY 4.0) for every mnemonic emoji, embedded as
    # data URIs so the web bundle renders real pictures completely offline.
    import base64

    visual_dir = web_dir / "visuals"
    visual_assets: dict[str, str] = {}
    for svg_path in sorted(visual_dir.glob("*.svg")):
        visual_assets[svg_path.stem] = (
            "data:image/svg+xml;base64," + base64.b64encode(svg_path.read_bytes()).decode("ascii")
        )
    emoji_by_key = {visual_style.emoji_key(v): v for v in visual_map.values()}
    used_keys = sorted(emoji_by_key)
    missing_assets = sorted(set(used_keys) - set(visual_assets))
    if missing_assets:
        raise SystemExit(
            "missing Twemoji SVG files for: " + ", ".join(missing_assets)
            + " (run: python scripts/fetch_visuals.py)"
        )
    visual_assets = {k: visual_assets[k] for k in used_keys}
    cue_map = visual_style.cues()
    visual_info = {
        k: {"cue": cue_map.get(k, ""), "cat": visual_style.emoji_category(emoji_by_key[k])}
        for k in used_keys
    }
    print(f"      twemoji pictures embedded: {len(visual_assets)} SVG assets, {len(visual_info)} badge styles")

    with (web_dir / "data.js").open("w", encoding="utf-8", newline="\n") as f:
        f.write("// Generated by scripts/build_dataset.py. Do not edit by hand.\n")
        f.write("window.CET4_META = " + json.dumps(meta_summary, ensure_ascii=False) + ";\n")
        f.write("window.CET4_VISUALS = " + json.dumps(visual_assets, ensure_ascii=False, separators=(",", ":")) + ";\n")
        f.write("window.CET4_VISUAL_INFO = " + json.dumps(visual_info, ensure_ascii=False, separators=(",", ":")) + ";\n")
        f.write("window.CET4_WORDS = " + json.dumps(web_entries, ensure_ascii=False, separators=(",", ":")) + ";\n")

    # Single-file portable build: inline data.js into index.html so the page works when
    # opened straight from disk, a zip archive, a chat attachment or a USB stick
    # (browsers cannot resolve <script src> inside a zip, which breaks the multi-file page).
    index_path = web_dir / "index.html"
    if index_path.exists():
        index_html = index_path.read_text(encoding="utf-8")
        marker = '<script src="./data.js"></script>'
        if marker in index_html:
            inline_js = (web_dir / "data.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
            standalone_html = index_html.replace(
                marker,
                "<!-- Single-file build: the full dataset is embedded below; no external files are needed. -->\n"
                "  <script>\n" + inline_js + "  </script>",
            )
            with (web_dir / "standalone.html").open("w", encoding="utf-8", newline="\n") as f:
                f.write(standalone_html)
            print("      web/standalone.html written (single-file offline page)")

    # Metadata / manifest
    with_phonetic = sum(1 for e in entries if e["phonetic"])
    with_trans = sum(1 for e in entries if e["translations"])
    with_defs = sum(1 for e in entries if e["definitions"])
    homograph_groups = sum(1 for r in official_rows if r.get("homograph_index") == 1)
    manifest = {
        "schema_version": "1.0.0",
        "name": "CET-4 Open Vocabulary / 开源大学英语四级词汇库",
        "generated_on": args.date or dt.date.today().isoformat(),
        "license": "MIT (code and dataset); see LICENSE and docs/THIRD_PARTY_NOTICES.md",
        "sources": {
            "official_syllabus": {
                "title": "全国大学英语四、六级考试大纲（2016年修订版）",
                "publisher": "全国大学英语四、六级考试委员会 / 教育部教育考试院",
                "page": OFFICIAL_PAGE,
                "pdf_url": OFFICIAL_URL,
                "pdf_sha256": args.pdf_sha256 or sha256_file(pdf_path),
                "vocab_printed_pages": "16-144",
                "vocab_pdf_pages": "21-149",
            },
            "ecdict": {
                "url": ECDICT_URL,
                "license": "MIT",
                "commit": ECDICT_COMMIT,
                "archive_sha256": args.ecdict_sha256,
                "note": "stardict.csv extracted from stardict.7z",
            },
        },
        "official_table": {
            "rows_extracted": len(official_rows),
            "cet4_primary_rows": sum(1 for r in official_rows if not r["star"]),
            "cet6_starred_rows": sum(1 for r in official_rows if r["star"]),
            "rows_per_full_page": 42,
            "full_pages": 128,
            "last_page_rows": 1,
            "stated_total_in_preface": 5418,
            "homograph_groups": homograph_groups,
            "note": (
                "The preface states 5418 entries, but the actual table grid contains "
                "42 rows x 128 pages + 1 row = 5377 headword rows. See docs/DATA_SOURCES.md."
            ),
        },
        "cet4_dataset": {
            "total_words": len(entries),
            "core_headwords": len(core_words),
            "derivative_only": len(entries) - len(core_words),
            "headword_and_derivative": sum(1 for e in entries if e["syllabus"]["role"] == "headword+derivative"),
            "with_phonetic": with_phonetic,
            "with_chinese_translation": with_trans,
            "with_english_definition": with_defs,
            "also_cet6_headword": sum(1 for e in entries if e["also_cet6_headword"]),
            "ecdict_cet4_tag": sum(1 for e in entries if e["ecdict_cet4_tag"]),
            "ecdict_cet6_tag": sum(1 for e in entries if e["ecdict_cet6_tag"]),
            "bonus_cet6_starred_headwords": len(cet6_words),
        },
        "visuals": {
            "generator": "scripts/visuals.py",
            "artwork_fetcher": "scripts/fetch_visuals.py",
            "field": "visual (emoji key) + window.CET4_VISUALS (SVG data URI) + window.CET4_VISUAL_INFO (cue/badge category), web bundle only: web/data.js / web/standalone.html",
            "entries_with_visual": sum(1 for e in web_entries if e.get("visual")),
            "unique_emoji": len(used_keys),
            "svg_assets_embedded": len(visual_assets),
            "sources": visual_stats,
            "categories": dict(sorted(collections.Counter(v["cat"] for v in visual_info.values()).items())),
            "cue_source": {
                "project": "Unicode CLDR Chinese Annotations",
                "repository": "https://github.com/unicode-org/cldr-json",
                "license": "Unicode License (data)",
                "file": "scripts/visual_cues.json",
            },
            "artwork": {
                "project": "Twemoji",
                "repository": "https://github.com/jdecked/twemoji",
                "license": "CC-BY 4.0 (graphics)",
                "files": "web/visuals/*.svg",
            },
        },
        "files": {
            "json": "data/cet4_words.json",
            "jsonl": "data/cet4_words.jsonl",
            "csv": "data/cet4_words.csv",
            "tsv": "data/cet4_words.tsv",
            "anki": "data/cet4_anki.tsv",
            "headwords_txt": "data/cet4_headwords.txt",
            "words_txt": "data/cet4_words.txt",
            "official_syllabus": "data/official_syllabus.json",
            "by_letter": "data/by_letter/",
            "markdown_wordlists": "wordlists/",
            "offline_search": "web/index.html",
            "offline_search_standalone": "web/standalone.html",
        },
        "build_notes": anomaly_notes,
    }
    dump_json(data_dir / "metadata.json", manifest, indent=2)
    print("[5/5] Done.")
    print(json.dumps(manifest["cet4_dataset"], ensure_ascii=False, indent=2))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True, help="Path to the official 2016 CET syllabus PDF")
    ap.add_argument("--ecdict", required=True, help="Path to ECDICT stardict.csv")
    ap.add_argument("--out", default=".", help="Repository root to write data into")
    ap.add_argument("--date", default="", help="Override generated_on date (YYYY-MM-DD)")
    ap.add_argument("--pdf-sha256", default="")
    ap.add_argument("--ecdict-sha256", default="")
    args = ap.parse_args()
    build(args)


if __name__ == "__main__":
    main()
