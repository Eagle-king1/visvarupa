"""Fetch Gaṇeśa Purāṇa and Devī Bhāgavata Purāṇa from Sanskrit Wikisource with pinned revisions."""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://sa.wikisource.org/w/api.php"
HEADERS = {"User-Agent": "VisvarupaContributor/1.0 (https://github.com/Eagle-king1/visvarupa)"}

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_CH_NUM_RE = re.compile(r"अध्यायः\s*([०-९0-9]+)")
_VERSE_MARK_RE = re.compile(r"(?:॥|\|\||।।)\s*([०-९0-9]+(?:[.\-][०-९0-9]+)*)\s*(?:॥|\|\||।।)")


def api_get(params: dict[str, str]) -> dict:
    url = f"{API}?{urllib.parse.urlencode(params)}"
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            if attempt == 4:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("unreachable")


def list_allpages(prefix: str) -> list[str]:
    titles: list[str] = []
    apcontinue = ""
    while True:
        params = {"action": "query", "list": "allpages", "apprefix": prefix, "aplimit": "500", "format": "json"}
        if apcontinue:
            params["apcontinue"] = apcontinue
        data = api_get(params)
        titles.extend(p["title"] for p in data["query"]["allpages"])
        if "continue" in data:
            apcontinue = data["continue"]["apcontinue"]
        else:
            break
    return titles


def fetch_revisions(titles: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i in range(0, len(titles), 10):
        batch = titles[i : i + 10]
        data = api_get(
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "revisions",
                "rvprop": "ids|timestamp|content",
                "rvslots": "main",
                "format": "json",
            }
        )
        for page in data["query"]["pages"].values():
            revs = page.get("revisions") or []
            if not revs:
                continue
            rev = revs[0]
            text = rev["slots"]["main"]["*"]
            out[page["title"]] = {
                "pageid": page["pageid"],
                "revid": rev["revid"],
                "timestamp": rev["timestamp"],
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "text": text,
            }
        time.sleep(0.15)
    return out


def normalize_chapter_markers(text: str, top_num: int, ch_num: int) -> str:
    text = re.sub(r"\{\{header\b.*?\}\}", "", text, flags=re.DOTALL)
    text = re.sub(r"\[\[Category:[^\]]+\]\]|\[\[वर्गः:[^\]]+\]\]", "", text)
    seq = 0

    def _repl(m: re.Match[str]) -> str:
        nonlocal seq
        raw_num = m.group(1).translate(_DEV_DIGITS).replace("-", ".")
        parts = [int(p) for p in raw_num.split(".") if p.isdigit()]
        if len(parts) == 1:
            shloka = parts[0]
        elif len(parts) >= 2:
            shloka = parts[-1]
        else:
            seq += 1
            shloka = seq
        if shloka <= 0:
            seq += 1
            shloka = seq
        else:
            seq = shloka
        return f"॥ {top_num}.{ch_num}.{shloka} ॥"

    lines = [_VERSE_MARK_RE.sub(_repl, line) for line in text.splitlines()]
    return f"== {top_num}.{ch_num} ==\n" + "\n".join(lines).strip() + "\n"


def prepare_purana(
    root: Path,
    slug: str,
    ws_prefix: str,
    top_classifier,
) -> None:
    raw_dir = root / "data" / "raw" / slug
    raw_dir.mkdir(parents=True, exist_ok=True)
    titles = list_allpages(ws_prefix)

    grouped: dict[int, dict[int, str]] = {}
    for t in titles:
        top = top_classifier(t)
        m = _CH_NUM_RE.search(t)
        if top is None or not m:
            continue
        ch_num = int(m.group(1).translate(_DEV_DIGITS))
        grouped.setdefault(top, {})[ch_num] = t

    all_selected = [t for top in sorted(grouped) for ch in sorted(grouped[top]) for t in [grouped[top][ch]]]
    fetched = fetch_revisions(all_selected)

    revisions_meta: list[dict] = []
    for top in sorted(grouped):
        parts: list[str] = [f"= {top} =\n"]
        for ch_num in sorted(grouped[top]):
            title = grouped[top][ch_num]
            info = fetched.get(title)
            if not info:
                continue
            revisions_meta.append(
                {
                    "top": top,
                    "chapter": ch_num,
                    "title": title,
                    "pageid": info["pageid"],
                    "revid": info["revid"],
                    "timestamp": info["timestamp"],
                    "sha256": info["sha256"],
                }
            )
            parts.append(normalize_chapter_markers(info["text"], top, ch_num))
        (raw_dir / f"part-{top}.wiki").write_text("\n".join(parts), encoding="utf-8")

    (raw_dir / "source-revisions.json").write_text(
        json.dumps(revisions_meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"{slug}: {len(grouped)} top units, {len(revisions_meta)} chapters fetched")


def _ganesha_top(title: str) -> int | None:
    sec = title.split("/")[1] if "/" in title else ""
    if "खण्डः १" in sec:
        return 1
    if "खण्डः २" in sec:
        return 2
    return None


def _devibh_top(title: str) -> int | None:
    sec = title.split("/")[1] if "/" in title else ""
    m = re.search(r"स्कन्धः\s*([०-९0-9]+)", sec)
    return int(m.group(1).translate(_DEV_DIGITS)) if m else None


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    prepare_purana(root, "ganesha-purana", "गणेशपुराणम्/", _ganesha_top)
    prepare_purana(root, "devi-bhagavata-purana", "देवीभागवतपुराणम्/", _devibh_top)


if __name__ == "__main__":
    main()
