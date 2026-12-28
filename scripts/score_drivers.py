#!/usr/bin/env python3
"""Deterministically score and rank all GDAL raster, vector, and dual-mode drivers
across 55 raster metrics (R01-R55) and 55 vector metrics (V01-V55).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"


def tier_for(score: float) -> str:
    if score >= 80.0:
        return "S"
    if score >= 70.0:
        return "A"
    if score >= 58.0:
        return "B"
    if score >= 45.0:
        return "C"
    return "D"


def score_track(drivers: list[dict[str, Any]], metrics_def: dict[str, Any]) -> list[dict[str, Any]]:
    cat_metrics: dict[str, list[str]] = {}
    for m in metrics_def["metrics"]:
        cat_metrics.setdefault(m["category"], []).append(m["id"])

    out = []
    for d in drivers:
        sc = d["scores"]
        cat_scores: dict[str, float] = {}
        for cid, mids in cat_metrics.items():
            avg = sum(sc[m] for m in mids) / (len(mids) * 5.0)
            cat_scores[cid] = round(avg * 100.0, 2)

        profile_scores: dict[str, float] = {}
        for pid, pdef in metrics_def["profiles"].items():
            wsum = sum(pdef["weights"].values())
            total = sum(cat_scores[cid] * (w / wsum) for cid, w in pdef["weights"].items())
            profile_scores[pid] = round(total, 2)

        general = profile_scores["general"]
        row = dict(d)
        row["category_scores"] = cat_scores
        row["profile_scores"] = profile_scores
        row["overall_score"] = general
        row["tier"] = tier_for(general)
        out.append(row)

    out.sort(key=lambda x: (-x["overall_score"], x["short_name"].lower()))
    for idx, row in enumerate(out, 1):
        row["rank"] = idx

    # Also compute per-profile ranks
    for pid in metrics_def["profiles"]:
        ranked = sorted(out, key=lambda x: (-x["profile_scores"][pid], x["short_name"].lower()))
        for idx, row in enumerate(ranked, 1):
            row.setdefault("profile_ranks", {})[pid] = idx

    return out


def build_dual_ranking(raster_scored: list[dict[str, Any]], vector_scored: list[dict[str, Any]]) -> list[dict[str, Any]]:
    r_map = {d["short_name"]: d for d in raster_scored}
    v_map = {d["short_name"]: d for d in vector_scored}

    # Pair exact matches plus documented cross-name dual pairs
    dual_defs = [
        ("GPKG", "GPKG", "GPKG", "True unified single-file container (SQLite)"),
        ("netCDF", "netCDF", "netCDF", "Unified scientific container (grids + discrete sampling geometry)"),
        ("TileDB", "TileDB", "TileDB", "Unified dense+sparse cloud array engine"),
        ("PDF", "PDF", "PDF", "Unified printable document container (raster + vector layers)"),
        ("OpenFileGDB", "OpenFileGDB", "OpenFileGDB", "MIT clean-room Esri File Geodatabase (strong vector, read raster)"),
        ("MEM", "MEM", "MEM", "Unified ephemeral in-RAM raster + vector + multidim"),
        ("VRT", "VRT", "VRT", "Virtual XML wrapper (separate raster VRT & OGR VRT specs)"),
        ("GDALG", "GDALG", "GDALG", "Streamed GDAL CLI algorithm pipeline descriptor"),
        ("GRASS", "GRASS", "GRASS", "GRASS GIS database plugin (GPL-2.0+)"),
        ("CAD", "CAD", "CAD", "AutoCAD DWG/DXF open read-oriented integration"),
        ("NGW", "NGW", "NGW", "NextGIS Web remote platform (raster + vector)"),
        ("PDS", "PDS", "PDS", "NASA PDS3 legacy planetary format (separate OGR_PDS)"),
        ("IDRISI", "RST", "IDRISI", "Clark Labs IDRISI raster/vector pair"),
        ("MiraMon", "MiraMonRaster", "MiraMonVector", "MiraMon GIS raster+vector pair"),
        ("SQLite", "SQLite", "SQLite", "SQLite/RasterLite2 raster + SpatiaLite vector"),
    ]
    rows = []
    for label, rname, vname, kind in dual_defs:
        r = r_map.get(rname)
        v = v_map.get(vname)
        if not (r and v):
            continue
        # Harmonic mean rewards balanced dual capability; arithmetic mean shows overall strength
        arith = (r["overall_score"] + v["overall_score"]) / 2.0
        harm = (2 * r["overall_score"] * v["overall_score"]) / (r["overall_score"] + v["overall_score"])
        dual_score = round(0.6 * arith + 0.4 * harm, 2)
        rows.append({
            "name": label,
            "raster_driver": rname,
            "vector_driver": vname,
            "dual_type": kind,
            "raster_score": r["overall_score"],
            "vector_score": v["overall_score"],
            "raster_rank": r["rank"],
            "vector_rank": v["rank"],
            "arithmetic_mean": round(arith, 2),
            "harmonic_mean": round(harm, 2),
            "dual_score": dual_score,
            "tier": tier_for(dual_score),
            "license_class": r["dependencies"]["license_class"] if r["dependencies"]["lic_score"] <= v["dependencies"]["lic_score"] else v["dependencies"]["license_class"],
            "built_locally": r["built_locally"] and v["built_locally"],
        })
    # Also note partial dual-mode drivers (annotation/vector-metadata only in GDAL 3.13)
    notes = [
        {"name": "MBTiles", "note": "Local GDAL 3.13.2 flags DCAP_RASTER=YES & DCAP_VECTOR=YES (raster tiles + MVT vector tiles in SQLite), though official docs list MBTiles primarily under raster drivers."},
        {"name": "BAG", "note": "Local GDAL 3.13.2 flags DCAP_RASTER=YES & DCAP_VECTOR=YES (hydrographic bathymetry + tracking list/metadata vector layer)."},
        {"name": "PDS4", "note": "Local GDAL 3.13.2 flags DCAP_RASTER=YES & DCAP_VECTOR=YES (planetary arrays + tabular vectors)."},
        {"name": "VICAR", "note": "Local GDAL 3.13.2 flags DCAP_RASTER=YES & DCAP_VECTOR=YES."},
        {"name": "FITS", "note": "Local GDAL 3.13.2 flags DCAP_RASTER=YES & DCAP_VECTOR=YES (images + binary tables)."},
        {"name": "PCIDSK", "note": "Local GDAL 3.13.2 flags DCAP_RASTER=YES & DCAP_VECTOR=YES (legacy PCI database)."},
        {"name": "JP2OpenJPEG / JP2KAK", "note": "Both flag DCAP_VECTOR=YES solely for embedded GMLJP2 annotation boxes, not general-purpose vector GIS storage."},
        {"name": "OGCAPI / PLSCENES", "note": "Remote API wrappers exposing both imagery/coverage and feature/footprint endpoints."},
    ]
    rows.sort(key=lambda x: (-x["dual_score"], x["name"].lower()))
    for idx, row in enumerate(rows, 1):
        row["rank"] = idx
    return {"ranked": rows, "partial_dual_notes": notes}


def main() -> None:
    m_raster = json.loads((DATA_DIR / "metrics_raster.json").read_text())
    m_vector = json.loads((DATA_DIR / "metrics_vector.json").read_text())
    d_raster = json.loads((DATA_DIR / "raster_drivers.json").read_text())
    d_vector = json.loads((DATA_DIR / "vector_drivers.json").read_text())

    r_scored = score_track(d_raster, m_raster)
    v_scored = score_track(d_vector, m_vector)
    dual = build_dual_ranking(r_scored, v_scored)

    (DATA_DIR / "scored_raster.json").write_text(json.dumps(r_scored, indent=2))
    (DATA_DIR / "scored_vector.json").write_text(json.dumps(v_scored, indent=2))
    (DATA_DIR / "scored_dual.json").write_text(json.dumps(dual, indent=2))

    def tier_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
        out = {t: 0 for t in "SABCD"}
        for r in rows:
            out[r["tier"]] += 1
        return out

    summary = {
        "raster_count": len(r_scored),
        "vector_count": len(v_scored),
        "dual_count": len(dual["ranked"]),
        "raster_tiers": tier_counts(r_scored),
        "vector_tiers": tier_counts(v_scored),
        "raster_top10": [(x["rank"], x["short_name"], x["overall_score"], x["tier"]) for x in r_scored[:10]],
        "vector_top10": [(x["rank"], x["short_name"], x["overall_score"], x["tier"]) for x in v_scored[:10]],
        "dual_top10": [(x["rank"], x["name"], x["dual_score"], x["raster_score"], x["vector_score"], x["tier"]) for x in dual["ranked"][:10]],
        "raster_bottom5": [(x["rank"], x["short_name"], x["overall_score"], x["tier"]) for x in r_scored[-5:]],
        "vector_bottom5": [(x["rank"], x["short_name"], x["overall_score"], x["tier"]) for x in v_scored[-5:]],
    }
    (DATA_DIR / "summary_stats.json").write_text(json.dumps(summary, indent=2))

    print("=== TOP 15 RASTER ===")
    for x in r_scored[:15]:
        print(f"  {x['rank']:3d}. {x['short_name']:15s} {x['overall_score']:6.2f} [{x['tier']}]  ({x['dependencies']['license_class']}, autotest2={x['autotest2']['lines']}L)")
    print("\n=== TOP 15 VECTOR ===")
    for x in v_scored[:15]:
        print(f"  {x['rank']:3d}. {x['short_name']:15s} {x['overall_score']:6.2f} [{x['tier']}]  ({x['dependencies']['license_class']}, autotest2={x['autotest2']['lines']}L)")
    print("\n=== DUAL-MODE ===")
    for x in dual["ranked"]:
        print(f"  {x['rank']:2d}. {x['name']:13s} dual={x['dual_score']:6.2f} (R={x['raster_score']:5.2f} #{x['raster_rank']:3d}, V={x['vector_score']:5.2f} #{x['vector_rank']:2d}) [{x['tier']}]")
    print("\nTiers R:", summary["raster_tiers"], "V:", summary["vector_tiers"])


if __name__ == "__main__":
    main()
