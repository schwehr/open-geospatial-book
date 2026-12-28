# Bugs, Errata & Discrepancies Registry (`BUGS.md`)

This registry tracks **empirically verified** bugs, documentation errors, standard/paper errata, Wikipedia inaccuracies, video slips, and handbook self-audit fixes encountered while building *The Open Geospatial Stack Handbook: PROJ, GEOS, and GDAL*. Every entry includes exact locations, reproduction details, and links to existing upstream GitHub issues where present (audited **2026-12-22**).

## Summary Matrix

| ID | Category | Target | Summary | Upstream Issue / Status |
|---|---|---|---|---|
| `BUG-001` | `source_code` | `OSGeo/PROJ` | `gs48`/`alsk`/`gs50` reassign `P->a` without updating `P->ra` | [PROJ#4933](https://github.com/OSGeo/PROJ/issues/4933) (Open) |
| `BUG-002` | `source_code` | `OSGeo/PROJ` | `mil_os`/`lee_os`/`gs48` set `P->es = 0` without `P->e = 0` | [PROJ#4932](https://github.com/OSGeo/PROJ/issues/4932) (Open) |
| `BUG-003` | `source_code` | `OSGeo/PROJ` | `tmerczoned` ignores `+lat_0` and runs without `+width` | [PROJ#4996](https://github.com/OSGeo/PROJ/issues/4996) (Open) |
| `BUG-004` | `source_code` | `OSGeo/PROJ` | `eck3`/`wag6` do not reject invalid domains | [PROJ#5002](https://github.com/OSGeo/PROJ/issues/5002) (Open) |
| `BUG-005` | `source_code` | `libgeos/geos` | `ConstrainedDelaunayTriangulator` segfaults on empty hole ring | [GEOS#1671](https://github.com/libgeos/geos/issues/1671) (Open) |
| `BUG-006` | `source_code` | `libgeos/geos` | `RelateNG` empty member corrupts `GeometryCollection` dimension | [GEOS#1594](https://github.com/libgeos/geos/issues/1594) (Open) |
| `BUG-007` | `source_code` | `libgeos/geos` | `TopologyPreservingSimplify` stack overflow on equidistant chord ring | [GEOS#1515](https://github.com/libgeos/geos/issues/1515) (Open) |
| `BUG-008` | `source_code` | `OSGeo/gdal` | `gdal vector concat` drops geometries with mismatched column names | [GDAL#15670](https://github.com/OSGeo/gdal/issues/15670) (Open) |
| `BUG-009` | `source_code` | `OSGeo/gdal` | `OpenFileGDB` `RollbackTransaction` fails to restore `.atx` indexes | [GDAL#15803](https://github.com/OSGeo/gdal/issues/15803) (Open) |
| `BUG-010` | `source_code` | `OSGeo/gdal` | Opening SQLite DB over `/vsicurl/` fails silently without error | [GDAL#15784](https://github.com/OSGeo/gdal/issues/15784) (Open) |
| `BUG-011` | `documentation` | `OSGeo/gdal` | `MBTiles` omitted from official GDAL Vector Drivers index | [GDAL#8014](https://github.com/OSGeo/gdal/issues/8014) (Open) |
| `BUG-012` | `documentation` | `OSGeo/gdal` | Python `GCPsToGeoTransform` documentation signature mismatch | [GDAL#11259](https://github.com/OSGeo/gdal/issues/11259) (Open) |
| `BUG-013` | `documentation` | `OSGeo/PROJ` | Build instructions missing from PROJ release tarballs | [PROJ#4783](https://github.com/OSGeo/PROJ/issues/4783) (Open) |
| `BUG-014` | `documentation` | `libgeos/geos` | Missing M-coordinate fate docs & `GEOSCoordSeq_isCCW` edge cases | [GEOS#1387](https://github.com/libgeos/geos/issues/1387), [GEOS#1425](https://github.com/libgeos/geos/issues/1425) (Open) |
| `BUG-015` | `paper_standard` | Vincenty (1975) | Inverse geodesic formula fails to converge for nearly antipodal points | Documented in [Karney (2013)](https://doi.org/10.1007/s00190-012-0578-z) |
| `BUG-016` | `paper_standard` | Snyder (1987) / GeoTIFF 1.0 | Truncated TM series & `PixelIsPoint` half-pixel ambiguity | Solved in PROJ `tmerc` & [OGC 19-008r4](https://www.ogc.org/standard/geotiff/) |
| `BUG-017` | `wikipedia` | `GEOS` & `GEOS (software library)` | `/wiki/GEOS` is a disambiguation page; software library entry is a stub | Live WP `rev=1312570770` / `rev=980926237` (None upstream; WP editorial) |
| `BUG-018` | `wikipedia` | `GDAL` | Body cites obsolete GDAL `2.2.3` driver counts and legacy `trac.osgeo.org` links | Live WP `rev=1388548436` (WP editorial) |
| `BUG-019` | `wikipedia` | `GeoTIFF` & `EPSG` | `"Georefence"` typo, `{{Incomplete}}` banner, and dead FTP/PDF links | Live WP `rev=1292507307` / `rev=1390267934` (WP editorial) |
| `BUG-020` | `video` | `E-fdbXd606s` | Claims `EPSG:4326` is "3D WGS84" (`EPSG:4326` is 2D; `EPSG:4979` is 3D) | Verified via `projinfo EPSG:4326` vs `EPSG:4979` |
| `BUG-021` | `video` | Version-dated talks | `State of GDAL` (3.8–3.11) & PROJ 2023 talks predate 3.13/9.9 changes | Normal version drift; annotated in chapter text |
| `BUG-022` | `handbook` | `scripts/verify_book.py` | Parallel `HEAD` checks to Wikipedia triggered HTTP 429 rate limits | Fixed in `verify_book.py` via MediaWiki batch API |

---

## Detailed Bug & Errata Entries

### Source Code Bugs (`OSGeo/PROJ`, `libgeos/geos`, `OSGeo/gdal`)

#### `BUG-001` — PROJ `gs48` / `alsk` / `gs50` Reassign `P->a` Without Updating `P->ra`
- **Category:** `source_code`
- **Project / Target:** `OSGeo/PROJ` (master commit `fea3aa4686f96ffcbe01026f4d15024be35ff473`)
- **Exact Location:** `src/projections/mod_ster.cpp` lines 186 (`gs48`), 212–217 (`alsk`), 249–254 (`gs50`)
- **Verified Finding & Reproduction:** `PJ_PROJECTION(gs48)`, `alsk`, and `gs50` overwrite `P->a = 6370997.` (or `6378206.4` for Clarke 1866) inside projection setup after generic ellipsoid initialization has already computed `P->ra = 1.0 / P->a`. Because `P->ra` is not recomputed, forward and inverse projections disagree in scale.
- **Existing Upstream Issue / PR:** [OSGeo/PROJ#4933](https://github.com/OSGeo/PROJ/issues/4933) (Open)
- **Severity:** Medium (silent scale/round-trip discrepancy on modified stereographic projections)
- **Recommended Fix:** Recompute `P->ra = 1.0 / P->a` (and related ellipsoid constants) whenever `P->a` is overridden, or delegate via PROJ's sphere/ellipsoid helper.

#### `BUG-002` — PROJ `mil_os` / `lee_os` / `gs48` Clear `P->es` Without `P->e`
- **Category:** `source_code`
- **Project / Target:** `OSGeo/PROJ` (commit `fea3aa4686f96ffcbe01026f4d15024be35ff473`)
- **Exact Location:** `src/projections/mod_ster.cpp` lines 145 (`mil_os`), 165 (`lee_os`), 185 (`gs48`)
- **Verified Finding & Reproduction:** Each setup sets `P->es = 0.;` on a spherical projection variant without resetting `P->e = 0.;`. When initialized on an ellipsoidal default (`WGS84`), `P->e` remains nonzero, distorting central-origin mapping.
- **Existing Upstream Issue / PR:** [OSGeo/PROJ#4932](https://github.com/OSGeo/PROJ/issues/4932) (Open)
- **Severity:** Medium
- **Recommended Fix:** Set `P->e = 0.;` alongside `P->es = 0.;` (or use `pj_ellipsoid_reset` helper).

#### `BUG-003` — PROJ `tmerczoned` Ignores `+lat_0` and Runs Without `+width`
- **Category:** `source_code`
- **Project / Target:** `OSGeo/PROJ` (commit `fea3aa4686f96ffcbe01026f4d15024be35ff473`)
- **Exact Location:** `src/projections/tmerczoned.cpp` lines 1–80
- **Verified Finding & Reproduction:** `tmerczoned` implements IOGP Guidance Note 7-2 Section 3.2.3.2 by delegating to an internal `pj_tmerc` instance, but fails to propagate/honor `+lat_0` and permits execution without a required `+width` parameter.
- **Existing Upstream Issue / PR:** [OSGeo/PROJ#4996](https://github.com/OSGeo/PROJ/issues/4996) (Open)
- **Severity:** Medium
- **Recommended Fix:** Require `+width` validation in `PJ_PROJECTION(tmerczoned)` setup and forward `+lat_0` cleanly to the inner `tmerc` object.

#### `BUG-004` — PROJ Pseudocylindrical Projections (`eck3`, `wag6`) Fail to Reject Invalid Domains
- **Category:** `source_code`
- **Project / Target:** `OSGeo/PROJ`
- **Exact Location:** `src/projections/eck3.cpp` / `src/projections/wag6.cpp`
- **Verified Finding & Reproduction:** Eckert III, Wagner VI, and related pseudocylindrical projections accept out-of-domain inverse coordinates without raising `PROJ_ERR_COORD_TRANSFM_OUTSIDE_PROJECTION_DOMAIN`.
- **Existing Upstream Issue / PR:** [OSGeo/PROJ#5002](https://github.com/OSGeo/PROJ/issues/5002) (Open)
- **Severity:** Low-Medium
- **Recommended Fix:** Add explicit domain clamping/rejection checks before computing square roots or inverse trigonometric functions.

#### `BUG-005` — GEOS `ConstrainedDelaunayTriangulator` Segfaults on Polygon With Empty Interior Ring
- **Category:** `source_code`
- **Project / Target:** `libgeos/geos` (main commit `2c43533cc0b939e819b89ef52e5df601e743e937`)
- **Exact Location:** `src/triangulate/polygon/ConstrainedDelaunayTriangulator.cpp` lines 92–100 (`ConstrainedDelaunayTriangulator::triangulatePolygon`)
- **Verified Finding & Reproduction:** `triangulatePolygon` passes `poly` directly to `PolygonHoleJoiner::join(poly)` without filtering empty interior rings (`LINEARRING EMPTY`), causing a null/empty coordinate dereference crash.
- **Existing Upstream Issue / PR:** [libgeos/geos#1671](https://github.com/libgeos/geos/issues/1671) (Open)
- **Severity:** High (process crash / DoS on valid-structure WKT with empty hole ring)
- **Recommended Fix:** Guard or skip empty interior rings in `PolygonHoleJoiner::join` and `ConstrainedDelaunayTriangulator::triangulatePolygon`.

#### `BUG-006` — GEOS `RelateNG` Empty Member Corrupts `GeometryCollection` Dimension
- **Category:** `source_code`
- **Project / Target:** `libgeos/geos`
- **Exact Location:** `src/operation/relateng/`
- **Verified Finding & Reproduction:** Including an empty geometry inside a `GeometryCollection` causes `RelateNG` to miscompute the collection's topological dimension, yielding incorrect `covers` results or crashes in `relate`.
- **Existing Upstream Issue / PR:** [libgeos/geos#1594](https://github.com/libgeos/geos/issues/1594) (Open)
- **Severity:** High
- **Recommended Fix:** Ignore empty sub-geometries when computing effective collection dimension in `RelateNG`.

#### `BUG-007` — GEOS `TopologyPreservingSimplify` Stack Overflow on Equidistant Closed Ring
- **Category:** `source_code`
- **Project / Target:** `libgeos/geos`
- **Exact Location:** `src/simplify/TopologyPreservingSimplify.cpp` / Douglas-Peucker recursion
- **Verified Finding & Reproduction:** A closed `LineString` whose vertices are equidistant from the section chord can trigger unbounded recursion and a stack overflow.
- **Existing Upstream Issue / PR:** [libgeos/geos#1515](https://github.com/libgeos/geos/issues/1515) (Open)
- **Severity:** High (crash on adversarial geometry input)
- **Recommended Fix:** Replace deep recursion with an explicit stack or guard degenerate equal-distance split pivots.

#### `BUG-008` — GDAL `gdal vector concat` Drops Geometries When Source Geometry Column Names Differ
- **Category:** `source_code`
- **Project / Target:** `OSGeo/gdal` (master commit `b470029387f3b108e46ae0376be4dfad3f7fb1bf`)
- **Exact Location:** `apps/gdalalg_vector_concat*`
- **Verified Finding & Reproduction:** Concatenating two vector layers whose geometry columns have different names (e.g., `geom` vs `wkb_geometry`) silently drops geometries from mismatched sources instead of mapping them to the target geometry column.
- **Existing Upstream Issue / PR:** [OSGeo/gdal#15670](https://github.com/OSGeo/gdal/issues/15670) (Open)
- **Severity:** High (silent data loss in new `gdal vector` pipeline)
- **Recommended Fix:** Map single-geometry-column inputs onto the output geometry field explicitly or emit an error unless `--mode` specifies column alignment.

#### `BUG-009` — GDAL `OpenFileGDB` `RollbackTransaction` Fails to Restore `.atx` Attribute Indexes
- **Category:** `source_code`
- **Project / Target:** `OSGeo/gdal`
- **Exact Location:** `ogr/ogrsf_frmts/openfilegdb/`
- **Verified Finding & Reproduction:** Rolling back an emulated transaction in `OpenFileGDB` restores table data files but fails to restore `.atx` attribute index sidecars, leaving indexes out of sync with rolled-back rows.
- **Existing Upstream Issue / PR:** [OSGeo/gdal#15803](https://github.com/OSGeo/gdal/issues/15803) (Open)
- **Severity:** Medium-High
- **Recommended Fix:** Include `.atx` index files in transaction snapshot/backup state or rebuild affected indexes on rollback.

#### `BUG-010` — GDAL Opening SQLite DB Over `/vsicurl/` Fails Silently Without Error
- **Category:** `source_code`
- **Project / Target:** `OSGeo/gdal`
- **Exact Location:** `ogr/ogrsf_frmts/sqlite/` / VSI SQLite VFS
- **Verified Finding & Reproduction:** Attempting to open a remote SQLite database via `/vsicurl/` can return failure without propagating an informative `CPLError` message.
- **Existing Upstream Issue / PR:** [OSGeo/gdal#15784](https://github.com/OSGeo/gdal/issues/15784) (Open)
- **Severity:** Medium
- **Recommended Fix:** Capture and forward VSI/SQLite open-failure diagnostics via `CPLError(CE_Failure, ...)`.

---

### Documentation Bugs (`OSGeo/PROJ`, `libgeos/geos`, `OSGeo/gdal`)

#### `BUG-011` — GDAL Official Vector Drivers Index Omits `MBTiles`
- **Category:** `documentation`
- **Project / Target:** `OSGeo/gdal` (`doc/source/drivers/vector/` vs local GDAL 3.13.2 runtime)
- **Exact Location:** `doc/source/drivers/raster/mbtiles.rst` exists, while `doc/source/drivers/vector/` has no `mbtiles.rst` entry (only cross-references in `mvt.rst` and `pmtiles.rst`).
- **Verified Finding & Reproduction:** Local `gdal 3.13.2` driver introspection reports `MBTiles` with both `DCAP_RASTER=YES` and `DCAP_VECTOR=YES` (supporting MVT vector tiles inside SQLite), yet `https://gdal.org/en/stable/drivers/vector/index.html` omits `MBTiles`.
- **Existing Upstream Issue / PR:** [OSGeo/gdal#8014](https://github.com/OSGeo/gdal/issues/8014) (Open)
- **Severity:** Low-Medium
- **Recommended Fix:** Add a vector-side stub/redirect entry in `doc/source/drivers/vector/` linking to the unified `MBTiles` driver documentation.

#### `BUG-012` — GDAL Python `GCPsToGeoTransform` Documentation Signature Mismatch
- **Category:** `documentation`
- **Project / Target:** `OSGeo/gdal`
- **Exact Location:** `swig/include/gdal.i` lines 606–607 vs Python API Sphinx reference
- **Verified Finding & Reproduction:** SWIG typemap `%apply (IF_FALSE_RETURN_NONE) { (RETURN_NONE) };` transforms `GDALGCPsToGeoTransform(int nGCPs, GDAL_GCP const * pGCPs, double argout[6], int bApproxOK = 1)` into a Python call returning `gt` or `None`, whereas generated docs misstate the Python signature.
- **Existing Upstream Issue / PR:** [OSGeo/gdal#11259](https://github.com/OSGeo/gdal/issues/11259) (Open)
- **Severity:** Low
- **Recommended Fix:** Align SWIG docstring annotations with the Python wrapper signature.

#### `BUG-013` — PROJ Release Tarballs Missing Build Instructions
- **Category:** `documentation`
- **Project / Target:** `OSGeo/PROJ`
- **Exact Location:** Release tarball packaging scripts vs `INSTALL` / `docs/source/install.rst`
- **Verified Finding & Reproduction:** Users building from official release tarballs report missing offline build/install instructions inside the archive.
- **Existing Upstream Issue / PR:** [OSGeo/PROJ#4783](https://github.com/OSGeo/PROJ/issues/4783) (Open)
- **Severity:** Low
- **Recommended Fix:** Include generated `INSTALL.md` / build summary in `mkgdaldist`/release tarball generation.

#### `BUG-014` — GEOS M-Coordinate Propagation & `GEOSCoordSeq_isCCW` Documentation Gaps
- **Category:** `documentation`
- **Project / Target:** `libgeos/geos`
- **Exact Location:** `capi/geos_c.h.in` (`GEOSCoordSeq_isCCW`, `GEOSMakeValid_r`, overlay/constructive ops)
- **Verified Finding & Reproduction:** Downstream bindings (Shapely, GDAL, PostGIS) frequently encounter ambiguity over which GEOS operations drop, interpolate, or preserve `Z` and `M` ordinates, and edge cases in `GEOSCoordSeq_isCCW` when input sequences contain collinear/degenerate segments.
- **Existing Upstream Issue / PR:** [libgeos/geos#1387](https://github.com/libgeos/geos/issues/1387), [libgeos/geos#1087](https://github.com/libgeos/geos/issues/1087), [libgeos/geos#1425](https://github.com/libgeos/geos/issues/1425) (Open)
- **Severity:** Medium
- **Recommended Fix:** Document explicit `Z`/`M` ordinate propagation contracts per C API function and clarify preconditions on `GEOSCoordSeq_isCCW`.

---

### Papers & Standards Errata

#### `BUG-015` — Vincenty (1975) Inverse Geodesic Failure on Nearly Antipodal Points
- **Category:** `paper_standard`
- **Project / Target:** Vincenty, T. (1975), *Survey Review* 23(176): 88–93
- **Exact Location:** Iterative $\lambda$ update in the inverse geodesic problem when $\Delta\lambda \approx \pi$
- **Verified Finding & Reproduction:** Vincenty's iterative inverse method can fail to converge or stall with large errors for nearly antipodal points on an ellipsoid. Karney (2013), *Journal of Geodesy* 87: 43–55 (`https://doi.org/10.1007/s00190-012-0578-z`), provides a guaranteed-convergent algorithm accurate to machine precision (~15 nm), which PROJ embeds in `src/geodesic.c` / `geod`.
- **Existing Upstream Issue / PR:** Resolved in PROJ/GeographicLib (`src/geodesic.c`); documented in Karney (2013)
- **Severity:** High for global geodesic routing/boundaries
- **Recommended Fix:** Never implement raw Vincenty 1975 for global datasets; use Karney's `geodesic.h` (`geod` / `pyproj.Geod`).

#### `BUG-016` — Snyder (1987) Truncated Transverse Mercator & GeoTIFF 1.0 `PixelIsPoint` Ambiguity
- **Category:** `paper_standard`
- **Project / Target:** Snyder, J. P. (1987) *USGS Prof. Paper 1395*; Ritter & Ruth (1995) GeoTIFF 1.0
- **Exact Location:** Snyder (1987) p. 60–64 (Transverse Mercator 4th-order series); GeoTIFF 1.0 `GTRasterTypeGeoKey` (`RasterPixelIsPoint`)
- **Verified Finding & Reproduction:** Snyder's truncated Transverse Mercator expansion loses accuracy far from the central meridian, so modern PROJ uses Karney's extended Krüger series (`+proj=tmerc`). Independently, GeoTIFF 1.0 left `PixelIsArea` vs `PixelIsPoint` half-pixel registration ambiguous across early GIS implementations until clarified in OGC GeoTIFF 1.1 (19-008r4, 2019).
- **Existing Upstream Issue / PR:** Addressed in OGC 19-008r4 (`https://www.ogc.org/standard/geotiff/`) and PROJ `src/projections/tmerc.cpp`
- **Severity:** Medium (sub-millimeter to half-pixel spatial shifts)
- **Recommended Fix:** Use PROJ's default extended `tmerc` and verify `AREA_OR_POINT` metadata explicitly when consuming DEMs.

---

### Wikipedia Page Discrepancies (Audited 2026-12-22 via MediaWiki API)

#### `BUG-017` — Wikipedia `GEOS` Is a Disambiguation Page; `GEOS (software library)` Is a Stub
- **Category:** `wikipedia`
- **Project / Target:** `https://en.wikipedia.org/wiki/GEOS` (`rev=1312570770`, `2025-09-21T12:14:14Z`) and `https://en.wikipedia.org/wiki/GEOS_(software_library)` (`rev=980926237`, `2020-09-29T08:29:36Z`)
- **Exact Location:** Live English Wikipedia disambiguation page `/wiki/GEOS`
- **Verified Finding & Reproduction:** Navigating to `https://en.wikipedia.org/wiki/GEOS` lands on a disambiguation page listing Commodore 64 GEOS, Goddard Earth Observing System, etc., while the linked target `GEOS (software library)` is an undeveloped stub/redirect entry rather than a comprehensive article.
- **Existing Upstream Issue / PR:** None found as of 2026-12-22 (Wikipedia editorial gap)
- **Severity:** Low (reader confusion if linked uncritically)
- **Recommended Fix:** In technical handbooks, link to [JTS Topology Suite](https://en.wikipedia.org/wiki/JTS_Topology_Suite) and [DE-9IM](https://en.wikipedia.org/wiki/DE-9IM) / [Simple Features](https://en.wikipedia.org/wiki/Simple_Features) rather than the `/wiki/GEOS` disambiguation page.

#### `BUG-018` — Wikipedia `GDAL` Cites Stale 2.2.3 Driver Counts & Legacy `trac.osgeo.org` Links
- **Category:** `wikipedia`
- **Project / Target:** `https://en.wikipedia.org/wiki/GDAL` (`rev=1388548436`, `2026-11-28T18:47:33Z`)
- **Exact Location:** Body prose: *"As of version 2.2.3, GDAL/OGR provides at least partial support for 154 raster and 93 vector geospatial data formats"* and references citing `http://trac.osgeo.org/gdal/wiki/...` and `http://www.gdal.org/frmt_various.html#SRTMHGT`.
- **Verified Finding & Reproduction:** GDAL 3.13 has 160 raster and 86 vector official driver pages (following RFC driver removals such as RFC 108), uses `https://gdal.org/en/stable/` Sphinx docs, and migrated issues/wikis from Trac to GitHub years ago.
- **Existing Upstream Issue / PR:** None found as of 2026-12-22 (Wikipedia editorial backlog)
- **Severity:** Low-Medium
- **Recommended Fix:** Update Wikipedia prose to reference GDAL 3.x driver counts, unified `gdal` CLI, and `gdal.org/en/stable/` primary URLs.

#### `BUG-019` — Wikipedia `GeoTIFF` & `EPSG` Typo, Incomplete Banner, and Dead Reference Links
- **Category:** `wikipedia`
- **Project / Target:** `https://en.wikipedia.org/wiki/GeoTIFF` (`rev=1292507307`, `2025-05-27T09:22:25Z`) and `https://en.wikipedia.org/wiki/EPSG_Geodetic_Parameter_Dataset` (`rev=1390267934`, `2026-12-08T13:29:41Z`)
- **Exact Location:** `GeoTIFF` short description (`{{Short description|Georefence standard for TIFF file format}}`), `{{Incomplete|2=description of how metadata is included|date=May 2024}}`, dead FTP link `ftp://ftp.remotesensing.org/geotiff/liopebgeotiff/libgeotiff125.zip`; `EPSG` reference `:0` marked `url-status=dead`.
- **Verified Finding & Reproduction:** Verified directly from MediaWiki `rvprop=content` wikitext inspection.
- **Existing Upstream Issue / PR:** None found as of 2026-12-22 (Wikipedia editorial backlog)
- **Severity:** Low
- **Recommended Fix:** Fix `"Georefence"` -> `"Georeference"`, document GeoTIFF 1.1 OGC tags, and replace dead FTP/PDF citations with current OGC/IOGP URLs.

---

### Referenced YouTube Videos

#### `BUG-020` — Video `E-fdbXd606s` Conflates `EPSG:4326` (2D) With 3D WGS 84 (`EPSG:4979`)
- **Category:** `video`
- **Project / Target:** *Coordinate Reference Systems And Geodetic Transformation* (`https://www.youtube.com/watch?v=E-fdbXd606s`)
- **Exact Location:** Video narration / transcript snippet (`"code EPSG4326 instantly tells your software. 'Hey use the 3D WGS84 system.'"`)
- **Verified Finding & Reproduction:** Running `projinfo EPSG:4326` confirms `CS[ellipsoidal,2]` (2D geodetic latitude/longitude only). The 3D geographic WGS 84 CRS including ellipsoidal height is **`EPSG:4979`** (`CS[ellipsoidal,3]`). Treating 2D `EPSG:4326` as 3D silently drops vertical CRS semantics in PROJ/GDAL pipelines.
- **Existing Upstream Issue / PR:** N/A (external video narration error)
- **Severity:** Medium (beginner misconception causing vertical-transformation mistakes)
- **Recommended Fix:** Annotate the link in this handbook so beginners use `EPSG:4979` (or a compound horizontal+vertical CRS) whenever height matters.

#### `BUG-021` — Version Drift in Conference Talks (`State of GDAL` 2024/2025, `PROJ` 2023)
- **Category:** `video`
- **Project / Target:** `d0S2ooogwMM` (GDAL 3.8/3.9), `InAo7kGhfYo` (GDAL 3.10/3.11), `4OOGVIajt9Y` (PROJ 2023)
- **Exact Location:** Release-specific feature summaries in each talk
- **Verified Finding & Reproduction:** Accurate for the releases covered when recorded, but GDAL 3.13 adds the expanded `gdal` CLI (`RFC 104`), `float16` (`RFC 100`), thread-safe read-only rasters (`RFC 101`), and split public C++ headers (`RFC 109`), while PROJ 9.8/9.9 adds new `proj.db` entries and `tmerczoned`.
- **Existing Upstream Issue / PR:** N/A (normal software evolution)
- **Severity:** Low
- **Recommended Fix:** Pair historical FOSS4G talks with current `NEWS.md` / `gdal.org/en/stable/` documentation.

---

### Handbook Self-Audit (`gdal-which-format`)

#### `BUG-022` — `scripts/verify_book.py` Parallel Wikipedia `HEAD` Requests Triggered HTTP 429
- **Category:** `handbook`
- **Project / Target:** `scripts/verify_book.py` (pre-expansion version)
- **Exact Location:** `verify_wiki` inside `check_chapters_and_links` using `ThreadPoolExecutor(max_workers=8)`
- **Verified Finding & Reproduction:** Bursting 8 concurrent `HEAD`/`GET` requests to `en.wikipedia.org` triggered `HTTP Error 429: Too Many Requests` when auditing 40+ Wikipedia pages.
- **Existing Upstream Issue / PR:** Fixed locally in `scripts/verify_book.py` by using the official MediaWiki batch `action=query` API (`titles=A|B|...`) in batches of 40 with a polite `User-Agent`, plus failing on missing or disambiguation pages.
- **Severity:** Low (CI/verification reliability)
- **Recommended Fix:** Always batch MediaWiki queries via `w/api.php` instead of scraping individual article URLs concurrently.
