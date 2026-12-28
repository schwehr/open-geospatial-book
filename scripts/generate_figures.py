#!/usr/bin/env python3
"""Generate publication-quality Matplotlib figures directly from data/*.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
FIG_DIR = REPO_ROOT / "figures"

TIER_COLORS = {
    "S": "#1b7837",
    "A": "#2b83ba",
    "B": "#66c2a5",
    "C": "#fdae61",
    "D": "#d7191c",
}

LIC_COLORS = {
    "permissive": "#1b7837",
    "weak_copyleft": "#66bd63",
    "copyleft_gpl": "#fee08b",
    "restrictive_agpl": "#f46d43",
    "proprietary_closed": "#a50026",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def plot_top25(rows: list[dict], title: str, out: Path) -> None:
    top = list(reversed(rows[:25]))
    names = [f"#{d['rank']} {d['short_name']}" for d in top]
    scores = [d["overall_score"] for d in top]
    colors = [TIER_COLORS[d["tier"]] for d in top]

    fig, ax = plt.subplots(figsize=(9.5, 7.6))
    bars = ax.barh(names, scores, color=colors, edgecolor="white", linewidth=0.5)
    for bar, d in zip(bars, top):
        ax.text(bar.get_width() + 0.6, bar.get_y() + bar.get_height() / 2,
                f"{d['overall_score']:.1f} [{d['tier']}]", va="center", fontsize=8.2)
    ax.set_xlim(0, 102)
    ax.set_xlabel("Weighted Composite Score (0–100, General-Purpose Profile)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25, linestyle="--")
    # Tier legend
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=TIER_COLORS[t], label=f"Tier {t}") for t in "SABCD" if any(d["tier"] == t for d in top)]
    ax.legend(handles=handles, loc="lower right", frameon=True, fontsize=8.5)
    fig.savefig(out)
    plt.close(fig)


def plot_dual_scatter(dual: dict, out: Path) -> None:
    rows = dual["ranked"]
    fig, ax = plt.subplots(figsize=(9.0, 6.8))
    ax.plot([30, 95], [30, 95], "--", color="#bbbbbb", linewidth=1, label="Balanced (Raster = Vector)")
    for d in rows:
        color = TIER_COLORS[d["tier"]]
        ax.scatter(d["raster_score"], d["vector_score"], s=110, color=color, edgecolor="#222222", linewidth=0.7, zorder=4)
        dx, dy = 0.8, 0.7
        if d["name"] in ("TileDB",):
            dx, dy = -4.2, 1.8
        elif d["name"] in ("VRT",):
            dx, dy = -3.8, -2.5
        elif d["name"] in ("netCDF",):
            dx, dy = 0.9, 0.9
        elif d["name"] in ("OpenFileGDB",):
            dx, dy = 0.9, -1.2
        elif d["name"] in ("SQLite",):
            dx, dy = -6.8, 1.1
        elif d["name"] in ("CAD",):
            dx, dy = -4.2, 1.3
        elif d["name"] in ("GRASS",):
            dx, dy = -0.8, -2.5
        elif d["name"] in ("PDF",):
            dx, dy = 0.9, 1.0
        elif d["name"] in ("MiraMon",):
            dx, dy = 0.9, -1.4
        elif d["name"] in ("IDRISI",):
            dx, dy = 0.9, -1.2
        ax.text(d["raster_score"] + dx, d["vector_score"] + dy, f"{d['name']} ({d['dual_score']:.1f})", fontsize=8.0, zorder=5)
    ax.set_xlim(40, 88)
    ax.set_ylim(30, 93)
    ax.set_xlabel("Raster Composite Score (R01–R55)")
    ax.set_ylabel("Vector Composite Score (V01–V55)")
    ax.set_title("Dual-Mode GDAL Drivers: Raster vs. Vector Score Balance")
    ax.grid(alpha=0.25, linestyle="--")
    ax.legend(loc="upper left", fontsize=8.5)
    fig.savefig(out)
    plt.close(fig)


def plot_heatmap(rows: list[dict], metrics_def: dict, title: str, out: Path, n: int = 20) -> None:
    top = rows[:n]
    cats = metrics_def["categories"]
    cat_ids = [c["id"] for c in cats]
    cat_labels = [c["name"].replace(" & ", "\n& ").replace(", ", ",\n") for c in cats]
    mat = np.array([[d["category_scores"][cid] for cid in cat_ids] for d in top])

    fig, ax = plt.subplots(figsize=(11.5, 7.6))
    im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(cat_ids)))
    ax.set_xticklabels(cat_labels, fontsize=7.6, rotation=28, ha="right")
    ax.set_yticks(range(len(top)))
    ax.set_yticklabels([f"#{d['rank']} {d['short_name']} ({d['overall_score']:.1f})" for d in top], fontsize=8.5)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            ax.text(j, i, f"{val:.0f}", ha="center", va="center", fontsize=7.2,
                    color="white" if val >= 68 else "#111111")
    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("Category Score (0–100)")
    ax.set_title(title)
    fig.savefig(out)
    plt.close(fig)


def plot_profile_bump(rows: list[dict], metrics_def: dict, title: str, out: Path, track_drivers: list[str]) -> None:
    profiles = list(metrics_def["profiles"].keys())
    plabels = [metrics_def["profiles"][p]["label"].replace(" (Default)", "").replace(" & ", "\n& ") for p in profiles]
    rmap = {d["short_name"]: d for d in rows}
    fig, ax = plt.subplots(figsize=(10.5, 6.0))
    cmap = plt.get_cmap("tab10")
    for idx, sn in enumerate(track_drivers):
        if sn not in rmap:
            continue
        d = rmap[sn]
        ys = [d["profile_ranks"][p] for p in profiles]
        ax.plot(range(len(profiles)), ys, marker="o", linewidth=2.2, markersize=6, color=cmap(idx % 10), label=sn)
        ax.text(len(profiles) - 0.92, ys[-1], f" {sn} (#{ys[-1]})", va="center", fontsize=7.8, color=cmap(idx % 10))
    ax.invert_yaxis()
    ax.set_xticks(range(len(profiles)))
    ax.set_xticklabels(plabels, fontsize=8.0)
    ax.set_xlim(-0.2, len(profiles) + 0.5)
    ax.set_ylabel("Rank (1 = Best)")
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    fig.savefig(out)
    plt.close(fig)


def plot_autotest2(sr: list[dict], sv: list[dict], out: Path) -> None:
    r_tested = sorted([d for d in sr if d["autotest2"]["lines"] > 0], key=lambda x: -x["autotest2"]["lines"])[:16]
    v_tested = sorted([d for d in sv if d["autotest2"]["lines"] > 0], key=lambda x: -x["autotest2"]["lines"])[:16]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 6.1))
    for ax, items, heading in [
        (ax1, list(reversed(r_tested)), "Raster Drivers in gdal-autotest2 (Top 16 by LOC)"),
        (ax2, list(reversed(v_tested)), "Vector Drivers in gdal-autotest2 (Top 16 by LOC)"),
    ]:
        labels = [d["short_name"] for d in items]
        lines = [d["autotest2"]["lines"] for d in items]
        colors = ["#d7191c" if d["dependencies"]["source_inspection_prohibited"] else ("#2b83ba" if d["autotest2"]["fuzzers"] > 0 else "#74add1") for d in items]
        bars = ax.barh(labels, lines, color=colors)
        for bar, d in zip(bars, items):
            f_tag = f" [+{d['autotest2']['fuzzers']} fuzz]" if d["autotest2"]["fuzzers"] > 0 else ""
            l_tag = " ⚠NO-SRC" if d["dependencies"]["source_inspection_prohibited"] else ""
            ax.text(bar.get_width() + 200, bar.get_y() + bar.get_height() / 2,
                    f"{d['autotest2']['lines']:,}L{f_tag}{l_tag}", va="center", fontsize=7.2)
        ax.set_xlim(0, max(lines) * 1.38)
        ax.set_xlabel("Test Code Lines (Python + C++, excl. SDK source)")
        ax.set_title(heading, fontsize=10.5)
        ax.grid(axis="x", alpha=0.25, linestyle="--")

    from matplotlib.patches import Patch
    fig.legend(
        handles=[
            Patch(facecolor="#2b83ba", label="Open-source + dedicated fuzzer"),
            Patch(facecolor="#74add1", label="Open-source (no dedicated fuzzer in autotest2)"),
            Patch(facecolor="#d7191c", label="Closed-source SDK (tests only, e.g. JP2KAK)"),
        ],
        loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.04)
    )
    fig.suptitle("Empirical Test Depth & Fuzzing Evidence from schwehr/gdal-autotest2", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0.03, 1, 0.96])
    fig.savefig(out)
    plt.close(fig)


def plot_licenses(sr: list[dict], sv: list[dict], out: Path) -> None:
    classes = ["permissive", "weak_copyleft", "copyleft_gpl", "restrictive_agpl", "proprietary_closed"]
    labels = ["Permissive\n(MIT/BSD/Apache/PD)", "Weak Copyleft\n(LGPL/MPL)", "Copyleft\n(GPL)", "Restrictive\n(AGPL/SSPL)", "Proprietary\nClosed SDK"]
    r_cnt = [sum(1 for d in sr if d["dependencies"]["license_class"] == c) for c in classes]
    v_cnt = [sum(1 for d in sv if d["dependencies"]["license_class"] == c) for c in classes]

    x = np.arange(len(classes))
    w = 0.36
    fig, ax = plt.subplots(figsize=(9.5, 4.9))
    b1 = ax.bar(x - w / 2, r_cnt, w, label="Raster Drivers (n=160)", color="#2b83ba")
    b2 = ax.bar(x + w / 2, v_cnt, w, label="Vector Drivers (n=86)", color="#fdae61")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, h + 1.5, str(int(h)), ha="center", fontsize=8.2)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.6)
    ax.set_ylabel("Number of Drivers")
    ax.set_title("License Class Distribution Across Official GDAL 3.13 Drivers")
    ax.legend(frameon=True, fontsize=9)
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    fig.savefig(out)
    plt.close(fig)


def plot_score_dist(sr: list[dict], sv: list[dict], out: Path) -> None:
    rs = [d["overall_score"] for d in sr]
    vs = [d["overall_score"] for d in sv]
    bins = np.arange(25, 95, 5)
    fig, ax = plt.subplots(figsize=(9.6, 5.0))
    ax.hist(rs, bins=bins, alpha=0.68, color="#2b83ba", edgecolor="white", label=f"Raster (n={len(rs)}, median={np.median(rs):.1f})")
    ax.hist(vs, bins=bins, alpha=0.68, color="#e66101", edgecolor="white", label=f"Vector (n={len(vs)}, median={np.median(vs):.1f})")
    for cutoff, tlabel in [(45, "C"), (58, "B"), (70, "A"), (80, "S")]:
        ax.axvline(cutoff, color="#444444", linestyle="--", linewidth=0.9)
        ax.text(cutoff + 0.4, ax.get_ylim()[1] * 0.93, f"Tier {tlabel}", fontsize=8.0, color="#333333")
    ax.set_xlabel("Overall Weighted Score (0–100)")
    ax.set_ylabel("Driver Count")
    ax.set_title("Score Distribution & Tier Cutoffs: All 160 Raster & 86 Vector Drivers")
    ax.legend(loc="upper left", frameon=True, fontsize=9)
    ax.grid(axis="y", alpha=0.22, linestyle="--")
    fig.savefig(out)
    plt.close(fig)


def plot_stack_architecture(out: Path) -> None:
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(10.5, 6.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc, ec="#1f2937", title_fs=10, sub_fs=7.8):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.8",
                           facecolor=fc, edgecolor=ec, linewidth=1.3)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center",
                fontsize=title_fs, fontweight="bold", color="#111827")
        if sub:
            ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center",
                    fontsize=sub_fs, color="#374151")

    # Layer 4: Downstream ecosystem
    ax.text(1.5, 93, "Ecosystem & Applications", fontsize=9.5, fontweight="bold", color="#4b5563")
    eco = [
        (3, 81, 17, 9, "QGIS", "Desktop GIS"),
        (22, 81, 17, 9, "PostGIS", "Spatial SQL (GPL-2+)"),
        (41, 81, 18, 9, "GeoPandas / Xarray", "Python Analytics"),
        (61, 81, 17, 9, "DuckDB / Sedona", "Lakehouse SQL"),
        (80, 81, 17, 9, "MapServer / TiTiler", "Web Tile Services"),
    ]
    for args in eco:
        box(*args, "#eef2ff", ec="#4f46e5", title_fs=9.2, sub_fs=7.3)

    # Layer 3: Language bindings
    ax.text(1.5, 73.5, "Language Bindings & Bridges", fontsize=9.5, fontweight="bold", color="#4b5563")
    binds = [
        (3, 60.5, 22, 10.5, "Python", "pyproj | shapely | osgeo\nrasterio | pyogrio"),
        (27, 60.5, 18, 10.5, "R Spatial", "sf | terra | stars | lwgeom"),
        (47, 60.5, 22, 10.5, "Systems & JVM", "C/C++ | Rust (geo/gdal)\nJava | Go"),
        (71, 60.5, 26, 10.5, "WebAssembly & CLI", "projinfo | geosop | gdal\nPyodide / Wasm"),
    ]
    for args in binds:
        box(*args, "#ecfeff", ec="#0891b2", title_fs=9.0, sub_fs=7.0)

    # Layer 2: Core Trio
    ax.text(1.5, 53.5, "Core C/C++ Open Geospatial Trio", fontsize=9.5, fontweight="bold", color="#4b5563")
    box(3, 29.5, 25.5, 20, "PROJ 9.x (MIT/X)",
        "Geodesy, ISO 19111, proj.db\nLate-binding pipelines & grids\nlibproj | projinfo | cs2cs | cct",
        "#dcfce7", ec="#15803d", title_fs=10.2, sub_fs=7.3)
    box(35.5, 29.5, 25.5, 20, "GEOS 3.x (LGPL-2.1+)",
        "Planar Topology & Predicates\nOverlayNG | RelateNG | STRtree\nlibgeos_c (C ABI) | geosop",
        "#fef3c7", ec="#b45309", title_fs=10.2, sub_fs=7.3)
    box(71.5, 29.5, 25.5, 20, "GDAL 3.x (MIT/X)",
        "160+ Raster & 86+ Vector Drivers\nBlock Cache | Warper | VSI | Arrow\nlibgdal | gdal CLI | OGRSpatialRef",
        "#dbeafe", ec="#1d4ed8", title_fs=10.2, sub_fs=7.2)

    # Arrows between Core Trio
    ax.annotate("", xy=(35.5, 39.5), xytext=(28.5, 39.5), arrowprops=dict(arrowstyle="<-", color="#15803d", lw=1.6, mutation_scale=12))
    ax.annotate("", xy=(71.5, 44.5), xytext=(28.5, 44.5), arrowprops=dict(arrowstyle="->", color="#15803d", lw=1.5, connectionstyle="arc3,rad=-0.22", mutation_scale=12))
    ax.text(49.5, 53.5, "OGRSpatialReference / Warper CRS", ha="center", fontsize=7.2, color="#15803d", fontweight="bold")
    ax.annotate("", xy=(71.5, 36.5), xytext=(61.0, 36.5), arrowprops=dict(arrowstyle="->", color="#b45309", lw=1.6, mutation_scale=12))
    ax.text(66.2, 39.2, "OGR\nGeom", ha="center", va="bottom", fontsize=6.8, color="#b45309", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))

    # Layer 1: Substrate
    ax.text(1.5, 22.5, "System, Codec & Storage Substrate", fontsize=9.5, fontweight="bold", color="#4b5563")
    box(3, 4.5, 29.5, 14.5, "SQLite 3 + libcurl + OpenSSL", "proj.db, GPKG\nHTTP Range / S3 / GCS", "#f3f4f6", ec="#6b7280", title_fs=8.8, sub_fs=7.2)
    box(35.2, 4.5, 29.5, 14.5, "libtiff + Zstd + DEFLATE + LERC", "Tiled Raster Codecs\n& Lossless/Lossy Compression", "#f3f4f6", ec="#6b7280", title_fs=8.6, sub_fs=7.2)
    box(67.5, 4.5, 29.5, 14.5, "Arrow / Parquet + HDF5 / NetCDF", "Columnar Vector &\nMultidimensional Array I/O", "#f3f4f6", ec="#6b7280", title_fs=8.6, sub_fs=7.2)

    ax.set_title("The Open Geospatial Stack Architecture: PROJ, GEOS, and GDAL", fontsize=13, fontweight="bold", pad=10)
    fig.savefig(out)
    plt.close(fig)


def plot_float_precision_earth(out: Path) -> None:
    mags = np.logspace(0, 7.6, 300)
    ulp_f32 = np.spacing(mags.astype(np.float32)).astype(np.float64)
    ulp_f64 = np.spacing(mags.astype(np.float64))

    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    ax.loglog(mags, ulp_f32, color="#d7191c", linewidth=2.3, label="IEEE 754 float32 (24-bit significand)")
    ax.loglog(mags, ulp_f64, color="#2b83ba", linewidth=2.3, label="IEEE 754 float64 (53-bit significand)")

    for thresh, lbl, col in [(1e-3, "1 mm", "#6b7280"), (1e-2, "1 cm", "#6b7280"), (1.0, "1 m", "#4b5563")]:
        ax.axhline(thresh, color=col, linestyle=":", linewidth=1.0)
        ax.text(1.3, thresh * 1.35, lbl, fontsize=8.2, color=col)

    callouts = [
        (5e5, "UTM Easting\n(500 km)", (8e2, 4e-4)),
        (5e6, "UTM Northing\n(5,000 km)", (1.8e4, 8e-5)),
        (2e7, "Web Mercator\n(20,037 km)", (3.5e5, 8e-6)),
    ]
    for xval, lbl, text_xy in callouts:
        ax.axvline(xval, color="#9ca3af", linestyle="--", linewidth=0.9)
        u32 = float(np.spacing(np.float32(xval)))
        ax.scatter([xval], [u32], color="#d7191c", s=45, zorder=5)
        ax.annotate(f"{lbl}\nf32 ULP={u32:.2f} m", xy=(xval, u32), xytext=text_xy,
                    arrowprops=dict(arrowstyle="->", color="#d7191c", lw=1.0, connectionstyle="arc3,rad=0.12"),
                    fontsize=7.8, color="#7f1d1d",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#fff5f5", ec="#fca5a5", lw=0.7))

    ax.set_ylim(1e-17, 1e2)
    ax.set_xlabel("Coordinate Magnitude |x| (meters)")
    ax.set_ylabel("ULP Spacing (meters between adjacent floats)")
    ax.set_title("IEEE 754 Floating-Point Resolution vs. Planetary Coordinate Magnitude", pad=12)
    ax.legend(loc="lower right", frameon=True, fontsize=9)
    ax.grid(True, which="both", alpha=0.22, linestyle="--")
    fig.savefig(out)
    plt.close(fig)


def plot_geodesy_projection_distortion(out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.8))

    # Panel A: Ellipsoid vs Geoid vs Terrain schematic
    x = np.linspace(0, 10, 300)
    ell = 0.05 * (x - 5) ** 2 * (-0.3) + 1.5
    geoid = ell + 0.65 + 0.25 * np.sin(x * 0.9)
    terrain = geoid + 1.1 + 0.55 * np.sin(x * 1.4 - 0.5) + 0.25 * np.cos(x * 2.8)
    ax1.plot(x, ell, "--", color="#2b83ba", lw=2.0, label="Reference Ellipsoid (GRS80 / WGS84)")
    ax1.plot(x, geoid, "-", color="#1b7837", lw=2.2, label="Geoid (equipotential MSL)")
    ax1.fill_between(x, ell, terrain, color="#e5e7eb", alpha=0.35)
    ax1.plot(x, terrain, "-", color="#8c510a", lw=2.4, label="Topographic Surface")

    xi = 165
    xv = x[xi]
    ax1.annotate("", xy=(xv, terrain[xi]), xytext=(xv, ell[xi]), arrowprops=dict(arrowstyle="<->", color="#111827", lw=1.4))
    ax1.text(xv + 0.18, (terrain[xi] + ell[xi]) / 2, "h (ellipsoidal)", fontsize=8.2, va="center")
    xi2 = 62
    xv2 = x[xi2]
    ax1.annotate("", xy=(xv2, terrain[xi2]), xytext=(xv2, geoid[xi2]), arrowprops=dict(arrowstyle="<->", color="#8c510a", lw=1.3))
    ax1.text(xv2 - 0.15, (terrain[xi2] + geoid[xi2]) / 2 + 0.05, "H (orthometric)", fontsize=8.0, color="#8c510a", ha="right")
    ax1.annotate("", xy=(xv2, geoid[xi2]), xytext=(xv2, ell[xi2]), arrowprops=dict(arrowstyle="<->", color="#1b7837", lw=1.3))
    ax1.text(xv2 - 0.15, (geoid[xi2] + ell[xi2]) / 2, "N (undulation)", fontsize=8.0, color="#1b7837", ha="right")

    ax1.set_title("(a) Vertical Height Surfaces: h = H + N")
    ax1.set_xticks([])
    ax1.set_yticks([])
    ax1.set_ylim(0.5, 4.7)
    ax1.legend(loc="lower left", fontsize=7.8, frameon=True)

    # Panel B: Scale distortion k vs latitude
    lat = np.linspace(0, 82, 300)
    phi = np.deg2rad(lat)
    k_web_merc = 1.0 / np.cos(phi)
    area_web_merc = k_web_merc ** 2
    # UTM edge (3 deg from central meridian) approximate scale k = k0 * (1 + 0.5 * (dl*cos(phi))^2)
    dl = np.deg2rad(3.0)
    k_utm_edge = 0.9996 * (1.0 + 0.5 * (dl * np.cos(phi)) ** 2)
    k_utm_center = np.full_like(lat, 0.9996)

    ax2.semilogy(lat, k_web_merc, color="#d7191c", lw=2.2, label="Web Mercator linear scale k = sec(phi)")
    ax2.semilogy(lat, area_web_merc, color="#f46d43", lw=1.8, linestyle="--", label="Web Mercator area scale k^2")
    ax2.semilogy(lat, k_utm_edge, color="#2b83ba", lw=2.0, label="UTM zone edge (3 deg off CM, k0=0.9996)")
    ax2.semilogy(lat, k_utm_center, color="#1b7837", lw=1.8, linestyle=":", label="UTM central meridian (k0=0.9996)")
    ax2.set_xlabel("Latitude (degrees)")
    ax2.set_ylabel("Scale Factor (log scale)")
    ax2.set_title("(b) Projection Scale & Area Distortion vs. Latitude")
    ax2.set_ylim(0.95, 60)
    ax2.legend(loc="upper left", fontsize=7.6, frameon=True)
    ax2.grid(True, which="both", alpha=0.22, linestyle="--")

    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_resampling_kernels(out: Path) -> None:
    x = np.linspace(-3.2, 3.2, 1200)
    k_nearest = np.where((x >= -0.5) & (x < 0.5), 1.0, 0.0)
    k_bilinear = np.maximum(0.0, 1.0 - np.abs(x))
    ax_a = -0.5
    ax_abs = np.abs(x)
    k_bicubic = np.where(
        ax_abs <= 1.0,
        (ax_a + 2.0) * ax_abs ** 3 - (ax_a + 3.0) * ax_abs ** 2 + 1.0,
        np.where(ax_abs < 2.0, ax_a * ax_abs ** 3 - 5.0 * ax_a * ax_abs ** 2 + 8.0 * ax_a * ax_abs - 4.0 * ax_a, 0.0),
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        sinc_x = np.where(x == 0, 1.0, np.sin(np.pi * x) / (np.pi * x))
        sinc_xa = np.where(x == 0, 1.0, np.sin(np.pi * x / 3.0) / (np.pi * x / 3.0))
    k_lanczos3 = np.where(ax_abs < 3.0, sinc_x * sinc_xa, 0.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6))
    ax1.plot(x, k_nearest, label="Nearest (box)", lw=1.8, color="#6b7280")
    ax1.plot(x, k_bilinear, label="Bilinear (triangle)", lw=2.0, color="#2b83ba")
    ax1.plot(x, k_bicubic, label="Bicubic (Keys a=-0.5)", lw=2.0, color="#e66101")
    ax1.plot(x, k_lanczos3, label="Lanczos-3 (windowed sinc)", lw=2.1, color="#1b7837")
    ax1.axhline(0, color="#999999", lw=0.7)
    ax1.set_title("(a) Spatial Interpolation Kernels h(x)")
    ax1.set_xlabel("Pixel offset x")
    ax1.set_ylabel("Kernel weight")
    ax1.legend(loc="upper right", fontsize=8, frameon=True)
    ax1.grid(True, alpha=0.22, linestyle="--")

    # Frequency response via numerical FFT
    dx = x[1] - x[0]
    freqs = np.fft.rfftfreq(len(x), d=dx)
    mask = freqs <= 1.5
    for ker, lbl, col in [
        (k_nearest, "Nearest", "#6b7280"),
        (k_bilinear, "Bilinear", "#2b83ba"),
        (k_bicubic, "Bicubic (a=-0.5)", "#e66101"),
        (k_lanczos3, "Lanczos-3", "#1b7837"),
    ]:
        mag = np.abs(np.fft.rfft(ker)) * dx
        mag /= mag[0]
        ax2.plot(freqs[mask], mag[mask], lw=2.0, color=col, label=lbl)
    ax2.axvline(0.5, color="#d7191c", linestyle="--", lw=1.2, label="Nyquist (0.5 cycles/px)")
    ax2.set_title("(b) Frequency Magnitude Response |H(f)|")
    ax2.set_xlabel("Spatial frequency f (cycles / pixel)")
    ax2.set_ylabel("Normalized gain")
    ax2.set_ylim(0, 1.08)
    ax2.legend(loc="upper right", fontsize=8, frameon=True)
    ax2.grid(True, alpha=0.22, linestyle="--")

    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    sr = json.loads((DATA_DIR / "scored_raster.json").read_text())
    sv = json.loads((DATA_DIR / "scored_vector.json").read_text())
    dual = json.loads((DATA_DIR / "scored_dual.json").read_text())
    mr = json.loads((DATA_DIR / "metrics_raster.json").read_text())
    mv = json.loads((DATA_DIR / "metrics_vector.json").read_text())

    plot_top25(sr, "Top 25 GDAL Raster Drivers (55 Metrics, General-Purpose Profile)", FIG_DIR / "fig01_raster_top25.png")
    plot_top25(sv, "Top 25 GDAL Vector Drivers (55 Metrics, General-Purpose Profile)", FIG_DIR / "fig02_vector_top25.png")
    plot_dual_scatter(dual, FIG_DIR / "fig03_dual_mode_matrix.png")
    plot_heatmap(sr, mr, "Category Profile Heatmap — Top 20 GDAL Raster Drivers", FIG_DIR / "fig04_raster_heatmap.png", n=20)
    plot_heatmap(sv, mv, "Category Profile Heatmap — Top 20 GDAL Vector Drivers", FIG_DIR / "fig05_vector_heatmap.png", n=20)
    plot_profile_bump(sr, mr, "Raster Rank Stability Across 6 Use-Case Profiles", FIG_DIR / "fig06_profile_bump_raster.png",
                      ["COG", "GTiff", "Zarr", "GPKG", "netCDF", "VRT", "TileDB", "JP2OpenJPEG", "JP2KAK", "MRF"])
    plot_profile_bump(sv, mv, "Vector Rank Stability Across 6 Use-Case Profiles", FIG_DIR / "fig07_profile_bump_vector.png",
                      ["GPKG", "PostgreSQL", "Parquet", "SQLite", "OpenFileGDB", "Arrow", "FlatGeobuf", "TileDB", "PMTiles", "GeoJSONSeq"])
    plot_autotest2(sr, sv, FIG_DIR / "fig08_autotest2_coverage.png")
    plot_licenses(sr, sv, FIG_DIR / "fig09_license_distribution.png")
    plot_score_dist(sr, sv, FIG_DIR / "fig10_score_distribution.png")
    plot_stack_architecture(FIG_DIR / "fig11_stack_architecture.png")
    plot_float_precision_earth(FIG_DIR / "fig12_float_precision_earth.png")
    plot_geodesy_projection_distortion(FIG_DIR / "fig13_geodesy_projection_distortion.png")
    plot_resampling_kernels(FIG_DIR / "fig14_resampling_kernels.png")
    print(f"Generated 14 figures in {FIG_DIR}")


if __name__ == "__main__":
    main()
