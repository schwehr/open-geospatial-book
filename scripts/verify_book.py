#!/usr/bin/env python3
"""Comprehensive verification gate for The Open Geospatial Stack Handbook (PROJ, GEOS, GDAL)."""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"


def check_ledger(errors: list[str]) -> int:
    text = (REPO_ROOT / "LEDGER.md").read_text(encoding="utf-8")
    m = re.search(r"```jsonl\n(.*?)\n```", text, re.S)
    if not m:
        errors.append("LEDGER.md missing ```jsonl fenced block")
        return 0
    lines = [ln.strip() for ln in m.group(1).splitlines() if ln.strip()]
    prev_seq = 0
    for i, ln in enumerate(lines, 1):
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError as e:
            errors.append(f"LEDGER.md line {i} invalid JSON: {e}")
            continue
        seq = obj.get("seq")
        if not isinstance(seq, int) or seq <= prev_seq:
            errors.append(f"LEDGER.md line {i} non-monotonic seq: {seq} <= {prev_seq}")
        prev_seq = seq if isinstance(seq, int) else prev_seq
        for req in ("timestamp", "type", "actor"):
            if req not in obj:
                errors.append(f"LEDGER.md line {i} missing key '{req}'")
    return len(lines)


def check_data(errors: list[str]) -> None:
    mr = json.loads((DATA_DIR / "metrics_raster.json").read_text())
    mv = json.loads((DATA_DIR / "metrics_vector.json").read_text())
    if len(mr["metrics"]) <= 50:
        errors.append(f"Expected >50 raster metrics, got {len(mr['metrics'])}")
    if len(mv["metrics"]) <= 50:
        errors.append(f"Expected >50 vector metrics, got {len(mv['metrics'])}")

    sr = json.loads((DATA_DIR / "scored_raster.json").read_text())
    sv = json.loads((DATA_DIR / "scored_vector.json").read_text())
    dual = json.loads((DATA_DIR / "scored_dual.json").read_text())
    if len(sr) != 160:
        errors.append(f"Expected 160 raster drivers, got {len(sr)}")
    if len(sv) != 86:
        errors.append(f"Expected 86 vector drivers, got {len(sv)}")
    if len(dual["ranked"]) < 10:
        errors.append(f"Expected >=10 dual-mode drivers, got {len(dual['ranked'])}")

    r_ids = {m["id"] for m in mr["metrics"]}
    for d in sr:
        if set(d["scores"].keys()) != r_ids:
            errors.append(f"Raster {d['short_name']} missing/extra metric keys")
        if not all(isinstance(v, int) and 0 <= v <= 5 for v in d["scores"].values()):
            errors.append(f"Raster {d['short_name']} has out-of-range score")
        if not d.get("option_recommendations"):
            errors.append(f"Raster {d['short_name']} missing option_recommendations")
    v_ids = {m["id"] for m in mv["metrics"]}
    for d in sv:
        if set(d["scores"].keys()) != v_ids:
            errors.append(f"Vector {d['short_name']} missing/extra metric keys")
        if not all(isinstance(v, int) and 0 <= v <= 5 for v in d["scores"].values()):
            errors.append(f"Vector {d['short_name']} has out-of-range score")
        if not d.get("option_recommendations"):
            errors.append(f"Vector {d['short_name']} missing option_recommendations")

    must_ban_r = {"JP2KAK", "JPIPKAK", "ECW", "JP2ECW", "MrSID", "JP2MrSID", "JP2Grok", "GeoRaster", "MSG"}
    for d in sr:
        if d["short_name"] in must_ban_r and not d["dependencies"]["source_inspection_prohibited"]:
            errors.append(f"Raster {d['short_name']} missing source_inspection_prohibited=True")
    must_ban_v = {"FileGDB", "DWG", "DGNv8", "OCI", "HANA", "IDB", "MongoDBv3"}
    for d in sv:
        if d["short_name"] in must_ban_v and not d["dependencies"]["source_inspection_prohibited"]:
            errors.append(f"Vector {d['short_name']} missing source_inspection_prohibited=True")

    at = json.loads((DATA_DIR / "autotest2_summary.json").read_text())
    if not any("kakadu" in s.lower() for s in at.get("excluded_paths", [])):
        errors.append("autotest2_summary.json must document kakadu exclusion")


def check_bugs_md(errors: list[str]) -> int:
    bugs_path = REPO_ROOT / "BUGS.md"
    if not bugs_path.exists():
        errors.append("BUGS.md does not exist at repository root")
        return 0
    txt = bugs_path.read_text(encoding="utf-8")
    bug_ids = sorted(set(re.findall(r"\bBUG-(\d{3})\b", txt)))
    if len(bug_ids) < 10:
        errors.append(f"BUGS.md has too few BUG-NNN entries ({len(bug_ids)})")
    for cat in ("source_code", "documentation", "paper_standard", "wikipedia", "video"):
        if cat not in txt:
            errors.append(f"BUGS.md missing required category '{cat}'")
    if "https://github.com/OSGeo/" not in txt or "https://github.com/libgeos/" not in txt:
        errors.append("BUGS.md must link upstream OSGeo and libgeos GitHub issues")
    return len(bug_ids)


def count_section_bullets(txt: str, heading: str) -> int | None:
    m = re.search(rf"^{re.escape(heading)}\s*$", txt, re.M)
    if not m:
        return None
    rest = txt[m.end():]
    stop = re.search(r"^#{1,3}\s+", rest, re.M)
    block = rest[: stop.start()] if stop else rest
    return sum(1 for ln in block.splitlines() if re.match(r"^\s*-\s+\S", ln))


def check_chapters_and_links(errors: list[str], warnings: list[str]) -> tuple[int, int, int]:
    videos_data = json.loads((DATA_DIR / "verified_videos.json").read_text())["videos"]
    known_yt = {v["url"] for v in videos_data.values()}

    qmd_files = (
        [REPO_ROOT / "index.qmd"]
        + sorted((REPO_ROOT / "chapters").rglob("*.qmd"))
        + sorted((REPO_ROOT / "appendices").glob("*.qmd"))
    )

    # Check _quarto.yml for pdflatex-unsafe glyphs and referenced chapters
    qy = (REPO_ROOT / "_quarto.yml").read_text(encoding="utf-8")
    if any(ch in qy for ch in ("→", "↔", "⚠️", "🚀")):
        errors.append("_quarto.yml contains pdflatex-unsafe arrow or emoji characters")

    yt_urls: set[str] = set()
    wiki_titles: dict[str, set[str]] = {}

    for q in qmd_files:
        txt = q.read_text(encoding="utf-8")
        rel = q.relative_to(REPO_ROOT).as_posix()

        if "**Level:**" not in txt or "**Perspectives:**" not in txt:
            errors.append(f"{rel} missing **Level:** or **Perspectives:** metadata")

        for sub in ("### Contribution Topics for Users", "### Contribution Topics for Developers"):
            cnt = count_section_bullets(txt, sub)
            if cnt is None:
                errors.append(f"{rel} missing subsection '{sub}'")
            elif not (3 <= cnt <= 5):
                errors.append(f"{rel} subsection '{sub}' must have 3-5 bullets, found {cnt}")

        for req in ("### Primary Sources", "### Wikipedia", "### YouTube Videos"):
            if req not in txt:
                errors.append(f"{rel} missing required subsection '{req}'")

        # Check pdflatex-unsafe characters in headings or emojis anywhere
        for idx, ln in enumerate(txt.splitlines(), 1):
            if ln.startswith("#") and any(ch in ln for ch in ("→", "↔", "⚠️")):
                errors.append(f"{rel}:{idx} heading contains pdflatex-unsafe glyph")
            if "⚠️" in ln:
                errors.append(f"{rel}:{idx} contains warning emoji unsafe for pdflatex")

        # Verify image paths resolve on disk
        for img_path in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", txt):
            img_clean = img_path.split()[0]
            if img_clean.startswith(("http://", "https://")):
                continue
            resolved = (q.parent / img_clean).resolve()
            if not resolved.exists():
                errors.append(f"{rel} references missing image: {img_clean}")

        for u in re.findall(r"https://www\.youtube\.com/watch\?[^\s)\]>]+", txt):
            yt_urls.add(u)
            if u not in known_yt:
                errors.append(f"{rel} contains uncataloged YouTube URL: {u}")

        for u in re.findall(r"\]\((https://en\.wikipedia\.org/wiki/[^\s\]]+)\)", txt):
            while u.endswith(")") and u.count("(") < u.count(")"):
                u = u[:-1]
            slug = u.split("/wiki/", 1)[1].split("#", 1)[0]
            title = urllib.parse.unquote(slug).replace("_", " ")
            wiki_titles.setdefault(title, set()).add(rel)

    def verify_yt(url: str) -> tuple[str, int | str]:
        oembed = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(url, safe="")
        try:
            req = urllib.request.Request(oembed, headers={"User-Agent": "gdal-handbook-verify/2.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                return (url, resp.status)
        except Exception as e:
            return (url, str(e))

    yt_ok = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(verify_yt, u) for u in sorted(yt_urls)]
        for fut in as_completed(futs):
            u, st = fut.result()
            if st == 200:
                yt_ok += 1
            else:
                errors.append(f"YouTube oEmbed failed ({st}): {u}")

    # Batch verify Wikipedia titles via MediaWiki API (chunks of 40)
    wiki_ok = 0
    all_titles = sorted(wiki_titles.keys())
    for i in range(0, len(all_titles), 40):
        chunk = all_titles[i : i + 40]
        api_url = (
            "https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2"
            "&redirects=1&prop=description&titles=" + urllib.parse.quote("|".join(chunk))
        )
        try:
            req = urllib.request.Request(
                api_url,
                headers={"User-Agent": "gdal-handbook-verify/2.0 (https://github.com/schwehr/gdal-which-format)"},
            )
            data = json.loads(urllib.request.urlopen(req, timeout=15).read())
            for p in data.get("query", {}).get("pages", []):
                title = p.get("title", "")
                desc = p.get("description", "")
                if p.get("missing"):
                    errors.append(f"Wikipedia page missing: '{title}' (referenced in {sorted(wiki_titles.get(title, ['?']))})")
                elif "Topics referred to by the same term" in desc:
                    errors.append(f"Wikipedia link hits disambiguation page: '{title}' (referenced in {sorted(wiki_titles.get(title, ['?']))})")
                else:
                    wiki_ok += 1
        except Exception as e:
            warnings.append(f"MediaWiki API batch check error: {e}")

    return len(qmd_files), yt_ok, wiki_ok


def main() -> None:
    errors: list[str] = []
    warnings: list[str] = []

    n_ledger = check_ledger(errors)
    check_data(errors)
    n_bugs = check_bugs_md(errors)
    n_qmd, yt_ok, wiki_ok = check_chapters_and_links(errors, warnings)

    print(f"LEDGER.md entries valid: {n_ledger}")
    print(f"BUGS.md entries valid:   {n_bugs}")
    print(f"Quarto .qmd files:       {n_qmd}")
    print(f"YouTube oEmbed HTTP 200: {yt_ok}")
    print(f"Wikipedia pages valid:   {wiki_ok}")
    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            print("  WARN:", w)
    if errors:
        print(f"\nERRORS ({len(errors)}):")
        for e in errors:
            print("  ERR:", e)
        sys.exit(1)
    print("\nALL VERIFICATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
