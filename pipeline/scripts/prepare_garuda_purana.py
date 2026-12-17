"""Fetch Garuḍa Purāṇa (3 kāṇḍas) from Sanskrit Wikisource and stage raw wikitext for `visvarupa new-text`."""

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

KANDAS = [
    (1, "आचारकाण्डः", "Ācāra-kāṇḍa (Pūrva-khaṇḍa)"),
    (2, "प्रेतकाण्डः (धर्मकाण्डः)", "Preta-kāṇḍa (Dharma-kāṇḍa)"),
    (3, "ब्रह्मकाण्डः (मोक्षकाण्डः)", "Brahma-kāṇḍa (Mokṣa-kāṇḍa)"),
]

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_CH_NUM_RE = re.compile(r"अध्यायः\s*([०-९0-9]+)")
# Match danda-enclosed verse numbers at line end, e.g. ॥ १.२ ॥ or || 15 || or ।। 1.2 ।।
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


def list_kanda_chapters(kanda_prefix: str) -> list[tuple[int, str]]:
    prefix = f"गरुडपुराणम्/{kanda_prefix}/"
    titles: list[str] = []
    apcontinue = ""
    while True:
        params = {
            "action": "query",
            "list": "allpages",
            "apprefix": prefix,
            "aplimit": "500",
            "format": "json",
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        data = api_get(params)
        titles.extend(p["title"] for p in data["query"]["allpages"])
        if "continue" in data:
            apcontinue = data["continue"]["apcontinue"]
        else:
            break

    chapters: list[tuple[int, str]] = []
    for t in titles:
        m = _CH_NUM_RE.search(t)
        if m:
            num = int(m.group(1).translate(_DEV_DIGITS))
            chapters.append((num, t))
    chapters.sort(key=lambda x: x[0])
    return chapters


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
            title = page["title"]
            revs = page.get("revisions") or []
            if not revs:
                continue
            rev = revs[0]
            text = rev["slots"]["main"]["*"]
            out[title] = {
                "pageid": page["pageid"],
                "revid": rev["revid"],
                "timestamp": rev["timestamp"],
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "text": text,
            }
        time.sleep(0.2)
    return out


def normalize_chapter_markers(text: str, kanda_num: int, ch_num: int) -> str:
    """Ensure every verse marker in the chapter is 3-level `kanda.adhyaya.shloka`."""
    # Strip {{header ...}} block so navigation links don't pollute headings
    text = re.sub(r"\{\{header\b.*?\}\}", "", text, flags=re.DOTALL)
    # Remove trailing category tags
    text = re.sub(r"\[\[Category:[^\]]+\]\]|\[\[वर्गः:[^\]]+\]\]", "", text)

    seq = 0

    def _repl(m: re.Match[str]) -> str:
        nonlocal seq
        raw_num = m.group(1).translate(_DEV_DIGITS).replace("-", ".")
        parts = [int(p) for p in raw_num.split(".") if p.isdigit()]
        if len(parts) == 1:
            shloka = parts[0]
        elif len(parts) == 2:
            # Usually ch.shloka; use canonical ch_num to avoid typos in source chapter number
            shloka = parts[1]
        elif len(parts) >= 3:
            shloka = parts[-1]
        else:
            seq += 1
            shloka = seq
        if shloka <= 0:
            seq += 1
            shloka = seq
        else:
            seq = shloka
        return f"॥ {kanda_num}.{ch_num}.{shloka} ॥"

    lines = []
    for line in text.splitlines():
        lines.append(_VERSE_MARK_RE.sub(_repl, line))
    return f"== {kanda_num}.{ch_num} ==\n" + "\n".join(lines).strip() + "\n"


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    raw_dir = root / "data" / "raw" / "garuda-purana"
    raw_dir.mkdir(parents=True, exist_ok=True)

    revisions_meta: list[dict] = []
    for k_num, k_sa, k_en in KANDAS:
        chapters = list_kanda_chapters(k_sa)
        titles = [t for _, t in chapters]
        fetched = fetch_revisions(titles)
        k_parts: list[str] = [f"= {k_en} =\n"]
        for ch_num, title in chapters:
            info = fetched.get(title)
            if not info:
                continue
            revisions_meta.append(
                {
                    "kanda": k_num,
                    "chapter": ch_num,
                    "title": title,
                    "pageid": info["pageid"],
                    "revid": info["revid"],
                    "timestamp": info["timestamp"],
                    "sha256": info["sha256"],
                }
            )
            k_parts.append(normalize_chapter_markers(info["text"], k_num, ch_num))

        out_path = raw_dir / f"kanda-{k_num}.wiki"
        out_path.write_text("\n".join(k_parts), encoding="utf-8")
        print(f"Kāṇḍa {k_num} ({k_en}): {len(chapters)} chapters -> {out_path.name}")

    meta_path = raw_dir / "source-revisions.json"
    meta_path.write_text(json.dumps(revisions_meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(revisions_meta)} pinned page revisions -> {meta_path.relative_to(root)}")


if __name__ == "__main__":
    main()
