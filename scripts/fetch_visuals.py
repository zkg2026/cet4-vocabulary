#!/usr/bin/env python3
"""Download the open-source Twemoji SVG artwork used as mnemonic pictures.

For every mnemonic emoji produced by ``scripts/visuals.py`` we fetch the matching
SVG from the Twemoji project (https://github.com/jdecked/twemoji, graphics licensed
under CC-BY 4.0) and store it under ``web/visuals/<codepoint-key>.svg``.

The download is a one-off maintenance step: the generated SVG files are committed
to the repository, so ``scripts/build_dataset.py`` stays completely offline and
reproducible. Re-run this script only when the emoji set changes::

    python scripts/fetch_visuals.py            # only fetch missing files
    python scripts/fetch_visuals.py --force    # re-download everything

Emoji -> Twemoji file name: lowercase hex code points joined with "-", with the
variation selector U+FE0F removed (e.g. "🍎" -> "1f34e.svg", "🧑‍🏫" -> "1f9d1-200d-1f3eb.svg").
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from visuals import build_visuals  # noqa: E402

CDN = "https://cdn.jsdelivr.net/gh/jdecked/twemoji@latest/assets/svg/{key}.svg"
RAW = "https://raw.githubusercontent.com/jdecked/twemoji/master/assets/svg/{key}.svg"
OUT_DIR = ROOT / "web" / "visuals"


def emoji_key(emoji: str) -> str:
    """Twemoji code point key: lowercase hex, "-" joined, U+FE0F removed."""
    return "-".join(f"{ord(ch):x}" for ch in emoji if ord(ch) != 0xFE0F)


def collect_keys() -> dict[str, list[str]]:
    """Return {key: [emoji, ...]} for every emoji used by the web bundle."""
    entries = json.loads((ROOT / "data" / "cet4_words.json").read_text(encoding="utf-8"))
    visual_map, _ = build_visuals(entries)
    keys: dict[str, list[str]] = {}
    for emoji in visual_map.values():
        keys.setdefault(emoji_key(emoji), []).append(emoji)
    return keys


def fetch(url: str, timeout: int = 20) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": "cet4-vocabulary/1.0 (+fetch_visuals.py)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError):
        return None


def is_svg(data: bytes) -> bool:
    return data.lstrip()[:4] in (b"<svg", b"<?xm") and b"<svg" in data[:400]


def download(key: str, force: bool, retries: int = 3) -> tuple[str, str]:
    dest = OUT_DIR / f"{key}.svg"
    if dest.exists() and not force:
        if is_svg(dest.read_bytes()):
            return key, "cached"
    for attempt in range(retries):
        # Some ZWJ sequences (e.g. health worker, pilot) only exist with a trailing
        # U+FE0F variation selector in the Twemoji file names.
        for candidate in (key, key + "-fe0f"):
            for template in (CDN, RAW):
                data = fetch(template.format(key=candidate))
                if data and is_svg(data):
                    dest.write_bytes(data)
                    return key, "downloaded"
        time.sleep(0.8 * (attempt + 1))
    return key, "failed"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="re-download existing files")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    keys = collect_keys()
    print(f"unique emoji: {len(keys)}")
    stats = {"cached": 0, "downloaded": 0, "failed": 0}
    failed: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(download, k, args.force) for k in sorted(keys)]
        for fut in concurrent.futures.as_completed(futures):
            key, status = fut.result()
            stats[status] += 1
            if status == "failed":
                failed.append(key)
    print(f"result: {stats}")
    if failed:
        print("failed keys:", ", ".join(sorted(failed)))
    manifest = {
        "project": "Twemoji (jdecked/twemoji)",
        "source": "https://github.com/jdecked/twemoji",
        "license": "CC-BY 4.0 (graphics), MIT (code)",
        "cdn": CDN.format(key="{key}"),
        "count": len(keys),
        "keys": sorted(keys),
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
