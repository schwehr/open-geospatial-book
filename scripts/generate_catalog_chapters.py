#!/usr/bin/env python3
"""Generate data-driven Quarto chapters directly from data/*.json so every table,
metric, driver card, option recommendation, and ranking stays 100% synchronized.
"""

from __future__ import annotations

import json
import html
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
CHAP_DIR = REPO_ROOT / "chapters" / "formats"
APP_DIR = REPO_ROOT / "appendices"


def md_escape(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def meta_block(level: str, perspectives: str, scope: str) -> list[str]:
    return [
        "",
        "::: {.chapter-meta}",
        f"**Level:** {level} | **Perspectives:** {perspectives} | **Scope:** {scope}",
        ":::",
        "",
    ]


def contrib_block(user_topics: list[str], dev_topics: list[str]) -> str:
    lines = [
        "",
        "## Open-Source Contribution Opportunities",
        "",
        "### Contribution Topics for Users",
        "",
    ]
    for item in user_topics:
        lines.append(f"- {item}")
    lines += ["", "### Contribution Topics for Developers", ""]
    for item in dev_topics:
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def refs_block(primaries: list[tuple[str, str]], wiki: list[tuple[str, str]], vid_keys: list[str], videos: dict[str, Any]) -> str:
    lines = ["", "## References and Learning Resources", "", "### Primary Sources"]
    for label, url in primaries:
        lines.append(f"- [{label}]({url})")
    lines += ["", "### Wikipedia"]
    for label, url in wiki:
        lines.append(f"- [{label}]({url})")
    lines += ["", "### YouTube Videos"]
    for k in vid_keys:
        v = videos[k]
        lines.append(f"- [{v['title']}]({v['url']})")
    lines.append("")
    return "\n".join(lines)


def write_ch02(mr: dict, mv: dict, videos: dict) -> None:
    parts = [
        "# Evaluation Metrics: 55 Raster & 55 Vector Criteria {#sec-metrics}",
        *meta_block("Beginner to Intermediate", "User / Contributor", "Format evaluation rubric across GDAL 3.13 raster & vector drivers"),
        "Choosing a geospatial format requires far more than checking whether `gdal_translate` or `ogr2ogr` exits with status `0`. This book defines **110 explicit, scored evaluation metrics** — **55 for raster drivers (`R01`–`R55`)** and **55 for vector drivers (`V01`–`V55`)** — organized into 10 thematic categories on a uniform **0–5 rubric**.",
        "",
        "## Scoring Formula & Use-Case Profiles",
        "",
        "For each category $c$, the category score $S_c \\in [0, 100]$ is the normalized mean of its metrics:",
        "",
        "$$S_c = 100 \\cdot \\frac{1}{5\\,|M_c|} \\sum_{m \\in M_c} s_m$$",
        "",
        "The composite score $S_p$ for weight profile $p$ is then:",
        "",
        "$$S_p = \\sum_{c=1}^{10} \\frac{w_{p,c}}{\\sum_k w_{p,k}} S_c$$",
        "",
        "Tier cutoffs are fixed globally: **Tier S** ($\\ge 80.0$), **Tier A** ($70.0\\text{--}79.9$), **Tier B** ($58.0\\text{--}69.9$), **Tier C** ($45.0\\text{--}57.9$), and **Tier D** ($< 45.0$).",
        "",
        "### Raster Weight Profiles (55 Metrics, 10 Categories)",
        "",
        "| Category | " + " | ".join(p["label"].replace(" (Default)", "") for p in mr["profiles"].values()) + " |",
        "|---|" + "---|" * len(mr["profiles"]),
    ]
    for c in mr["categories"]:
        cid = c["id"]
        parts.append(f"| {c['name']} | " + " | ".join(f"{mr['profiles'][p]['weights'][cid]}%" for p in mr["profiles"]) + " |")

    parts += [
        "",
        "### Vector Weight Profiles (55 Metrics, 10 Categories)",
        "",
        "| Category | " + " | ".join(p["label"].replace(" (Default)", "") for p in mv["profiles"].values()) + " |",
        "|---|" + "---|" * len(mv["profiles"]),
    ]
    for c in mv["categories"]:
        cid = c["id"]
        parts.append(f"| {c['name']} | " + " | ".join(f"{mv['profiles'][p]['weights'][cid]}%" for p in mv["profiles"]) + " |")

    parts += ["", "## All 55 Raster Metrics (`R01`–`R55`)", ""]
    r_cat_names = {c["id"]: c["name"] for c in mr["categories"]}
    cur_cat = None
    for m in mr["metrics"]:
        if m["category"] != cur_cat:
            cur_cat = m["category"]
            parts += ["", f"### {r_cat_names[cur_cat]}", "", "| ID | Metric | Evidence Source | 0–5 Rubric |", "|---|---|---|---|"]
        parts.append(f"| `{m['id']}` | **{md_escape(m['name'])}** | {md_escape(m['source'])} | {md_escape(m['rubric'])} |")
        # Add blank line only before next heading
    parts += ["", "## All 55 Vector Metrics (`V01`–`V55`)", ""]
    v_cat_names = {c["id"]: c["name"] for c in mv["categories"]}
    cur_cat = None
    for m in mv["metrics"]:
        if m["category"] != cur_cat:
            cur_cat = m["category"]
            parts += ["", f"### {v_cat_names[cur_cat]}", "", "| ID | Metric | Evidence Source | 0–5 Rubric |", "|---|---|---|---|"]
        parts.append(f"| `{m['id']}` | **{md_escape(m['name'])}** | {md_escape(m['source'])} | {md_escape(m['rubric'])} |")

    parts.append(contrib_block(
        [
            "Propose new domain-specific weight profiles (e.g., Robotics/ROS2 edge telemetry or Polar/Antarctic projections) by opening a discussion or PR against `data/metrics_raster.json` and `data/metrics_vector.json`.",
            "Report real-world format round-trip surprises (such as silent `Int64`, `NoData`, or vertical-CRS loss) with minimal reproducible `gdalinfo`/`ogrinfo` outputs to help refine metric rubrics.",
            "Benchmark cloud-egress range requests on representative datasets (`COG`, `Zarr`, `GeoParquet`, `FlatGeobuf`) and contribute empirical HTTP request counts.",
            "Review driver documentation on `gdal.org` for undocumented limitations in `DMD_CREATIONDATATYPES` or `DMD_CREATIONFIELDDATATYPES` and submit RST doc patches.",
        ],
        [
            "Write automated GDAL `pytest` round-trip property tests in `autotest/` verifying numeric fidelity, `NoData`, and CRS epoch preservation across drivers.",
            "Extend `scripts/score_drivers.py` or `OSGeo/gdal` driver metadata (`DCAP_*` / `DMD_*`) so capabilities like multidimensional or curved geometry support are programmatically exposed.",
            "Audit driver `IRasterIO` and `IGetExtent` fast paths against our Cloud-Native (`R23`–`R30`, `V21`–`V26`) criteria and submit upstream optimizations.",
            "Add `gdal-autotest2` or upstream `fuzzers/` harnesses for under-fuzzed Tier B/C formats lacking continuous fuzzing coverage.",
        ],
    ))
    parts.append(refs_block(
        [
            ("GDAL Data Model Documentation", "https://gdal.org/en/stable/user/raster_data_model.html"),
            ("GDAL Vector Data Model Documentation", "https://gdal.org/en/stable/user/vector_data_model.html"),
            ("Library of Congress Sustainability of Digital Formats", "https://www.loc.gov/preservation/digital/formats/"),
            ("OGC Standards Index", "https://www.ogc.org/standards/"),
        ],
        [
            ("Raster graphics", "https://en.wikipedia.org/wiki/Raster_graphics"),
            ("Vector graphics", "https://en.wikipedia.org/wiki/Vector_graphics"),
            ("Weighted arithmetic mean", "https://en.wikipedia.org/wiki/Weighted_arithmetic_mean"),
            ("Data compression", "https://en.wikipedia.org/wiki/Data_compression"),
        ],
        ["gdal_intro", "cloud_formats_foss4g", "gis_formats_good_practice"],
        videos,
    ))
    (CHAP_DIR / "02-evaluation-metrics.qmd").write_text("\n".join(parts))


def write_ch04(deps_raw: dict, videos: dict) -> None:
    deps = deps_raw["dependencies"]
    parts = [
        "# Dependencies, Supply Chain & Licensing {#sec-dependencies}",
        *meta_block("Intermediate to Advanced", "User / Contributor / Maintainer", "46+ upstream GDAL/PROJ/GEOS dependencies, SPDX classes, and OSS-Fuzz posture"),
        "A GDAL driver is only as maintainable, secure, portable, and legally usable as the libraries underneath it. Installing a format plugin can introduce C++ build complexity, gigabytes of transitive packages, recurring memory-safety CVEs, patent pools, or AGPL/commercial licensing obligations.",
        "",
        "::: {.callout-warning}",
        "**Strict No-Source-Inspection Notice:** Closed-source commercial SDKs (Kakadu, ECW, MrSID, Esri FileGDB SDK, Oracle OCI, ODA/Teigha, Informix, SAP HANA, EUMETSAT MSG) and restrictive/non-OSI projects (Grok AGPL-3.0, MongoDB SSPL) were evaluated strictly from public documentation, SPDX/license statements, Wikipedia, and non-SDK test code. Their source code was **not** inspected.",
        ":::",
        "",
        "![License Class Distribution Across Official GDAL 3.13 Drivers](../../figures/fig09_license_distribution.png){fig-alt='Bar chart showing license classes across 160 raster and 86 vector GDAL drivers.'}",
        "",
        "```{=latex}",
        "\\begin{landscape}",
        "\\scriptsize",
        "```",
        "",
        "## Complete Dependency Evaluation Table",
        "",
        "Scores use the book's 0–5 rubric: **Maint.** (maintenance health & bus factor), **OSS-Fuzz/Sec.** (fuzzing & security posture), **Port.** (cross-platform/ARM64/WASM portability), **Foot.** (runtime binary/RAM footprint; 5 = leanest), **Min.** (dependency minimalism; 5 = standalone).",
        "",
        "| Dependency | SPDX License | Class | Source Policy | Maint. | Sec. | Port. | Foot. | Min. | Status | Lock-in Risk |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for d in deps:
        pol = "Open (inspected allowed)" if d["source_inspected_allowed"] else "**NO SOURCE**"
        parts.append(
            f"| [{md_escape(d['name'])}]({d['url']}) | {md_escape(d['spdx'])} | `{d['license_class']}` | {pol} | "
            f"{d['maintenance']} | {d['security_ossfuzz']} | {d['portability']} | {d['footprint']} | {d['minimalism']} | "
            f"{md_escape(d['status'])} | {md_escape(d['lock_in_risk'])} |"
        )

    parts += [
        "",
        "```{=latex}",
        "\\end{landscape}",
        "```",
        "",
        "## Key Engineering Takeaways",
        "",
        "- **Permissive workhorses dominate Tier S & A:** `libtiff`, `libgeotiff`, `zlib`/`libdeflate`, `zstd`, `lerc`, `sqlite3` (Public Domain), `libpq`, `json-c`, `proj`, and `apache-arrow`/`parquet` are all OSI-approved permissive libraries with strong multi-organization maintenance.",
        "- **Watch the GPL/LGPL/AGPL distinction:** `libpq` is permissive while **PostGIS server** is GPL-2.0+. `OpenJPEG` is BSD-2-Clause, whereas **Grok** is AGPL-3.0-or-later (triggering network-service copyleft). **Poppler** (GPL) vs **PDFium** (BSD-3) vs **PoDoFo** (LGPL) give the `PDF` driver very different legal footprints depending on build backend.",
        "- **Heavy modern dependencies carry real costs:** `Apache Arrow/Parquet C++` and `TileDB Embedded` are both permissively licensed and technically superb, yet add substantial C++ build times and binary size (tens of MB) — plan container images and edge deployments accordingly.",
        "- **Legacy commercial SDKs are shrinking in value:** Esri's closed `FileGDB` SDK is effectively superseded by GDAL's built-in MIT-licensed clean-room `OpenFileGDB`. Proprietary wavelet SDKs (`ECW`, `MrSID`, `Kakadu`) impose severe lock-in compared to modern open `COG` + `ZSTD`/`LERC`/`WEBP`/`JPEG`/`OpenJPEG`.",
        "",
        "## Notes by Dependency",
        "",
    ]
    for d in deps:
        parts.append(f"- **{d['name']}** (`{d['spdx']}`): {d['notes']}")

    parts.append(contrib_block(
        [
            "Verify SPDX license headers in packaged GDAL distributions (`conda-forge`, Debian, UbuntuGIS, Homebrew) and report mismatches or missing `PROVENANCE.TXT` attributions.",
            "Document real-world build and deployment trade-offs of heavy C++ dependencies (`Arrow`/`Parquet`, `TileDB`, `HDF5`) in container size issues and user guides.",
            "Test open-source replacements (`OpenFileGDB` vs `FileGDB`, `COG`/`JP2OpenJPEG` vs `ECW`/`MrSID`/`JP2KAK`) on legacy workflows and report compatibility gaps.",
            "Flag abandoned or unmaintained third-party format libraries in downstream issue trackers so maintainers can prioritize deprecation (e.g., RFC 108 style cleanups).",
        ],
        [
            "Contribute CMake `Find*.cmake` module improvements (`cmake/modules/packages/`) in `OSGeo/gdal` to cleanly detect modern dependency versions across Linux, macOS, and Windows.",
            "Write OSS-Fuzz harnesses in `gdal/fuzzers/` for permissive C/C++ format parsers that currently score low on security/fuzzing resilience.",
            "Help reduce binary footprint and transitive linkage by supporting modular GDAL plugin builds (`GDAL_ENABLE_DRIVER_*_PLUGIN`) and deferred loading (RFC 96).",
            "Patch integer-overflow, out-of-bounds read, and resource-exhaustion bugs surfaced by ASan/UBSan and ClusterFuzz in GDAL's core and open-source driver dependencies.",
        ],
    ))
    parts.append(refs_block(
        [
            ("SPDX License List", "https://spdx.org/licenses/"),
            ("Open Source Initiative Approved Licenses", "https://opensource.org/licenses"),
            ("GDAL Build Requirements", "https://gdal.org/en/stable/development/building_from_source.html"),
            ("OSS-Fuzz Continuous Fuzzing", "https://google.github.io/oss-fuzz/"),
        ],
        [
            ("Open-source license", "https://en.wikipedia.org/wiki/Open-source_license"),
            ("GNU Affero General Public License", "https://en.wikipedia.org/wiki/GNU_Affero_General_Public_License"),
            ("Business Source License", "https://en.wikipedia.org/wiki/Business_Source_License"),
            ("Software supply chain", "https://en.wikipedia.org/wiki/Software_supply_chain"),
        ],
        ["oss_licenses_11min", "oss_licenses_5min", "oss_licenses_legal", "oss_fuzz_sdlc"],
        videos,
    ))
    (CHAP_DIR / "04-dependencies-and-licenses.qmd").write_text("\n".join(parts))


def render_driver_card(d: dict, kind: str) -> list[str]:
    sn = d["short_name"]
    tier_cls = f"tier-{d['tier'].lower()}"
    no_src = d["dependencies"]["source_inspection_prohibited"]
    cls = f".driver-card .{tier_cls}" + (" .no-src" if no_src else "")
    badge = " **[NO-SOURCE-INSPECTION]**" if no_src else ""
    built = "Yes (local GDAL 3.13.2)" if d["built_locally"] else "Optional / external SDK"
    at = d["autotest2"]
    cs = d["category_scores"]

    lines = [
        f"::: {{{cls}}}",
        f"### #{d['rank']} `{sn}` — {md_escape(d['long_name'])} (**{d['overall_score']:.2f} / 100**, Tier **{d['tier']}**){badge}",
        "",
        f"- **Docs:** [{sn} on gdal.org]({d['doc_url']}) | **Archetype:** `{d['archetype']}` | **Built locally:** {built} | **Dual-mode:** {'Yes' if d['is_dual_mode'] else 'No'}",
        f"- **License & Deps:** `{d['dependencies']['license_class']}` ({md_escape(d['dependencies']['primary_license'])}) — {', '.join(d['dependencies']['dep_names'])}",
        f"- **Lock-in risk:** {md_escape(d['dependencies']['lock_in_risk'])} | **gdal-autotest2:** {at['files']} files, {at['lines']:,} LOC, {at['tests']} tests, {at['asserts']} asserts, {at['fuzzers']} fuzzer(s)" + (f", **leaks flagged: {at['leaks_flagged']}**" if at["leaks_flagged"] else ""),
    ]
    if kind == "raster":
        lines.append(f"- **Capabilities:** Create=`{d['dcap_create']}`, CreateCopy=`{d['dcap_createcopy']}`, VSI=`{d['dcap_virtualio']}`, Multidim=`{d['is_multidim']}`, DataTypes=`{d['creation_datatypes'] or 'see docs'}`")
        lines.append(f"- **Category Scores:** Model `{cs['data_model']:.0f}` · SRS `{cs['srs_metadata']:.0f}` · Comp `{cs['compression_layout']:.0f}` · Cloud `{cs['cloud_io']:.0f}` · Interop `{cs['interop_ecosystem']:.0f}` · GDAL `{cs['driver_ergonomics']:.0f}` · Deps `{cs['deps_licensing']:.0f}` · Tests `{cs['testing_quality']:.0f}` · Sec `{cs['security_resilience']:.0f}` · Arch `{cs['archival_viability']:.0f}`")
        opt_summary = f"Creation opts: `{d['creation_options_count']}`, Open opts: `{d['open_options_count']}`"
    else:
        lines.append(f"- **Capabilities:** Create=`{d['dcap_create']}`, Transactions=`{d['dcap_transactions']}`, MultiLayer=`{d['dcap_multiple_layers']}`, FastSpatialFilter=`{d['dcap_fast_spatial_filter']}`, VSI=`{d['dcap_virtualio']}`")
        lines.append(f"- **Category Scores:** Model `{cs['data_model']:.0f}` · SRS `{cs['srs_metadata']:.0f}` · Store `{cs['storage_encoding']:.0f}` · Cloud `{cs['indexing_cloud']:.0f}` · Interop `{cs['interop_ecosystem']:.0f}` · GDAL `{cs['driver_ergonomics']:.0f}` · Deps `{cs['deps_licensing']:.0f}` · Tests `{cs['testing_quality']:.0f}` · Sec `{cs['security_resilience']:.0f}` · Arch `{cs['archival_viability']:.0f}`")
        opt_summary = f"Dataset opts: `{d['creation_options_count']}`, Layer opts: `{d['layer_creation_options_count']}`, Open opts: `{d['open_options_count']}`"

    lines.append(f"- **Settings ({opt_summary}):**")
    for k, v in d["option_recommendations"].items():
        lines.append(f"  - **`{k}`:** {v}")

    # List actual runtime option names when available (compact!)
    if d["creation_options"]:
        names = [o["name"] for o in d["creation_options"] if o.get("name")]
        if names:
            lines.append(f"- **Observed Creation Options ({len(names)}{'+' if len(names)==35 or len(names)==40 else ''}):** " + ", ".join(f"`{n}`" for n in names[:25]) + (" …" if len(names) > 25 else ""))
    if kind == "vector" and d.get("layer_creation_options"):
        names = [o["name"] for o in d["layer_creation_options"] if o.get("name")]
        if names:
            lines.append(f"- **Observed Layer Creation Options ({len(names)}{'+' if len(names)==35 else ''}):** " + ", ".join(f"`{n}`" for n in names[:25]) + (" …" if len(names) > 25 else ""))
    if d["open_options"]:
        names = [o["name"] for o in d["open_options"] if o.get("name")]
        if names:
            lines.append(f"- **Observed Open Options ({len(names)}{'+' if len(names)==25 else ''}):** " + ", ".join(f"`{n}`" for n in names[:18]) + (" …" if len(names) > 18 else ""))

    lines += [":::", ""]
    return lines


def write_raster_catalog(sr: list[dict], videos: dict) -> None:
    parts = [
        "# Complete Raster Driver Catalog (All 160 Drivers) {#sec-raster-catalog}",
        *meta_block("Intermediate to Advanced", "User / Contributor", "All 160 official GDAL 3.13 raster drivers, capabilities, and creation/open option recommendations"),
        "This chapter evaluates **every official GDAL 3.13 raster driver** (160 entries: 143 compiled into the local GDAL 3.13.2 \"Iowa City\" build plus 17 optional/external-SDK drivers from the official `gdal.org` index). Each card combines live `DCAP_*`/`DMD_*` capabilities, parsed option lists, dependency license/health profiles, `gdal-autotest2` empirical coverage, and concrete setting recommendations.",
        "",
        "![Category Profile Heatmap — Top 20 Raster Drivers](../../figures/fig04_raster_heatmap.png){fig-alt='Heatmap of 10 category scores for the top 20 GDAL raster drivers.'}",
        "",
        "![Raster Rank Stability Across 6 Use-Case Profiles](../../figures/fig06_profile_bump_raster.png){fig-alt='Bump chart showing raster driver rank changes across 6 use-case profiles.'}",
        "",
        "```{=latex}",
        "\\begin{landscape}",
        "\\scriptsize",
        "```",
        "",
        "## Summary Rankings Table (All 160 Raster Drivers)",
        "",
        "| Rank | Driver | Score | Tier | Archetype | License | Local | Opts (C/O) | autotest2 LOC | Fuzzers |",
        "|---:|---|---:|:---:|---|---|:---:|:---:|---:|---:|",
    ]
    for d in sr:
        flag = " **[NO-SRC]**" if d["dependencies"]["source_inspection_prohibited"] else ""
        parts.append(
            f"| {d['rank']} | [`{d['short_name']}`]({d['doc_url']}){flag} | {d['overall_score']:.2f} | **{d['tier']}** | "
            f"`{d['archetype']}` | `{d['dependencies']['license_class']}` | {'Yes' if d['built_locally'] else 'No'} | "
            f"{d['creation_options_count']}/{d['open_options_count']} | {d['autotest2']['lines']:,} | {d['autotest2']['fuzzers']} |"
        )
    parts += [
        "",
        "```{=latex}",
        "\\end{landscape}",
        "```",
        "",
        "## Individual Driver Cards & Option Recommendations",
        "",
    ]
    for d in sr:
        parts.extend(render_driver_card(d, "raster"))

    parts.append(contrib_block(
        [
            "Test creation and open options on real scientific or legacy raster files and submit clear `gdal raster convert` / `gdal_translate` cookbook examples to `gdal/doc/source/drivers/raster/`.",
            "Report silent metadata drops (e.g., `AREA_OR_POINT`, rational polynomial coefficients, or band descriptions) when round-tripping between Tier B/C formats and `COG`/`GTiff`.",
            "Verify `gdalinfo -json` and `DMD_CREATIONOPTIONLIST` XML descriptions against actual runtime behavior and open doc issues when defaults or valid ranges drift.",
            "Contribute anonymized, permissively licensed tiny test rasters (`<= 64x64` px) for under-tested raster drivers lacking diverse regression fixtures.",
        ],
        [
            "Implement `GetThreadSafe()` read-only support (RFC 101) and `IRasterIO` sub-window optimizations in legacy or scientific raster drivers (`frmts/`).",
            "Add `float16` (`GDT_Float16`, RFC 100) and `Int8` (`GDT_Int8`, RFC 87) pixel-type handling in drivers that currently reject or upcast modern ML/climate dtypes.",
            "Harden legacy raster header parsers against integer overflows and giant-allocation DoS using `GDALCheckDatasetDimensions()` and bounded `VSIFReadL()` reads.",
            "Migrate `CreateCopy()`-only drivers to expose richer `DMD_CREATIONOPTIONLIST` schemas and add corresponding `pytest` round-trip assertions in `autotest/gdrivers/`.",
        ],
    ))
    parts.append(refs_block(
        [
            ("Official GDAL Raster Drivers Index", "https://gdal.org/en/stable/drivers/raster/index.html"),
            ("OGC Cloud Optimized GeoTIFF 1.0", "https://www.ogc.org/standard/cog/"),
            ("OGC GeoTIFF 1.1", "https://www.ogc.org/standard/geotiff/"),
            ("Zarr Specification", "https://zarr-specs.readthedocs.io/"),
        ],
        [
            ("GDAL", "https://en.wikipedia.org/wiki/GDAL"),
            ("GeoTIFF", "https://en.wikipedia.org/wiki/GeoTIFF"),
            ("TIFF", "https://en.wikipedia.org/wiki/TIFF"),
            ("NetCDF", "https://en.wikipedia.org/wiki/NetCDF"),
        ],
        ["gdal_convert", "cog_write", "cog_validate", "zarr_overview"],
        videos,
    ))
    (CHAP_DIR / "08-raster-complete-catalog.qmd").write_text("\n".join(parts))


def write_vector_catalog(sv: list[dict], videos: dict) -> None:
    parts = [
        "# Complete Vector Driver Catalog (All 86 Drivers) {#sec-vector-catalog}",
        *meta_block("Intermediate to Advanced", "User / Contributor", "All 86 official GDAL 3.13 vector drivers, capabilities, and dataset/layer/open option recommendations"),
        "This chapter evaluates **every official GDAL 3.13 vector driver** (86 entries: 73 compiled into the local GDAL 3.13.2 \"Iowa City\" build plus 13 optional/external-SDK drivers from the official `gdal.org` index). Each card combines live `DCAP_*`/`DMD_*` capabilities, parsed dataset/layer/open option lists, dependency assessments, `gdal-autotest2` empirical coverage, and opinionated option recommendations.",
        "",
        "![Category Profile Heatmap — Top 20 Vector Drivers](../../figures/fig05_vector_heatmap.png){fig-alt='Heatmap of 10 category scores for the top 20 GDAL vector drivers.'}",
        "",
        "![Vector Rank Stability Across 6 Use-Case Profiles](../../figures/fig07_profile_bump_vector.png){fig-alt='Bump chart showing vector driver rank changes across 6 use-case profiles.'}",
        "",
        "```{=latex}",
        "\\begin{landscape}",
        "\\scriptsize",
        "```",
        "",
        "## Summary Rankings Table (All 86 Vector Drivers)",
        "",
        "| Rank | Driver | Score | Tier | Archetype | License | Local | Opts (D/L/O) | autotest2 LOC | Fuzzers |",
        "|---:|---|---:|:---:|---|---|:---:|:---:|---:|---:|",
    ]
    for d in sv:
        flag = " **[NO-SRC]**" if d["dependencies"]["source_inspection_prohibited"] else ""
        parts.append(
            f"| {d['rank']} | [`{d['short_name']}`]({d['doc_url']}){flag} | {d['overall_score']:.2f} | **{d['tier']}** | "
            f"`{d['archetype']}` | `{d['dependencies']['license_class']}` | {'Yes' if d['built_locally'] else 'No'} | "
            f"{d['creation_options_count']}/{d['layer_creation_options_count']}/{d['open_options_count']} | {d['autotest2']['lines']:,} | {d['autotest2']['fuzzers']} |"
        )
    parts += [
        "",
        "```{=latex}",
        "\\end{landscape}",
        "```",
        "",
        "## Individual Driver Cards & Option Recommendations",
        "",
    ]
    for d in sv:
        parts.extend(render_driver_card(d, "vector"))

    parts.append(contrib_block(
        [
            "Document real-world `ogr2ogr` / `gdal vector` SQL, spatial-index, and encoding edge cases (e.g., UTF-8 vs Shapefile DBF codepages or GeoJSON RFC 7946 WGS 84 constraints) in `gdal/doc/source/drivers/vector/`.",
            "Report missing cross-references in the official driver index (such as `MBTiles` dual raster+vector support tracked in `OSGeo/gdal#8014`).",
            "Contribute minimal reproduction datasets for malformed WKT/GeoJSON/GML/FlatGeobuf edge cases (3D, M-values, curved arcs, antimeridian polygons).",
            "Compare read/write throughput and spatial filter pruning across `GPKG`, `Parquet`, `FlatGeobuf`, and `OpenFileGDB` and publish reproducible user benchmarks.",
        ],
        [
            "Implement RFC 86 (`GetArrowStream`) columnar fast paths and `OGRLayer::IGetExtent()` / `ISetSpatialFilter()` (RFC 107) in high-volume vector drivers.",
            "Add `OGRGeomCoordinatePrecision` (RFC 99) and coded field domain (`OGRFieldDomain`) round-tripping across vector drivers such as `GPKG`, `PostgreSQL`, and `OpenFileGDB`.",
            "Harden text/XML vector drivers (`GML`, `KML`, `GPX`, `GeoJSON`) against exponential entity expansion, deep nesting, and huge coordinate lists via OSS-Fuzz targets.",
            "Improve `OpenFileGDB` transaction rollback integrity (e.g., restoring `.atx` attribute indexes tracked in `OSGeo/gdal#15803`) and curved-geometry (`CircularString`, `CurvePolygon`) coverage.",
        ],
    ))
    parts.append(refs_block(
        [
            ("Official GDAL Vector Drivers Index", "https://gdal.org/en/stable/drivers/vector/index.html"),
            ("OGC GeoPackage Standard", "https://www.geopackage.org/"),
            ("GeoParquet Specification", "https://geoparquet.org/"),
            ("FlatGeobuf Specification", "https://flatgeobuf.org/"),
        ],
        [
            ("GeoPackage", "https://en.wikipedia.org/wiki/GeoPackage"),
            ("Shapefile", "https://en.wikipedia.org/wiki/Shapefile"),
            ("GeoJSON", "https://en.wikipedia.org/wiki/GeoJSON"),
            ("PostGIS", "https://en.wikipedia.org/wiki/PostGIS"),
        ],
        ["gpkg_geojson_geoparquet", "shp_to_geoparquet", "geoparquet_gpkg_shp_qgis", "postgis_foss4ge2025"],
        videos,
    ))
    (CHAP_DIR / "11-vector-complete-catalog.qmd").write_text("\n".join(parts))


def write_ch12(sr: list[dict], sv: list[dict], dual: dict, mr: dict, mv: dict, videos: dict) -> None:
    parts = [
        "# Rankings & Dual-Mode (Raster + Vector) Comparison {#sec-rankings}",
        *meta_block("Beginner to Advanced", "User / Maintainer", "Composite rankings across 160 raster, 86 vector, and 15 dual-mode drivers"),
        "This chapter brings together all three rankings requested for GDAL 3.13: **raster drivers** (n=160), **vector drivers** (n=86), and **dual-mode drivers** capable of handling both raster and vector data in a single format or driver family.",
        "",
        "![Score Distribution & Tier Cutoffs](../../figures/fig10_score_distribution.png){fig-alt='Histogram showing score distributions and S/A/B/C/D tier cutoffs for raster and vector drivers.'}",
        "",
        "## Top 25 Raster Drivers",
        "",
        "![Top 25 GDAL Raster Drivers](../../figures/fig01_raster_top25.png){fig-alt='Horizontal bar chart of top 25 GDAL raster drivers by composite score.'}",
        "",
        "| Rank | Driver | Score | Tier | Cloud | Scientific | Archival | Web/Viz | Edge |",
        "|---:|---|---:|:---:|---:|---:|---:|---:|---:|",
    ]
    for d in sr[:25]:
        ps = d["profile_scores"]
        parts.append(f"| {d['rank']} | `{d['short_name']}` | **{d['overall_score']:.2f}** | {d['tier']} | {ps['cloud_native']:.1f} | {ps['scientific']:.1f} | {ps['archival']:.1f} | {ps['web_viz']:.1f} | {ps['edge_embedded']:.1f} |")

    parts += [
        "",
        "## Top 25 Vector Drivers",
        "",
        "![Top 25 GDAL Vector Drivers](../../figures/fig02_vector_top25.png){fig-alt='Horizontal bar chart of top 25 GDAL vector drivers by composite score.'}",
        "",
        "| Rank | Driver | Score | Tier | Cloud/Analytics | Desktop Edit | Web/API | Archival | Enterprise DB |",
        "|---:|---|---:|:---:|---:|---:|---:|---:|---:|",
    ]
    for d in sv[:25]:
        ps = d["profile_scores"]
        parts.append(f"| {d['rank']} | `{d['short_name']}` | **{d['overall_score']:.2f}** | {d['tier']} | {ps['cloud_analytics']:.1f} | {ps['desktop_editing']:.1f} | {ps['web_api']:.1f} | {ps['archival']:.1f} | {ps['enterprise_db']:.1f} |")

    parts += [
        "",
        "## Dual-Mode Drivers Ranking (Raster + Vector)",
        "",
        "Dual-mode drivers are ranked using a blend that rewards *both* high average quality and balance between tracks:",
        "",
        "$$S_{\\text{dual}} = 0.6 \\cdot \\frac{S_R + S_V}{2} + 0.4 \\cdot \\frac{2 S_R S_V}{S_R + S_V}$$",
        "",
        "![Dual-Mode Drivers: Raster vs Vector Score Balance](../../figures/fig03_dual_mode_matrix.png){fig-alt='Scatter plot comparing raster vs vector scores for dual-mode GDAL drivers.'}",
        "",
        "| Rank | Driver / Pair | Dual Score | Tier | Raster Score (Rank) | Vector Score (Rank) | License | Role / Architecture |",
        "|---:|---|---:|:---:|---:|---:|---|---|",
    ]
    for d in dual["ranked"]:
        parts.append(
            f"| {d['rank']} | **{d['name']}** | **{d['dual_score']:.2f}** | {d['tier']} | "
            f"{d['raster_score']:.2f} (#{d['raster_rank']}) | {d['vector_score']:.2f} (#{d['vector_rank']}) | "
            f"`{d['license_class']}` | {md_escape(d['dual_type'])} |"
        )

    parts += ["", "### Partial / Annotation-Only Dual-Mode Drivers", "", "Several GDAL drivers report both `DCAP_RASTER=YES` and `DCAP_VECTOR=YES` at runtime without functioning as general-purpose unified GIS containers:", ""]
    for note in dual["partial_dual_notes"]:
        parts.append(f"- **`{note['name']}`:** {note['note']}")

    parts += [
        "",
        "## Best-in-Class Specialist Picks (Beyond Single Composite Score)",
        "",
        "Notice an important methodological insight: our 10-category default weighting rewards *generalists* (`COG`, `GTiff`, `GPKG`). When your workload has a sharp requirement, a specialist often beats the generalist:",
        "",
        "| Specialized Workload | Best Choice | Why It Beats the Generalist |",
        "|---|---|---|",
        "| N-D labeled climate/ocean data cubes | **`Zarr`** (cloud) / **`netCDF`** (files) | Native `DCAP_MULTIDIM_RASTER`, CF conventions, arbitrary chunking & sharding |",
        "| Columnar cloud analytics on billions of vectors | **`Parquet` (GeoParquet)** | Per-column ZSTD, predicate/projection pushdown, covering bbox pruning |",
        "| Multi-user concurrent ACID vector editing | **`PostgreSQL` / PostGIS** | Full MVCC, roles, spatial SQL, GiST/BRIN indexes, replication |",
        "| Zero-server web vector streaming | **`FlatGeobuf`** (raw geom) / **`PMTiles`** (tiles) | Single-file HTTP range queries with Hilbert R-tree / tile directory |",
        "| Giant 100,000-tile raster mosaics | **`GTI`** / **`STACIT`** | Indexed vector catalog or STAC items instead of monolithic XML VRT |",
        "| Esri ArcGIS Pro interchange (open-source) | **`OpenFileGDB`** | Built-in MIT clean-room read/write, avoids closed `FileGDB` SDK |",
        "| Human-readable Unix/git streaming vectors | **`GeoJSONSeq`** | Line-delimited JSON works natively with `jq`, DuckDB, git diffs |",
        "",
    ]

    parts.append(contrib_block(
        [
            "Test multi-profile format picks (`COG` vs `Zarr`, `GPKG` vs `Parquet` vs `FlatGeobuf`) in your organization and share decision-tree feedback on where generalist rankings diverge from domain needs.",
            "Report dual-mode `GPKG` or `netCDF` interoperability issues across QGIS, PostGIS, DuckDB, and R `terra`/`sf` with reproducible CLI steps.",
            "Help triage and document partial dual-mode behaviors (`MBTiles`, `BAG`, `PDS4`, `JP2OpenJPEG` GMLJP2) so users know which capabilities are full GIS containers vs metadata annotations.",
        ],
        [
            "Improve `GPKG` raster tile pyramid performance, `ZSTD`/WebP tile support extensions, and `ogr2ogr` bulk-load defaults.",
            "Advance `Zarr` v3 sharding/consolidated metadata and `Parquet` (GeoParquet 1.1+ / Parquet geospatial types) implementations in `OSGeo/gdal`.",
            "Maintain `GDALG` (`.gdalg.json` streamed pipeline descriptors) and `GTI` / `STACIT` mosaic drivers as first-class cloud-native dual/catalog workflows.",
            "Add cross-driver equivalence tests comparing rasterized/vectorized outputs and CRS/epoch preservation across Tier S & A drivers.",
        ],
    ))
    parts.append(refs_block(
        [
            ("Official GDAL Raster Drivers Index", "https://gdal.org/en/stable/drivers/raster/index.html"),
            ("Official GDAL Vector Drivers Index", "https://gdal.org/en/stable/drivers/vector/index.html"),
            ("OGC GeoPackage Encoding Standard", "https://www.geopackage.org/"),
            ("Cloud-Native Geospatial Guide", "https://guide.cloudnativegeo.org/"),
        ],
        [
            ("Geographic information system", "https://en.wikipedia.org/wiki/Geographic_information_system"),
            ("Spatial database", "https://en.wikipedia.org/wiki/Spatial_database"),
            ("Cloud computing", "https://en.wikipedia.org/wiki/Cloud_computing"),
            ("Harmonic mean", "https://en.wikipedia.org/wiki/Harmonic_mean"),
        ],
        ["cloud_formats_foss4g", "gpkg_geojson_geoparquet", "tiles_wms_pmtiles", "state_of_gdal_2025"],
        videos,
    ))
    (CHAP_DIR / "12-rankings-and-dual-mode.qmd").write_text("\n".join(parts))


def write_app_a(sr: list[dict], sv: list[dict], videos: dict) -> None:
    parts = [
        "# Complete Raw Score Matrices (`R01`–`R55` & `V01`–`V55`) {#sec-app-scores}",
        *meta_block("Intermediate to Advanced", "User / Contributor / Maintainer", "Full 10-category numerical breakdown for all 160 raster and 86 vector drivers"),
        "Full machine-readable JSON files containing all 110 individual metric scores per driver, option lists, dependency metadata, and `gdal-autotest2` counts live in the repository at `data/scored_raster.json`, `data/scored_vector.json`, and `data/scored_dual.json`. Below are compact 10-category summary matrices for every evaluated driver.",
        "",
        "```{=latex}",
        "\\begin{landscape}",
        "\\scriptsize",
        "```",
        "",
        "## All 160 Raster Drivers — 10-Category Scores (0–100)",
        "",
        "| # | Driver | Overall | Model | SRS | Comp | Cloud | Interop | GDAL | Deps | Tests | Sec | Arch |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for d in sr:
        c = d["category_scores"]
        parts.append(
            f"| {d['rank']} | `{d['short_name']}` | {d['overall_score']:.1f} | "
            f"{c['data_model']:.0f} | {c['srs_metadata']:.0f} | {c['compression_layout']:.0f} | {c['cloud_io']:.0f} | "
            f"{c['interop_ecosystem']:.0f} | {c['driver_ergonomics']:.0f} | {c['deps_licensing']:.0f} | "
            f"{c['testing_quality']:.0f} | {c['security_resilience']:.0f} | {c['archival_viability']:.0f} |"
        )
    parts += [
        "",
        "## All 86 Vector Drivers — 10-Category Scores (0–100)",
        "",
        "| # | Driver | Overall | Model | SRS | Store | Cloud | Interop | GDAL | Deps | Tests | Sec | Arch |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for d in sv:
        c = d["category_scores"]
        parts.append(
            f"| {d['rank']} | `{d['short_name']}` | {d['overall_score']:.1f} | "
            f"{c['data_model']:.0f} | {c['srs_metadata']:.0f} | {c['storage_encoding']:.0f} | {c['indexing_cloud']:.0f} | "
            f"{c['interop_ecosystem']:.0f} | {c['driver_ergonomics']:.0f} | {c['deps_licensing']:.0f} | "
            f"{c['testing_quality']:.0f} | {c['security_resilience']:.0f} | {c['archival_viability']:.0f} |"
        )
    parts += [
        "",
        "```{=latex}",
        "\\end{landscape}",
        "```",
    ]
    parts.append(contrib_block(
        [
            "Spot-check category scores in `data/scored_raster.json` and `data/scored_vector.json` against your field experience with specific drivers and file PRs with documented counterexamples.",
            "Use the JSON datasets in `data/` to build custom domain weight profiles (e.g., Hydrography, Precision Agriculture, or Planetary Science) and share them back with the community.",
            "Verify that newly released GDAL 3.13.x / 3.14 features (such as new creation options or driver removals) are flagged for future matrix refreshes.",
        ],
        [
            "Extend `scripts/build_dataset.py` to automatically parse upstream `gdal --drivers --json` and Sphinx `.rst` option tables on future GDAL releases.",
            "Add JSON schema validation (`jsonschema`) to `scripts/verify_book.py` for `data/scored_raster.json` and `data/scored_vector.json`.",
            "Expose capability flags programmatically in `OSGeo/gdal` (`--drivers` JSON output) so automated quality scorecards need fewer manual annotations.",
        ],
    ))
    parts.append(refs_block(
        [
            ("GDAL 3.13 Raster Drivers", "https://gdal.org/en/stable/drivers/raster/index.html"),
            ("GDAL 3.13 Vector Drivers", "https://gdal.org/en/stable/drivers/vector/index.html"),
        ],
        [
            ("Benchmark (computing)", "https://en.wikipedia.org/wiki/Benchmark_(computing)"),
            ("Multi-criteria decision analysis", "https://en.wikipedia.org/wiki/Multiple-criteria_decision_analysis"),
        ],
        ["gdal_intro", "state_of_gdal_2025"],
        videos,
    ))
    (APP_DIR / "app-a-full-score-matrix.qmd").write_text("\n".join(parts))


def main() -> None:
    CHAP_DIR.mkdir(parents=True, exist_ok=True)
    APP_DIR.mkdir(parents=True, exist_ok=True)
    sr = json.loads((DATA_DIR / "scored_raster.json").read_text())
    sv = json.loads((DATA_DIR / "scored_vector.json").read_text())
    dual = json.loads((DATA_DIR / "scored_dual.json").read_text())
    mr = json.loads((DATA_DIR / "metrics_raster.json").read_text())
    mv = json.loads((DATA_DIR / "metrics_vector.json").read_text())
    deps_raw = json.loads((DATA_DIR / "dependencies.json").read_text())
    videos = json.loads((DATA_DIR / "verified_videos.json").read_text())["videos"]

    write_ch02(mr, mv, videos)
    write_ch04(deps_raw, videos)
    write_raster_catalog(sr, videos)
    write_vector_catalog(sv, videos)
    write_ch12(sr, sv, dual, mr, mv, videos)
    write_app_a(sr, sv, videos)
    print("Generated chapters 02, 04, 08, 11, 12, and appendix A.")


if __name__ == "__main__":
    main()
