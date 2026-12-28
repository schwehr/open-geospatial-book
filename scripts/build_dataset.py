#!/usr/bin/env python3
"""Build canonical GDAL driver evaluation datasets from live runtime metadata,
official gdal.org docs, empirical gdal-autotest2 metrics, and dependency profiles.

IMPORTANT: Never reads source code of closed-source, proprietary, AGPL/AGL, or
BSL/source-available software (e.g. Kakadu, ECW, MrSID, Grok, FileGDB SDK, OCI,
ODA/Teigha, Informix, SAP HANA).
"""

from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(
    "/usr/local/google/home/schwehr/.gemini/jetski/brain/"
    "dc9b43bb-bf4a-4d9b-94ce-50a6849d93ea/scratch"
)
DATA_DIR = REPO_ROOT / "data"

# Map driver short names to gdal-autotest2 module/dir stems
RASTER_AUTOTEST_MAP: dict[str, list[str]] = {
    "GTiff": ["gtiff"],
    "COG": ["gtiff"],
    "LIBERTIFF": ["gtiff"],
    "VRT": ["vrt"],
    "MEM": ["mem"],
    "GPKG": ["gpkg"],
    "GRIB": ["grib"],
    "HDF4": ["hdf4"],
    "HDF5": ["hdf5"],
    "HFA": ["hfa"],
    "JP2KAK": ["jp2kak"],
    "JPEG": ["jpeg"],
    "JPEGXL": ["jpegxl"],
    "netCDF": ["netcdf"],
    "NITF": ["nitf"],
    "PNG": ["png"],
    "WEBP": ["webp"],
    "Zarr": ["zarr"],
    "AAIGrid": ["aaigrid"],
    "GRASSASCIIGrid": ["aaigrid"],
    "AIG": ["aigrid"],
    "BAG": ["bag"],
    "EHdr": ["ehdr", "raw"],
    "ENVI": ["envi", "raw"],
    "GDALG": ["gdalg"],
    "PDS": ["pds"],
    "PDS4": ["pds"],
    "SRTMHGT": ["srtmhgt"],
    "RRASTER": ["r_test", "r"],
    "GeoJSON": ["geojson"],
}

VECTOR_AUTOTEST_MAP: dict[str, list[str]] = {
    "GPKG": ["gpkg"],
    "ESRI Shapefile": ["shape"],
    "GeoJSON": ["geojson"],
    "GeoJSONSeq": ["geojson"],
    "ESRIJSON": ["esrijson"],
    "TopoJSON": ["topojson"],
    "CSV": ["csv"],
    "GML": ["gml"],
    "GMLAS": ["gmlutils", "gml"],
    "GeoRSS": ["georss"],
    "GPX": ["gpx"],
    "KML": ["kml"],
    "LIBKML": ["libkml", "kml"],
    "MapInfo File": ["mitab"],
    "OpenFileGDB": ["openfilegdb"],
    "OSM": ["osm"],
    "Parquet": ["parquet"],
    "Arrow": ["parquet"],
    "SQLite": ["sqlite"],
    "VRT": ["vrt"],
    "AVCBIN": ["avc"],
    "AVCE00": ["avc"],
}

# Primary dependency IDs (referencing data/dependencies.json)
RASTER_DEPS: dict[str, list[str]] = {
    "GTiff": ["libtiff", "libgeotiff", "zstd", "zlib", "lerc", "libjpeg-turbo", "libwebp", "libjxl", "proj"],
    "COG": ["libtiff", "libgeotiff", "zstd", "zlib", "lerc", "libjpeg-turbo", "libwebp", "libjxl", "proj", "libcurl"],
    "LIBERTIFF": ["builtin", "proj"],
    "VRT": ["builtin", "proj", "libxml2"],
    "GTI": ["builtin", "proj"],
    "STACIT": ["jsonc", "libcurl", "proj"],
    "STACTA": ["jsonc", "libcurl", "proj"],
    "Zarr": ["jsonc", "zstd", "lz4", "blosc", "zlib", "libcurl", "proj"],
    "netCDF": ["netcdf", "hdf5", "zlib", "libcurl", "proj"],
    "HDF5": ["hdf5", "zlib", "proj"],
    "HDF4": ["hdf4", "zlib", "libjpeg-turbo"],
    "GPKG": ["sqlite3", "zlib", "libpng", "libjpeg-turbo", "libwebp", "proj"],
    "SQLite": ["sqlite3", "spatialite", "proj"],
    "MBTiles": ["sqlite3", "zlib", "libpng", "libjpeg-turbo", "libwebp"],
    "TileDB": ["tiledb", "zstd", "lz4", "zlib", "libcurl"],
    "KEA": ["libkea", "hdf5", "zlib"],
    "JP2OpenJPEG": ["openjpeg", "proj"],
    "JP2KAK": ["kakadu", "proj"],
    "JPIPKAK": ["kakadu", "libcurl"],
    "JP2Grok": ["grok", "proj"],
    "JP2ECW": ["ecw_sdk", "proj"],
    "ECW": ["ecw_sdk", "proj"],
    "JP2MrSID": ["mrsid_sdk", "proj"],
    "MrSID": ["mrsid_sdk", "proj"],
    "JPEG": ["libjpeg-turbo"],
    "JPEGXL": ["libjxl"],
    "PNG": ["libpng", "zlib"],
    "WEBP": ["libwebp"],
    "HEIF": ["libheif"],
    "AVIF": ["libavif"],
    "EXR": ["openexr"],
    "BASISU": ["basisu"],
    "KTX2": ["basisu"],
    "DDS": ["crunch"],
    "GTA": ["libgta"],
    "PDF": ["pdf_libs", "proj"],
    "PostGISRaster": ["libpq", "proj"],
    "GeoRaster": ["oci", "proj"],
    "GRASS": ["grass", "proj"],
    "GRIB": ["builtin", "libpng", "openjpeg", "zlib", "proj"],
    "BAG": ["hdf5", "zlib", "libxml2", "proj"],
    "S102": ["hdf5", "zlib", "proj"],
    "S104": ["hdf5", "zlib", "proj"],
    "S111": ["hdf5", "zlib", "proj"],
    "WMS": ["libcurl", "libxml2"],
    "WMTS": ["libcurl", "libxml2"],
    "WCS": ["libcurl", "libxml2"],
    "OGCAPI": ["libcurl", "jsonc"],
    "EEDAI": ["libcurl", "jsonc"],
    "PLMosaic": ["libcurl", "jsonc"],
    "DAAS": ["libcurl", "jsonc"],
    "NGW": ["libcurl", "jsonc"],
    "MSG": ["msg_lib"],
    "OpenFileGDB": ["builtin", "proj"],
    "PDS4": ["libxml2", "proj"],
    "KMLSuperoverlay": ["zlib", "libpng", "libjpeg-turbo"],
    "MEM": ["builtin"],
    "GDALG": ["jsonc"],
    "NITF": ["builtin", "libjpeg-turbo", "openjpeg", "proj"],
    "MRF": ["zlib", "libjpeg-turbo", "libpng", "lerc", "zstd"],
    "SNAP_TIFF": ["libtiff", "libgeotiff", "proj"],
    "E57": ["libxml2"],
    "CAD": ["builtin", "proj"],
    "SAFE": ["libxml2", "openjpeg"],
    "SENTINEL2": ["libxml2", "openjpeg"],
}

VECTOR_DEPS: dict[str, list[str]] = {
    "GPKG": ["sqlite3", "proj"],
    "Parquet": ["arrow_parquet", "zstd", "proj"],
    "Arrow": ["arrow_parquet", "proj"],
    "ADBC": ["adbc", "arrow_parquet"],
    "ADBC BigQuery": ["adbc", "arrow_parquet", "libcurl"],
    "FlatGeobuf": ["protobuf_flatbuf", "proj"],
    "PMTiles": ["protobuf_flatbuf", "zlib", "libcurl"],
    "MVT": ["protobuf_flatbuf", "zlib", "geos"],
    "PostgreSQL": ["libpq", "proj"],
    "PGDump": ["builtin", "proj"],
    "SQLite": ["sqlite3", "spatialite", "geos", "proj"],
    "OpenFileGDB": ["builtin", "proj"],
    "FileGDB": ["filegdb_sdk", "proj"],
    "GeoJSON": ["jsonc", "proj"],
    "GeoJSONSeq": ["jsonc", "proj"],
    "JSONFG": ["jsonc", "proj"],
    "TopoJSON": ["jsonc", "proj"],
    "ESRIJSON": ["jsonc", "proj"],
    "ESRI Shapefile": ["builtin", "proj"],
    "MapInfo File": ["builtin", "proj"],
    "CSV": ["builtin"],
    "GML": ["expat", "libxml2", "xercesc", "proj"],
    "GMLAS": ["xercesc", "sqlite3", "proj"],
    "NAS": ["xercesc", "expat", "proj"],
    "LVBAG": ["expat", "proj"],
    "GPX": ["expat"],
    "GeoRSS": ["expat"],
    "KML": ["expat"],
    "LIBKML": ["libkml", "zlib", "expat"],
    "OSM": ["expat", "sqlite3"],
    "OAPIF": ["libcurl", "jsonc", "proj"],
    "WFS": ["libcurl", "expat", "libxml2", "proj"],
    "CSW": ["libcurl", "libxml2"],
    "Elasticsearch": ["libcurl", "jsonc"],
    "AmigoCloud": ["libcurl", "jsonc"],
    "CARTO": ["libcurl", "jsonc"],
    "EEDA": ["libcurl", "jsonc"],
    "NGW": ["libcurl", "jsonc"],
    "PLScenes": ["libcurl", "jsonc"],
    "TileDB": ["tiledb", "zstd", "libcurl"],
    "netCDF": ["netcdf", "hdf5", "zlib", "proj"],
    "PDF": ["pdf_libs", "proj"],
    "GRASS": ["grass", "proj"],
    "OCI": ["oci", "proj"],
    "MSSQLSpatial": ["odbc", "proj"],
    "ODBC": ["odbc", "proj"],
    "PGeo": ["odbc", "proj"],
    "HANA": ["hana_odbc", "proj"],
    "IDB": ["idb_informix", "proj"],
    "MySQL": ["mysql_client", "proj"],
    "MongoDBv3": ["mongo_cxx", "jsonc"],
    "DWG": ["oda_teigha", "proj"],
    "DGNv8": ["oda_teigha", "proj"],
    "DXF": ["builtin"],
    "DGN": ["builtin"],
    "CAD": ["builtin", "proj"],
    "XLSX": ["expat", "zlib"],
    "ODS": ["expat", "zlib"],
    "XLS": ["freexl"],
    "XODR": ["libopendrive", "geos"],
    "S57": ["builtin"],
    "GTFS": ["builtin"],
    "INTERLIS 1": ["builtin"],
    "MEM": ["builtin"],
    "Memory": ["builtin"],
    "GDALG": ["jsonc"],
    "VRT": ["builtin", "libxml2", "proj"],
    "AIVector": ["libcurl", "jsonc"],
    "MapML": ["expat", "libxml2"],
    "SOSI": ["builtin"],
}

# Concrete, opinionated setting recommendations for key raster drivers
RASTER_OPTION_RECS: dict[str, dict[str, str]] = {
    "COG": {
        "COMPRESS": "ZSTD (best speed/ratio for general & scientific data; check client libtiff support) or DEFLATE (maximum compatibility) or LERC (float/DEM with MAX_Z_ERROR) or WEBP/JPEG (lossy RGB visual imagery).",
        "PREDICTOR": "YES (auto-selects 2 for integers, 3 for floats) when using ZSTD/DEFLATE/LZW.",
        "LEVEL": "9 for ZSTD (sweet spot for archival/cloud writes); 6 for DEFLATE.",
        "MAX_Z_ERROR": "For LERC only: 0 for lossless, or domain-calibrated tolerance (e.g. 0.01 for cm-accurate DEMs).",
        "QUALITY": "80-90 for JPEG/WEBP lossy RGB imagery; avoid <75 for analytical pipelines.",
        "BLOCKSIZE": "512 (default, best balance of HTTP range-request size vs GET count; use 256 for high-zoom web tiles, 1024 for huge analytical cubes).",
        "OVERVIEWS": "AUTO (or IGNORE_EXISTING to force rebuild with chosen RESAMPLING); use NONE only for tiny tiles.",
        "OVERVIEW_RESAMPLING": "AVERAGE for continuous/imagery; NEAREST for categorical/classification; CUBIC for DEM hillshade display.",
        "SPARSE_OK": "TRUE for sparse mosaics (omits empty tiles, huge cloud savings).",
        "BIGTIFF": "IF_SAFER (avoids unexpected 4 GB failures without adding overhead to small files).",
        "NUM_THREADS": "ALL_CPUS for fast batch creation.",
        "ADD_ALPHA": "YES when nodata transparency is needed with JPEG/WEBP compression.",
        "STATISTICS": "YES only if downstream desktop clients expect precomputed stats.",
    },
    "GTiff": {
        "TILED": "YES (CRITICAL: GDAL defaults to strip layout, which ruins random spatial reads and QGIS performance!).",
        "BLOCKXSIZE / BLOCKYSIZE": "512x512 (or 256x256 for desktop/tile caches; always multiples of 16).",
        "COMPRESS": "ZSTD (modern workhorse), DEFLATE (universal), LERC (error-bounded DEM/float), or JPEG+PHOTOMETRIC=YCBCR (lossy RGB).",
        "PREDICTOR": "2 for integer rasters, 3 for Float32/Float64 (dramatically improves ZSTD/DEFLATE ratio).",
        "ZSTD_LEVEL": "9 for balanced write speed and size (1-22 range; avoid >15 unless write-once archive).",
        "BIGTIFF": "IF_SAFER (always prefer over NO to prevent silent 4 GB ceiling failures).",
        "NUM_THREADS": "ALL_CPUS.",
        "INTERLEAVE": "PIXEL for RGB/visual display; BAND for single-band/hyperspectral analytics.",
        "SPARSE_OK": "TRUE for sparse rasters/mosaics with large empty areas.",
        "PHOTOMETRIC": "YCBCR (only with COMPRESS=JPEG, 3-band Byte RGB) for ~2x extra size reduction.",
        "COPY_SRC_OVERVIEWS": "YES when translating an already-pyramided file to preserve COG-like ordering.",
        "PROFILE": "GeoTIFF (default); note prefer the COG driver directly for cloud-optimized output.",
    },
    "Zarr": {
        "FORMAT": "ZARR_V3 for new cloud-native pipelines needing sharding; ZARR_V2 when widest legacy tool compatibility is required.",
        "COMPRESS": "ZSTD (default/recommended) or BLOSC (with BLOSC_CNAME=zstd, BLOSC_SHUFFLE=BITSHUFFLE for float scientific arrays) or NONE for pre-compressed.",
        "COMPRESSOR": "Match target reader stack (xarray/zarr-python/TensorStore).",
        "CHUNKSIZE": "Tune to 1-10 MB compressed chunks aligned to dominant query pattern (spatial tile vs time series).",
        "SHARDING / BLOCK_SIZE": "Zarr v3: enable sharding to bundle thousands of inner chunks into fewer object-store objects and avoid S3 LIST/GET storms.",
        "CONSOLIDATED_METADATA": "YES (writes single .zmetadata / root metadata so opening avoids hundreds of HEAD/GET requests).",
        "CREATE_METADATA_ZARR_JSON": "YES for Zarr v3.",
        "DIMENSION_SEPARATOR": "/ (POSIX path separator) for cleaner object-store prefixing (default in v3, '.' in v2 legacy).",
    },
    "netCDF": {
        "FORMAT": "NC4 (netCDF-4/HDF5) for compression, chunking, 64-bit types, and groups; avoid NC classic unless legacy reader mandates it.",
        "COMPRESS": "DEFLATE (universal CF-compliant) with ZLEVEL=4-6; verify reader support before using newer filters.",
        "SHUFFLE": "YES whenever COMPRESS=DEFLATE (significant win on integers/floats).",
        "FLETCHER32": "YES for archival/scientific integrity checksums (low overhead).",
        "WRITE_LONLAT": "YES when exporting geographic grids for non-GDAL CF consumers.",
        "WRITE_GDAL_TAGS": "YES to preserve exact WKT/CRS round-trip inside GDAL.",
        "ARRAY_DIMENSIONS": "Define explicit CF-compliant dimension names (time, lat, lon, band).",
        "AUTO_GROW_DIMS": "NO unless deliberately appending along an unlimited record dimension.",
    },
    "HDF5": {
        "General Recommendation": "For NEW geospatial datasets prefer netCDF (NC4/CF), Zarr, or COG instead of raw HDF5; HDF5 lacks standardized geospatial CRS conventions across tools.",
        "SUBDATASET access": "Use HDF5:\"file.h5\"://path/to/array syntax; inspect with gdalinfo/h5dump first.",
        "CHUNK_CACHE": "Increase HDF5 chunk cache via config options when reading large chunked swaths.",
    },
    "HDF4": {
        "General Recommendation": "Legacy read-only archival format (MODIS/ASTER). Convert to COG or Zarr/netCDF-4 for modern workflows; do not create new HDF4 datasets.",
    },
    "GPKG": {
        "TILE_FORMAT": "PNG (lossless/categorical/alpha) or WEBP (small lossy RGB) or JPEG (widest legacy RGB compat) or AUTO.",
        "QUALITY": "80-90 for JPEG/WEBP raster tiles.",
        "BLOCKSIZE": "256 (default, optimal for map viewers & SQLite B-tree page alignment; 512 for larger scenes).",
        "TILING_SCHEME": "CUSTOM (preserves exact source CRS/resolution) or GoogleMapsCompatible (Web Mercator slippy map tiles).",
        "RESAMPLING": "BILINEAR/CUBIC for imagery, NEAREST for categorical.",
        "APPEND_SUBDATASET": "YES when adding additional raster tables or pairing with vector layers in one .gpkg.",
        "RASTER_TABLE": "Use clear lowercase snake_case table names.",
        "PRECISION": "Remember GPKG raster tiles are primarily 8-bit imagery unless using the tiled_gridded_coverage_data extension (FLOAT32/INT16).",
    },
    "MBTiles": {
        "TILE_FORMAT": "PNG for crisp overlays/alpha/DEM terrain-RGB; WEBP for compact basemap imagery; JPEG for maximum older-client compat.",
        "QUALITY": "75-85 for JPEG/WEBP basemaps.",
        "RESAMPLING": "AVERAGE or BILINEAR for imagery; NEAREST for discrete classes.",
        "ZOOM_LEVEL_STRATEGY": "AUTO (or LOWER/UPPER to align cleanly with Web Mercator zoom pyramid).",
        "MINZOOM / MAXZOOM": "Set explicitly to avoid bloating SQLite DB with empty high-zoom tiles.",
        "Note": "Always Web Mercator (EPSG:3857) only; prefer PMTiles for cloud-native serverless delivery.",
    },
    "JP2OpenJPEG": {
        "CODEC": "JP2 (preserves GeoJP2/GMLJP2 georeferencing boxes; avoid raw J2K for GIS unless container wraps it).",
        "QUALITY": "100 + REVERSIBLE=YES for lossless; 20-40 for lossy visual imagery (OpenJPEG quality is a rough compression %/target, NOT JPEG 0-100 scale!).",
        "REVERSIBLE": "YES for scientific/categorical/archival lossless output; NO for lossy imagery.",
        "BLOCKXSIZE / BLOCKYSIZE": "1024 (default, good balance); 512 for smaller random reads.",
        "RESOLUTIONS": "Leave default (auto pyramid) unless targeting tiny thumbnails.",
        "PROGRESSION": "LRCP (default) or RPCL (better for spatial windowed reads).",
        "GMLJP2": "YES (writes GMLJP2 georeferencing); GEOJP2=YES for broad GIS compatibility.",
        "NUM_THREADS": "ALL_CPUS (essential to offset OpenJPEG's slower single-threaded speed).",
    },
    "JP2KAK": {
        "Licensing Warning": "Commercial closed-source Kakadu SDK; source NOT inspected. Use JP2OpenJPEG or COG unless Kakadu throughput/HTJ2K licensing is already budgeted.",
        "QUALITY": "100 for lossless (with Creversible=yes); tune carefully — autotest2 notes x86_64 vs ARM64 checksum drift on lossy writes.",
        "CODEC": "JP2 (with GEOJP2=ON and GMLJP2=ON) for interoperable GIS metadata.",
        "BLOCKXSIZE / BLOCKYSIZE": "512 or 1024 for windowed read performance.",
        "Create() Limitation": "Create() is unimplemented — always use CreateCopy() (per gdal-autotest2 jp2kak_test.cc).",
        "Error Handling": "Test code documents potential leaks on malformed J2K_SUBFILE / bad params and C++ exception requirement (-fexceptions).",
        "JP2KAK_THREADS": "Configure explicitly (default/auto depends on build; disabled in some sandboxed builds).",
    },
    "JP2Grok": {
        "Licensing Warning": "Grok is AGPL-3.0-or-later! Network service deployments trigger strong copyleft obligations. Source code NOT inspected.",
        "CODEC": "JP2 with GMLJP2/GEOJP2 enabled; consider HTJ2K option only if readers support Part 15.",
        "NUM_THREADS": "ALL_CPUS to leverage Grok's multi-threaded speed advantage over OpenJPEG.",
    },
    "JP2ECW": {
        "Licensing Warning": "Proprietary Hexagon ECW SDK: decode free under EULA, encode requires paid OEM license key. Source NOT inspected. Prefer COG for new imagery.",
        "TARGET": "Compression ratio target (only when licensed to encode).",
    },
    "ECW": {
        "Licensing Warning": "Proprietary Hexagon ECW SDK: decode free under EULA, encode requires paid OEM license key. Source NOT inspected. Migrate legacy ECW archives to COG.",
    },
    "MrSID": {
        "Licensing Warning": "Proprietary Extensis decode-only SDK. Source NOT inspected. Convert legacy .sid files to COG (JPEG/WEBP/ZSTD) for long-term open access.",
    },
    "JP2MrSID": {
        "Licensing Warning": "Proprietary Extensis SDK. Source NOT inspected. Prefer JP2OpenJPEG or COG.",
    },
    "VRT": {
        "Relative paths": "Use relativeToVRT=1 (default in gdalbuildvrt for colocated files) so mosaics stay portable.",
        "resolution": "Set -resolution highest or average explicitly in gdalbuildvrt when mixing sensors.",
        "addalpha / srcnodata / vrtnodata": "Specify explicitly so mosaic seams remain transparent instead of black.",
        "allow_projection_difference": "Keep FALSE unless intentionally reprojecting (use warped VRT otherwise).",
        "Security": "Treat untrusted VRT files as executable pipelines (PixelFunctions/Python/SQLite paths); gate with GDAL_VRT_ENABLE_PYTHON=NO.",
    },
    "GTI": {
        "General Recommendation": "Prefer GTI over giant VRTs when mosaicking >10,000 raster tiles (uses a spatially indexed vector catalog such as GeoParquet/FlatGeobuf/GPKG instead of giant XML!).",
        "RESX / RESY / BAND_COUNT": "Explicitly define output grid parameters to avoid expensive startup inspection.",
    },
    "TileDB": {
        "COMPRESSION": "ZSTD (recommended) or LZ4 (max speed).",
        "TILE": "Align 2D/3D tile extents to dominant slice pattern (e.g. 512x512 or 1024x1024).",
        "CREATE_OPTIONS": "Set INTERLEAVE=BAND/PIXEL and TIMESTAMP only if time-traveling versions are needed.",
        "Trade-off": "Very capable cloud array store (MIT core), but heavier C++ dependency footprint and smaller GIS desktop ecosystem than COG or Zarr.",
    },
    "MRF": {
        "COMPRESS": "LERC (DEMs/floats), DEFLATE/ZSTD, or JPEG/PNG; pairs well with cloud object stores via .mrf/.idx/.ppg layout.",
        "BLOCKSIZE": "512x512; consider COG instead unless integrating directly with NASA GIBS / Esri OnEarth pipelines.",
    },
    "PNG": {
        "WORLDFILE": "YES if GIS tools without PAM (.aux.xml) need georeferencing.",
        "ZLEVEL": "6 (default, good speed/size); 9 for static web assets.",
        "Note": "Great for lossless 8/16-bit web overlays & terrain-RGB tiles; lacks internal tiling, overviews, float32, and rich CRS.",
    },
    "JPEG": {
        "QUALITY": "85 (visual balance); never use JPEG for analytical/DEM/scientific data.",
        "WORLDFILE": "YES if sharing outside GDAL.",
        "LOSSLESS_COPY": "AUTO when copying existing JPEGs without re-encoding.",
    },
    "JPEGXL": {
        "LOSSLESS": "YES for bit-exact archival/scientific imagery; NO with DISTANCE=1.0 for visually lossless web imagery.",
        "EFFORT": "7 (default, good balance); avoid 9 unless offline batch archiving.",
        "COMPRESS_BOX": "Consider compatibility carefully — browser/QGIS/ArcGIS support is still maturing compared to COG/PNG/WEBP.",
    },
    "WEBP": {
        "LOSSLESS": "TRUE for categorical/crisp overlays; FALSE with QUALITY=80-85 for aerial/satellite imagery.",
        "Note": "Strong browser support and smaller than PNG/JPEG; 16,383x16,383 px max dimension limit!",
    },
    "AVIF": {
        "QUALITY": "60-75 (AVIF scale yields strong quality at small sizes); SPEED=6-8 for reasonable encode time.",
        "Note": "Royalty-free AV1 still codec; slow encode, limited GIS desktop support outside web browsers/GDAL.",
    },
    "HEIF": {
        "Patent/License Warning": "libheif is LGPL-3.0, and HEVC encoding/decoding involves patent pools; prefer AVIF, WebP, or COG.",
    },
    "NITF": {
        "IC": "NC (uncompressed), C8 (JP2 via OpenJPEG/Kakadu), or C3 (JPEG) depending on defense/NGA consumer profile.",
        "FHDR": "NITF02.10 (standard baseline).",
        "BLOCKXSIZE / BLOCKYSIZE": "1024x1024 for large imagery; keep metadata TREs compliant with target validator.",
        "Note": "Mandatory for defense/ISR workflows; avoid for general GIS (use COG).",
    },
    "GRIB": {
        "General Recommendation": "Read-only in GDAL; ideal for operational meteorology ingestion (GFS/ECMWF/HRRR). Convert to Zarr or netCDF-4 (or COG for single slices) for analytics/web serving.",
        "GRIB_NORMALIZE_UNITS": "Check carefully (default converts K/Pa etc. in some contexts).",
    },
    "BAG": {
        "COMPRESS": "DEFLATE with ZLEVEL=6; set VAR_RES=NO unless variable-resolution bathymetry is required.",
        "Note": "Canonical hydrographic bathymetry standard (elevation + uncertainty + tracking list on HDF5).",
    },
    "HFA": {
        "COMPRESSED": "YES (RLE for categorical/legacy); USE_SPILL=YES for files >2 GB (.ige spill file).",
        "Note": "Legacy ERDAS Imagine format — readable everywhere, but migrate new work to COG/GTiff.",
    },
    "ENVI": {
        "INTERLEAVE": "BIL or BSQ (hyperspectral convention); leave uncompressed only when raw memory-mapped access is required.",
        "Note": "Common in hyperspectral tools; pair with .hdr sidecar carefully so files never separate.",
    },
    "OpenFileGDB": {
        "Note": "MIT-licensed clean-room driver! Raster support in GDAL 3.13+ covers reading (and select rasters); prefer GPKG/COG for open workflows.",
    },
    "PDF": {
        "COMPRESS": "DEFLATE for crisp maps/vector; JPEG with JPEG_QUALITY=85 for imagery.",
        "DPI": "150-300 depending on print vs screen.",
        "GEO_ENCODING": "ISO32000 (standard, preferred over older OGC_BP).",
        "Note": "Great for printable/shareable deliverable maps; terrible as a primary GIS storage format.",
    },
    "MEM": {
        "General Recommendation": "Use for transient zero-disk pipelines inside Python/C++; monitor RAM rigorously — no compression or spilling.",
    },
    "AAIGrid": {
        "DECIMAL_PRECISION": "Set explicitly to avoid bloating ASCII files or truncating floats; migrate to COG/GTiff for anything >10 MB.",
    },
    "XYZ": {
        "DECIMAL_PRECISION": "Explicitly cap digits; avoid XYZ for large rasters (huge text size, slow sequential parse, no CRS).",
    },
    "PostGISRaster": {
        "General Recommendation": "Keep heavy rasters in COG on object storage (out-db mode via raster2pgsql -R) rather than bloating PostgreSQL WAL/backups with in-db BLOBs.",
    },
    "WMS": {
        "General Recommendation": "Read-only remote service; configure HTTP timeout/retry and local GDAL_WMS cache directory; prefer WMTS/COG/STAC when available.",
    },
    "WMTS": {
        "General Recommendation": "Read-only cached tile service; enable local cache and verify TileMatrixSet CRS before warping.",
    },
    "WCS": {
        "General Recommendation": "Read-only coverage service; pass explicit subset/bbox and cache responses; prefer COG/Zarr on object storage when you own the data.",
    },
    "STACIT": {
        "General Recommendation": "Powerful virtual mosaic over STAC Item JSON collections; filter by asset, resolution, and SRS via open options.",
    },
    "KEA": {
        "General Recommendation": "Strong HDF5-based format for Raster Attribute Tables (RATs), but niche ecosystem; prefer COG/GTiff (with sidecar RAT or netCDF) unless using RSGISLib.",
    },
    "PCIDSK": {
        "General Recommendation": "Multi-model legacy PCI Geomatics format; prefer GPKG (open dual-mode) or COG for new projects.",
    },
}

VECTOR_OPTION_RECS: dict[str, dict[str, str]] = {
    "GPKG": {
        "SPATIAL_INDEX": "YES (default; R-tree index essential for fast bbox queries).",
        "APPLICATION_ID": "GP10 (default GeoPackage 1.x; compatible with QGIS/ArcGIS/GDAL).",
        "ADD_GPKG_OGR_CONTENTS": "YES (enables O(1) fast feature count without full table scan!).",
        "FID": "fid (default integer primary key).",
        "GEOMETRY_NAME": "geom (clean default; avoid spaces/reserved SQL words).",
        "PRECISION": "YES (default IEEE-754 float64; leave untouched).",
        "TRANSACTION_SIZE": "Increase (e.g. -gt 65536 in ogr2ogr) for 10x+ faster bulk loads.",
        "WAL Note": "SQLite WAL improves concurrent reads, but avoid placing live writable .gpkg files on NFS/SMB network shares (locking corruption risk!).",
        "OGR_SQLITE_SYNCHRONOUS": "OFF only during disposable bulk ingestion, never for live durable edits.",
    },
    "Parquet": {
        "COMPRESSION": "ZSTD (best size/speed Pareto frontier) or SNAPPY (maximum legacy Spark/Hadoop compat).",
        "COMPRESSION_LEVEL": "3-9 for ZSTD (3 is fast default, 9 smaller for publish-once archives).",
        "GEOMETRY_ENCODING": "WKB (broadest GeoParquet 1.0/1.1 compat across DuckDB, geopandas, QGIS, Sedona); geoarrow.point/linestring/polygon for vectorized native GeoArrow pipelines.",
        "WRITE_COVERING_BBOX": "YES (adds bbox struct column per GeoParquet 1.1 for dramatic HTTP range/row-group pruning!).",
        "SORT_BY_BBOX": "YES (or Hilbert-sort upstream in DuckDB/Sedona) — critical so row-group bboxes stay tight and spatial queries skip >95% of data!",
        "ROW_GROUP_SIZE": "65536 to 262144 rows (~16-128 MB compressed; too small hurts compression, too large hurts cloud pruning).",
        "FID": "Include stable ID column only if needed; avoid useless autoincrement bloat.",
        "USE_PARQUET_GEO_TYPES": "Consider target reader support carefully before opting into experimental Parquet native geo logical types.",
        "Note": "Write-once / immutable analytics format — do NOT use for interactive row-by-row editing (use GPKG or PostGIS).",
    },
    "Arrow": {
        "FORMAT": "FILE (random-access IPC file/.feather) for disk reuse; STREAM for zero-copy pipe/RPC transfer.",
        "COMPRESSION": "ZSTD or LZ4_FRAME (LZ4 is near-instant for IPC).",
        "GEOMETRY_ENCODING": "GEOARROW or WKB depending on consumer (lonboard/geoarrow-rs love GEOARROW).",
        "Note": "Best for ephemeral/in-process zero-copy handoff (e.g. pyogrio/DuckDB/Arrow); prefer GeoParquet for long-term storage/cloud archives.",
    },
    "FlatGeobuf": {
        "SPATIAL_INDEX": "YES (default! Hilbert-packed R-tree enables single-file cloud HTTP range queries without a server).",
        "VERIFY_BUFFERS": "YES when reading untrusted files (safety over marginal speed).",
        "PROMOTE_TO_MULTI": "Use explicitly if source mixes Polygon + MultiPolygon.",
        "Note": "Write-once streaming format (no in-place row edits); ideal for fast single-layer cloud/web streaming and O(log n) bbox slices.",
    },
    "PMTiles": {
        "MINZOOM / MAXZOOM": "Set explicitly (e.g. 0-14 for global, 4-16 for regional) to prevent huge file bloat.",
        "COMPRESSION": "GZIP (universal browser support for MVT tiles).",
        "MAX_SIZE": "500000 bytes (default MVT tile cap) with SIMPLIFICATION enabled.",
        "NAME / DESCRIPTION / ATTRIBUTION": "Always populate PMTiles JSON metadata.",
        "Note": "Static serverless vector tile archive for Web Mercator display — lossy quantized coordinates! Never archive authoritative source vectors in PMTiles/MVT.",
    },
    "MVT": {
        "FORMAT": "DIRECTORY (or MBTILES/PMTiles for single-file cloud hosting).",
        "MINZOOM / MAXZOOM": "Tune tightly to feature density; simplify aggressively at low zooms.",
        "COMPRESS": "YES (gzip) if serving directly from object store with Content-Encoding: gzip.",
        "BUFFER": "5-80 pixels so wide strokes/labels don't clip across tile seams.",
        "SIMPLIFICATION": "1-10 at low zooms; 0 only at maxzoom if needed.",
        "Note": "Visualization-only quantized format (default 4096 extent). Never use as source-of-truth GIS storage.",
    },
    "PostgreSQL": {
        "GEOMETRY_NAME": "geom (lowercase, consistent convention).",
        "FID": "id or ogc_fid with BIGSERIAL/GENERATED ALWAYS AS IDENTITY.",
        "SPATIAL_INDEX": "GIST (default; SP-GiST or BRIN for massive append-only point tables).",
        "COPY": "PG_USE_COPY=YES (massive 5-20x speedup for bulk loads via COPY protocol!).",
        "OVERWRITE": "Use explicit flags; never run blind overwrites in production.",
        "PRECISION": "YES (float64).",
        "UNLOGGED": "NO for durable data; YES only for temporary ETL staging tables.",
        "DIM": "Match exact 2D/XYZM dimensionality.",
        "SCHEMA": "Use dedicated app schema rather than public.",
    },
    "SQLite": {
        "SPATIALITE": "YES only when you need SpatiaLite SQL functions (ST_Buffer etc.) and accept the extra libspatialite/GEOS/XML deps; otherwise prefer GPKG!",
        "SPATIAL_INDEX": "YES.",
        "INIT_WITH_EPSG": "NO for fast minimal DBs unless full EPSG table is needed.",
        "Note": "For portable file interchange, prefer GPKG (OGC standard) over raw SpatiaLite.",
    },
    "GeoJSON": {
        "RFC7946": "YES for strict modern web API compatibility (forces WGS84 EPSG:4326 + right-hand rule winding + antimeridian split!); NO only when legacy non-4326 CRS is strictly required.",
        "COORDINATE_PRECISION": "6 (approx 0.1 m) for web maps; 7 (approx 1 cm) for high-precision; avoid 15-digit float noise bloat!",
        "SIGNIFICANT_FIGURES": "Avoid overwriting COORDINATE_PRECISION unnecessarily.",
        "WRITE_BBOX": "YES if consumers benefit from precomputed layer/feature bounds.",
        "Note": "Keep under ~50-100 MB; switch to GeoJSONSeq for streaming, FlatGeobuf for web bbox slicing, or GeoParquet for analytics.",
    },
    "GeoJSONSeq": {
        "RS": "YES only for strict RFC 8142 consumers; NO (plain NDJSON, one feature per line) for jq, DuckDB, unix pipes, and git diffs.",
        "COORDINATE_PRECISION": "6-7 decimal places to cut file size and improve readability.",
        "Note": "Best human-readable streaming format for Unix/ETL pipelines.",
    },
    "JSONFG": {
        "General Recommendation": "Emerging OGC Features and Geometries JSON successor addressing GeoJSON's WGS84-only & 3D limits; watch adoption, use GPKG/FlatGeobuf/GeoParquet for broad compat today.",
    },
    "OpenFileGDB": {
        "TARGET_ARCGIS_VERSION": "ARCGIS_PRO_3_2 or ALL (for broadest Esri compatibility).",
        "SPATIAL_INDEX": "Automatic on create; verify .spx generation on huge loads.",
        "Note": "Prefer MIT-licensed OpenFileGDB over the proprietary FileGDB SDK driver in virtually every workflow!",
    },
    "FileGDB": {
        "Deprecation Warning": "Uses proprietary closed-source Esri FileGDB API SDK (source NOT inspected). Switch to GDAL's built-in MIT-licensed OpenFileGDB driver!",
    },
    "ESRI Shapefile": {
        "ENCODING": "UTF-8 (CRITICAL: writes .cpg file; avoids mojibake!).",
        "SPATIAL_INDEX": "Create .qix via ogrinfo SQL 'CREATE SPATIAL INDEX ON layer' if forced to ship .shp.",
        "RESIZE": "YES only to compact DBF after deletions.",
        "2GB_LIMIT": "Hard ceiling ~2 GB for .shp/.dbf — split or migrate immediately!",
        "Migration Warning": "Avoid for new work! 10-char field truncation, 254-char string limit, no NULL distinction in many types, no DateTime (date only), mixed geom ban, 5+ fragile sidecar files. Migrate to GPKG, GeoParquet, or FlatGeobuf.",
    },
    "CSV": {
        "GEOMETRY": "AS_WKT (best fidelity) or AS_XY (points only, simplest).",
        "CREATE_CSVT": "YES if preserving numeric/date column types for QGIS/GDAL re-import.",
        "LINEFORMAT": "LF (Unix) for portability.",
        "STRING_QUOTING": "IF_NEEDED.",
        "Note": "Great for small tabular exchange & git diffs; terrible for large/complex polygons (use GeoParquet or GPKG).",
    },
    "MapInfo File": {
        "FORMAT": "TAB (binary, preferred over MIF/MID interchange).",
        "ENCODING": "UTF-8 explicitly.",
        "BOUNDS": "Define explicitly for non-geographic CRS to preserve coordinate precision.",
        "Note": "Legacy MapInfo ecosystem format; migrate new data to GPKG/PostGIS.",
    },
    "GML": {
        "FORMAT": "GML3.2 for INSPIRE/modern OGC; GML2 only for legacy clients.",
        "XSISCHEMAURI": "Point to local/trusted schema; avoid untrusted remote XSD fetches (security/latency!).",
        "Security": "Disable external entity resolution / untrusted remote schemas (Xerces/libxml2 attack surface).",
        "Note": "Very verbose XML; use only when mandate requires GML/INSPIRE.",
    },
    "KML": {
        "General Recommendation": "Prefer KML (built-in expat) for simple read/export or LIBKML for full styling/KMZ when targeting Google Earth; always WGS84 (EPSG:4326).",
    },
    "LIBKML": {
        "Note": "Richer Google Earth styling & KMZ compression than KML driver, but depends on aging low-maintenance libkml C++ library.",
    },
    "OSM": {
        "OSM_CONFIG_FILE": "Use custom osmconf.ini to select exactly the tags you need (avoids dumping everything into 'other_tags').",
        "INTERLEAVED_READING": "YES (required for large .osm.pbf files — prevents RAM exhaustion!).",
        "Note": "Read-only PBF/XML ingest; convert immediately to GeoParquet, GPKG, or PostGIS for analysis.",
    },
    "OAPIF": {
        "PAGE_SIZE": "Tune to server max (e.g. 1000-10000) to reduce HTTP round-trips.",
        "INITIAL_REQUEST_PAGE_SIZE": "Keep moderate to probe schema fast.",
        "Note": "Preferred modern web feature API over legacy WFS!",
    },
    "WFS": {
        "OGR_WFS_PAGING_ALLOWED": "YES (avoids silent truncation at server maxFeatures cap!).",
        "Note": "Legacy XML API; migrate services to OGC API - Features (OAPIF) when possible.",
    },
    "TileDB": {
        "COMPRESSION": "ZSTD.",
        "Note": "Supports sparse vector arrays & cloud storage under MIT core, but heavier build & smaller GIS desktop ecosystem than GeoParquet/GPKG.",
    },
    "DWG": {
        "Licensing Warning": "Requires proprietary commercial ODA Drawings SDK (source NOT inspected). Export to DXF or GPKG where feasible.",
    },
    "DGNv8": {
        "Licensing Warning": "Requires proprietary commercial ODA Drawings SDK (source NOT inspected).",
    },
    "OCI": {
        "Licensing Warning": "Requires proprietary Oracle Instant Client SDK (source NOT inspected). Consider PostgreSQL/PostGIS for open enterprise RDBMS.",
    },
    "IDB": {
        "Licensing Warning": "Requires proprietary IBM Informix DataBlade SDK (source NOT inspected).",
    },
    "HANA": {
        "Licensing Warning": "Connects to proprietary commercial SAP HANA server (server source NOT inspected).",
    },
    "MongoDBv3": {
        "Licensing Warning": "MongoDB server uses non-OSI SSPL license (server source NOT inspected). Consider PostGIS for relational+spatial workloads.",
    },
    "ADBC": {
        "Note": "Modern zero-copy Arrow Database Connectivity bridge; ideal for DuckDB, Flight SQL, and cloud data warehouses.",
    },
    "ADBC BigQuery": {
        "Note": "High-throughput columnar BigQuery read via Arrow/ADBC; watch cloud egress costs and push filters server-side.",
    },
    "XLSX": {
        "FIELD_TYPES": "AUTO; remember Excel has a 1,048,576 row limit and mangles dates/leading zeros — never use as a primary GIS store.",
    },
    "VRT": {
        "Security": "Disable untrusted SQL/remote SrcDataSource execution; prefer relative paths.",
    },
    "MEM": {
        "Note": "Alias: Memory. Ephemeral in-RAM scratch layers; zero persistence.",
    },
    "Memory": {
        "Note": "Legacy alias for MEM; prefer 'MEM' in GDAL 3.13+.",
    },
}


def clamp(v: float | int) -> int:
    return max(0, min(5, int(round(v))))


def dep_scores(dep_ids: list[str], deps_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not dep_ids:
        dep_ids = ["builtin"]
    selected = [deps_by_id[d] for d in dep_ids if d in deps_by_id]
    if not selected:
        selected = [deps_by_id["builtin"]]
    # License freedom: weakest link governs!
    lic_map = {
        "permissive": 5,
        "weak_copyleft": 4,
        "copyleft_gpl": 3,
        "restrictive_agpl": 2,
        "proprietary_closed": 0,
    }
    lic_score = min(lic_map.get(d["license_class"], 2) for d in selected)
    # Exceptions: ECW free-read EULA gets 1 instead of 0
    ids = set(dep_ids)
    if "ecw_sdk" in ids:
        lic_score = 1
    source_prohibited = any(not d["source_inspected_allowed"] for d in selected)
    maint = min(d["maintenance"] for d in selected) if source_prohibited else clamp(sum(d["maintenance"] for d in selected) / len(selected))
    # Minimalism based on number of external non-builtin deps & weakest minimalism
    non_builtin = [d for d in selected if d["id"] != "builtin"]
    if not non_builtin:
        minimalism = 5
    else:
        base_min = min(d["minimalism"] for d in non_builtin)
        minimalism = clamp(base_min - max(0, (len(non_builtin) - 3) * 0.35))
    portability = min(d["portability"] for d in selected)
    footprint = min(d["footprint"] for d in selected)
    sec_fuzz = min(d["security_ossfuzz"] for d in selected)
    worst_lic = min(selected, key=lambda d: lic_map.get(d["license_class"], 2))
    return {
        "dep_ids": [d["id"] for d in selected],
        "dep_names": [d["name"] for d in selected],
        "primary_license": worst_lic["spdx"],
        "license_class": worst_lic["license_class"],
        "source_inspection_prohibited": source_prohibited,
        "lic_score": lic_score,
        "maint_score": maint,
        "minimalism_score": minimalism,
        "portability_score": portability,
        "footprint_score": footprint,
        "sec_fuzz_score": sec_fuzz,
        "lock_in_risk": worst_lic["lock_in_risk"],
    }


def autotest_scores(stems: list[str], inv: dict[str, Any], findings: dict[str, Any], kind: str) -> dict[str, Any]:
    py_key = "python_gdrivers" if kind == "raster" else "python_ogr"
    cpp_key = "cpp_frmts" if kind == "raster" else "cpp_ogr"
    files = []
    lines = 0
    tests = 0
    asserts = 0
    fuzzers = 0
    skips = 0
    leaks = 0
    bug_mentions = 0
    for stem in stems:
        for rel, st in inv.get(py_key, {}).items():
            name = Path(rel).name
            if name.startswith(stem + "_") or name == stem + ".py":
                files.append(rel)
                lines += st["lines"]
                tests += st["py_tests"]
                asserts += st["asserts"]
                skips += st["skips"]
        for rel, st in inv.get(cpp_key, {}).items():
            parts = rel.split("/")
            match = False
            if kind == "raster" and len(parts) > 2 and parts[2] == stem:
                match = True
            elif kind == "vector" and len(parts) > 4 and parts[2] == "ogrsf_frmts" and parts[3] == stem:
                match = True
            if match:
                files.append(rel)
                lines += st["lines"]
                tests += st["cc_tests"]
                asserts += st["asserts"]
                fuzzers += int(st["is_fuzzer"])
                skips += st["skips"]
                if rel in findings:
                    leaks += findings[rel]["leaks"]
                    bug_mentions += findings[rel]["bug_mentions"]
    # Convert to 0-5 rubric scores
    if lines == 0:
        depth = 0
    elif lines < 150:
        depth = 1
    elif lines < 600:
        depth = 2
    elif lines < 2500:
        depth = 3
    elif lines < 9000:
        depth = 4
    else:
        depth = 5
    if fuzzers >= 2:
        fuzz_s = 5
    elif fuzzers == 1:
        fuzz_s = 4
    elif depth >= 4:
        fuzz_s = 3  # major drivers generally have upstream GDAL fuzzing
    elif depth >= 2:
        fuzz_s = 1
    else:
        fuzz_s = 0
    if leaks >= 2 or (leaks >= 1 and bug_mentions >= 2):
        clean_s = 0 if "jp2kak" in stems else 1
    elif leaks == 1 or bug_mentions >= 6:
        clean_s = 2
    elif bug_mentions >= 3:
        clean_s = 3
    elif lines > 0:
        clean_s = 4
    else:
        clean_s = 3  # unknown/untested — neutral, not penalized twice beyond depth=0
    return {
        "files": len(files),
        "lines": lines,
        "tests": tests,
        "asserts": asserts,
        "fuzzers": fuzzers,
        "skips": skips,
        "leaks_flagged": leaks,
        "bug_mentions": bug_mentions,
        "depth_score": depth,
        "fuzz_score": fuzz_s,
        "clean_score": clean_s,
    }


def classify_raster_archetype(sn: str, local_info: dict[str, Any] | None, doc: dict[str, Any]) -> str:
    if sn == "COG":
        return "cog"
    if sn == "GTiff":
        return "gtiff"
    if sn == "LIBERTIFF":
        return "libertiff"
    if sn == "Zarr":
        return "zarr"
    if sn == "netCDF":
        return "netcdf"
    if sn == "HDF5":
        return "hdf5"
    if sn == "HDF4":
        return "hdf4"
    if sn == "VRT":
        return "vrt"
    if sn == "GTI":
        return "gti"
    if sn in ("STACIT", "STACTA"):
        return "stac"
    if sn == "GPKG":
        return "gpkg_r"
    if sn == "MBTiles":
        return "mbtiles_r"
    if sn == "TileDB":
        return "tiledb_r"
    if sn == "MRF":
        return "mrf"
    if sn == "KEA":
        return "kea"
    if sn == "JP2OpenJPEG":
        return "jp2_open"
    if sn == "JP2KAK":
        return "jp2_kak"
    if sn == "JPIPKAK":
        return "jpip_kak"
    if sn == "JP2Grok":
        return "jp2_grok"
    if sn in ("ECW", "JP2ECW"):
        return "ecw"
    if sn in ("MrSID", "JP2MrSID"):
        return "mrsid"
    if sn in ("PNG", "WEBP", "JPEG", "JPEGXL", "AVIF", "HEIF", "GIF", "BMP", "TGA", "PNM", "EXR"):
        return "web_img"
    if sn in ("BASISU", "KTX2", "DDS"):
        return "gpu_texture"
    if sn in ("GRIB",):
        return "grib"
    if sn in ("BAG", "S102", "S104", "S111"):
        return "hydro_s100"
    if sn in ("NITF", "ADRG", "DTED", "RPFTOC", "ECRGTOC", "SRP", "CALS"):
        return "defense"
    if sn in ("PDS4", "PDS", "ISIS3", "ISIS2", "VICAR", "FITS"):
        return "planetary_astro"
    if sn in ("MEM", "DERIVED", "GDALG"):
        return "virtual_mem"
    if sn in ("WMS", "WMTS", "WCS", "OGCAPI", "EEDAI", "PLMosaic", "DAAS", "NGW"):
        return "remote_service"
    if sn in ("PostGISRaster", "GeoRaster", "SQLite", "OpenFileGDB"):
        return "db_raster"
    if sn in ("PDF", "CAD", "KMLSuperoverlay", "E57"):
        return "doc_cad"
    if sn in ("HFA", "ENVI", "RST", "PCRaster", "SAGA", "ILWIS", "PCIDSK", "GRASS", "RRASTER", "SNAP_TIFF", "MiraMonRaster", "ERS", "GTA"):
        return "gis_raster"
    if sn in ("SAFE", "SENTINEL2", "DIMAP", "RS2", "RCM", "TSX", "COSAR", "CEOS", "SAR_CEOS", "JAXAPALSAR", "ESAT", "L1B", "MSGN", "MSG", "IRIS", "ISCE", "ROI_PAC", "COASP", "AIRSAR", "FAST", "NDF", "TIL", "PRF", "SIGDEM", "GFF"):
        return "eo_sar"
    if sn in ("AAIGrid", "GRASSASCIIGrid", "XYZ", "GSAG", "GXF", "USGSDEM", "ISG", "BYN", "ACE2", "JDEM", "BT", "SRTMHGT", "GTX", "NTv2", "NGSGEOID", "LOSLAS", "HF2", "GSBG", "GS7BG", "NWT_GRD", "ZMAP", "LCP", "Leveller", "Terragen", "SNODAS", "CTG", "SIGDEM"):
        return "dem_grid"
    return "raw_legacy"


def classify_vector_archetype(sn: str) -> str:
    if sn == "GPKG":
        return "gpkg_v"
    if sn == "Parquet":
        return "parquet"
    if sn == "Arrow":
        return "arrow"
    if sn == "FlatGeobuf":
        return "flatgeobuf"
    if sn == "PMTiles":
        return "pmtiles"
    if sn == "MVT":
        return "mvt"
    if sn == "PostgreSQL":
        return "postgis"
    if sn == "PGDump":
        return "pgdump"
    if sn == "SQLite":
        return "sqlite"
    if sn == "OpenFileGDB":
        return "openfilegdb"
    if sn == "FileGDB":
        return "filegdb"
    if sn == "GeoJSON":
        return "geojson"
    if sn == "GeoJSONSeq":
        return "geojsonseq"
    if sn == "JSONFG":
        return "jsonfg"
    if sn == "TopoJSON":
        return "topojson"
    if sn == "ESRIJSON":
        return "esrijson"
    if sn == "ESRI Shapefile":
        return "shapefile"
    if sn == "MapInfo File":
        return "mapinfo"
    if sn == "CSV":
        return "csv"
    if sn == "GML":
        return "gml"
    if sn in ("GMLAS", "NAS", "LVBAG"):
        return "gml_xsd"
    if sn in ("KML", "LIBKML"):
        return "kml"
    if sn in ("GPX", "GeoRSS", "GPSBabel"):
        return "gps_xml"
    if sn == "OSM":
        return "osm"
    if sn in ("OAPIF",):
        return "oapif"
    if sn in ("WFS", "CSW"):
        return "ogc_xml_api"
    if sn in ("ADBC", "ADBC BigQuery"):
        return "adbc"
    if sn == "TileDB":
        return "tiledb_v"
    if sn in ("netCDF",):
        return "netcdf_v"
    if sn in ("VRT", "GDALG"):
        return "vrt_v"
    if sn in ("MEM", "Memory"):
        return "mem_v"
    if sn in ("OCI", "HANA", "IDB", "MSSQLSpatial", "MySQL", "ODBC", "PGeo", "MongoDBv3"):
        return "db_other"
    if sn in ("DWG", "DGNv8"):
        return "cad_prop"
    if sn in ("DXF", "DGN", "CAD"):
        return "cad_open"
    if sn in ("XLSX", "ODS", "XLS"):
        return "spreadsheet"
    if sn in ("S57", "GTFS", "XODR", "PDS", "INTERLIS 1", "SOSI", "EDIGEO", "TIGER", "UK .NTF", "VDV", "VFK", "SXF", "Selafin", "WAsP"):
        return "domain_std"
    if sn in ("Elasticsearch", "AmigoCloud", "CARTO", "EEDA", "NGW", "PLScenes", "AIVector", "MapML"):
        return "cloud_api"
    if sn == "PDF":
        return "pdf_v"
    if sn == "GRASS":
        return "grass_v"
    return "legacy_vec"


# Base 55-metric templates per archetype (R01..R55)
RASTER_BASE: dict[str, dict[str, int]] = {
    "cog":         dict(R01=5,R02=5,R03=5,R04=5,R05=5,R06=5,R07=5,R08=5,R09=5,R10=4,R11=4,R12=3,R13=5,R14=5,R15=5,R16=5,R17=5,R18=4,R19=5,R20=5,R21=5,R22=5,R23=4,R24=1,R25=4,R26=5,R27=5,R28=5,R29=5,R30=5,R31=5,R32=3,R33=5,R34=5,R35=5,R36=5,R37=5,R38=5,R39=5,R40=4,R41=5,R42=4,R43=4,R44=5,R45=5,R46=4,R47=4,R48=3,R49=4,R50=1,R51=5,R52=5,R53=5,R54=5,R55=0),
    "gtiff":       dict(R01=5,R02=5,R03=5,R04=5,R05=5,R06=5,R07=5,R08=5,R09=5,R10=4,R11=4,R12=3,R13=5,R14=5,R15=5,R16=4,R17=4,R18=4,R19=5,R20=3,R21=5,R22=4,R23=4,R24=4,R25=3,R26=5,R27=5,R28=5,R29=4,R30=5,R31=5,R32=5,R33=5,R34=2,R35=5,R36=5,R37=5,R38=5,R39=5,R40=4,R41=5,R42=4,R43=4,R44=5,R45=5,R46=4,R47=4,R48=3,R49=4,R50=1,R51=5,R52=5,R53=5,R54=5,R55=0),
    "libertiff":   dict(R01=4,R02=4,R03=3,R04=4,R05=2,R06=3,R07=4,R08=3,R09=3,R10=3,R11=1,R12=1,R13=3,R14=3,R15=3,R16=4,R17=3,R18=4,R19=3,R20=4,R21=5,R22=4,R23=2,R24=0,R25=3,R26=4,R27=1,R28=2,R29=1,R30=3,R31=5,R32=2,R33=2,R34=4,R35=4,R36=3,R37=4,R38=4,R39=5,R40=5,R41=4,R42=5,R43=5,R44=2,R45=2,R46=4,R47=4,R48=4,R49=4,R50=1,R51=5,R52=3,R53=3,R54=2,R55=0),
    "zarr":        dict(R01=5,R02=5,R03=4,R04=5,R05=3,R06=1,R07=5,R08=4,R09=4,R10=5,R11=2,R12=5,R13=5,R14=5,R15=4,R16=5,R17=4,R18=5,R19=4,R20=5,R21=5,R22=5,R23=5,R24=5,R25=4,R26=4,R27=3,R28=5,R29=4,R30=5,R31=5,R32=5,R33=5,R34=4,R35=4,R36=5,R37=3,R38=4,R39=5,R40=3,R41=5,R42=4,R43=4,R44=5,R45=3,R46=3,R47=4,R48=4,R49=4,R50=5,R51=5,R52=4,R53=5,R54=4,R55=0),
    "netcdf":      dict(R01=5,R02=5,R03=4,R04=5,R05=2,R06=1,R07=4,R08=5,R09=3,R10=5,R11=2,R12=5,R13=4,R14=4,R15=3,R16=5,R17=1,R18=4,R19=4,R20=2,R21=4,R22=3,R23=3,R24=4,R25=3,R26=5,R27=4,R28=5,R29=2,R30=5,R31=5,R32=5,R33=5,R34=3,R35=4,R36=5,R37=4,R38=4,R39=5,R40=2,R41=5,R42=4,R43=2,R44=5,R45=3,R46=4,R47=4,R48=2,R49=3,R50=4,R51=5,R52=5,R53=4,R54=5,R55=3),
    "hdf5":        dict(R01=5,R02=5,R03=4,R04=5,R05=2,R06=1,R07=3,R08=4,R09=2,R10=5,R11=1,R12=5,R13=4,R14=4,R15=3,R16=5,R17=1,R18=4,R19=4,R20=2,R21=4,R22=3,R23=3,R24=3,R25=2,R26=4,R27=3,R28=5,R29=1,R30=4,R31=5,R32=3,R33=3,R34=3,R35=3,R36=4,R37=4,R38=4,R39=5,R40=2,R41=4,R42=3,R43=2,R44=4,R45=3,R46=4,R47=4,R48=2,R49=3,R50=4,R51=5,R52=4,R53=3,R54=4,R55=0),
    "hdf4":        dict(R01=4,R02=4,R03=3,R04=4,R05=1,R06=2,R07=3,R08=4,R09=1,R10=4,R11=1,R12=5,R13=2,R14=2,R15=2,R16=3,R17=1,R18=2,R19=3,R20=1,R21=2,R22=2,R23=1,R24=1,R25=0,R26=3,R27=3,R28=3,R29=0,R30=4,R31=4,R32=3,R33=2,R34=3,R35=3,R36=3,R37=4,R38=4,R39=5,R40=3,R41=2,R42=3,R43=3,R44=4,R45=4,R46=1,R47=3,R48=2,R49=2,R50=0,R51=5,R52=3,R53=1,R54=3,R55=0),
    "vrt":         dict(R01=5,R02=5,R03=5,R04=5,R05=0,R06=5,R07=5,R08=5,R09=5,R10=5,R11=4,R12=5,R13=0,R14=0,R15=0,R16=5,R17=4,R18=5,R19=2,R20=4,R21=5,R22=4,R23=3,R24=3,R25=4,R26=3,R27=4,R28=4,R29=1,R30=3,R31=5,R32=4,R33=4,R34=4,R35=4,R36=5,R37=4,R38=5,R39=5,R40=5,R41=5,R42=5,R43=5,R44=5,R45=3,R46=4,R47=4,R48=2,R49=3,R50=0,R51=5,R52=3,R53=4,R54=4,R55=3),
    "gti":         dict(R01=5,R02=5,R03=5,R04=5,R05=0,R06=4,R07=5,R08=4,R09=4,R10=4,R11=1,R12=2,R13=0,R14=0,R15=0,R16=5,R17=4,R18=5,R19=3,R20=5,R21=5,R22=4,R23=3,R24=2,R25=4,R26=3,R27=2,R28=3,R29=1,R30=4,R31=5,R32=2,R33=3,R34=4,R35=4,R36=4,R37=3,R38=5,R39=5,R40=5,R41=5,R42=5,R43=5,R44=2,R45=1,R46=4,R47=4,R48=4,R49=4,R50=0,R51=5,R52=3,R53=5,R54=3,R55=0),
    "stac":        dict(R01=5,R02=5,R03=4,R04=5,R05=0,R06=4,R07=5,R08=4,R09=4,R10=5,R11=1,R12=3,R13=0,R14=0,R15=0,R16=5,R17=4,R18=5,R19=2,R20=5,R21=5,R22=4,R23=3,R24=0,R25=5,R26=4,R27=3,R28=4,R29=3,R30=5,R31=5,R32=2,R33=3,R34=4,R35=4,R36=4,R37=3,R38=5,R39=5,R40=4,R41=5,R42=5,R43=4,R44=2,R45=1,R46=4,R47=4,R48=4,R49=4,R50=0,R51=5,R52=3,R53=5,R54=4,R55=0),
    "gpkg_r":      dict(R01=3,R02=3,R03=4,R04=4,R05=2,R06=3,R07=5,R08=2,R09=4,R10=4,R11=2,R12=3,R13=3,R14=2,R15=4,R16=4,R17=5,R18=4,R19=4,R20=3,R21=5,R22=4,R23=2,R24=4,R25=2,R26=5,R27=5,R28=4,R29=3,R30=5,R31=5,R32=5,R33=4,R34=4,R35=4,R36=5,R37=5,R38=5,R39=5,R40=4,R41=5,R42=5,R43=5,R44=5,R45=3,R46=4,R47=4,R48=4,R49=4,R50=2,R51=5,R52=5,R53=4,R54=5,R55=5),
    "mbtiles_r":   dict(R01=1,R02=2,R03=3,R04=3,R05=2,R06=3,R07=1,R08=1,R09=1,R10=2,R11=0,R12=1,R13=3,R14=1,R15=4,R16=2,R17=5,R18=3,R19=4,R20=3,R21=4,R22=4,R23=2,R24=3,R25=2,R26=3,R27=4,R28=4,R29=4,R30=3,R31=5,R32=4,R33=3,R34=4,R35=4,R36=4,R37=3,R38=5,R39=5,R40=4,R41=4,R42=5,R43=5,R44=2,R45=1,R46=4,R47=4,R48=4,R49=4,R50=0,R51=5,R52=3,R53=3,R54=4,R55=4),
    "tiledb_r":    dict(R01=5,R02=5,R03=4,R04=5,R05=2,R06=2,R07=5,R08=3,R09=4,R10=4,R11=2,R12=4,R13=5,R14=4,R15=4,R16=5,R17=4,R18=5,R19=4,R20=5,R21=2,R22=5,R23=5,R24=5,R25=5,R26=3,R27=2,R28=4,R29=2,R30=3,R31=4,R32=4,R33=4,R34=4,R35=4,R36=4,R37=3,R38=2,R39=5,R40=1,R41=4,R42=3,R43=1,R44=0,R45=0,R46=3,R47=4,R48=3,R49=4,R50=4,R51=5,R52=3,R53=4,R54=3,R55=5),
    "mrf":         dict(R01=5,R02=5,R03=4,R04=5,R05=5,R06=3,R07=4,R08=3,R09=2,R10=3,R11=1,R12=1,R13=4,R14=5,R15=4,R16=4,R17=5,R18=4,R19=2,R20=5,R21=5,R22=5,R23=3,R24=4,R25=4,R26=3,R27=2,R28=2,R29=2,R30=3,R31=4,R32=4,R33=4,R34=4,R35=4,R36=4,R37=3,R38=5,R39=5,R40=4,R41=3,R42=4,R43=4,R44=1,R45=0,R46=3,R47=4,R48=3,R49=4,R50=0,R51=5,R52=3,R53=2,R54=3,R55=0),
    "kea":         dict(R01=5,R02=5,R03=4,R04=5,R05=0,R06=3,R07=4,R08=3,R09=2,R10=4,R11=5,R12=1,R13=2,R14=3,R15=3,R16=4,R17=4,R18=4,R19=4,R20=2,R21=2,R22=3,R23=2,R24=4,R25=1,R26=3,R27=2,R28=2,R29=0,R30=2,R31=4,R32=4,R33=3,R34=4,R35=3,R36=3,R37=4,R38=2,R39=5,R40=2,R41=3,R42=3,R43=3,R44=0,R45=0,R46=3,R47=4,R48=2,R49=3,R50=2,R51=5,R52=3,R53=2,R54=3,R55=0),
    "jp2_open":    dict(R01=4,R02=4,R03=4,R04=4,R05=4,R06=4,R07=5,R08=3,R09=3,R10=3,R11=1,R12=2,R13=2,R14=4,R15=4,R16=4,R17=5,R18=4,R19=4,R20=3,R21=5,R22=3,R23=3,R24=1,R25=2,R26=5,R27=4,R28=4,R29=2,R30=4,R31=5,R32=3,R33=4,R34=3,R35=4,R36=5,R37=5,R38=4,R39=5,R40=4,R41=4,R42=5,R43=4,R44=3,R45=3,R46=4,R47=4,R48=2,R49=3,R50=2,R51=5,R52=4,R53=3,R54=4,R55=2),
    "jp2_kak":     dict(R01=3,R02=4,R03=4,R04=4,R05=4,R06=4,R07=5,R08=3,R09=3,R10=3,R11=1,R12=2,R13=3,R14=4,R15=5,R16=4,R17=5,R18=4,R19=4,R20=3,R21=5,R22=4,R23=4,R24=1,R25=2,R26=5,R27=3,R28=2,R29=1,R30=4,R31=0,R32=3,R33=4,R34=3,R35=1,R36=4,R37=5,R38=1,R39=0,R40=2,R41=4,R42=3,R43=3,R44=3,R45=4,R46=0,R47=1,R48=2,R49=2,R50=2,R51=4,R52=2,R53=3,R54=3,R55=2),
    "jpip_kak":    dict(R01=3,R02=3,R03=2,R04=3,R05=3,R06=3,R07=4,R08=2,R09=2,R10=2,R11=0,R12=1,R13=2,R14=3,R15=4,R16=3,R17=5,R18=4,R19=3,R20=4,R21=0,R22=3,R23=2,R24=0,R25=3,R26=4,R27=1,R28=1,R29=1,R30=3,R31=0,R32=1,R33=1,R34=2,R35=2,R36=2,R37=2,R38=0,R39=0,R40=2,R41=3,R42=2,R43=3,R44=0,R45=0,R46=3,R47=2,R48=1,R49=2,R50=0,R51=4,R52=0,R53=1,R54=1,R55=0),
    "jp2_grok":    dict(R01=4,R02=4,R03=4,R04=4,R05=4,R06=4,R07=5,R08=3,R09=3,R10=3,R11=1,R12=2,R13=3,R14=4,R15=5,R16=4,R17=5,R18=4,R19=4,R20=3,R21=5,R22=4,R23=4,R24=1,R25=2,R26=5,R27=2,R28=2,R29=1,R30=4,R31=3,R32=3,R33=4,R34=3,R35=3,R36=3,R37=5,R38=2,R39=2,R40=3,R41=3,R42=3,R43=3,R44=0,R45=0,R46=3,R47=3,R48=2,R49=3,R50=2,R51=5,R52=3,R53=3,R54=3,R55=0),
    "ecw":         dict(R01=2,R02=4,R03=2,R04=1,R05=3,R06=3,R07=3,R08=2,R09=1,R10=2,R11=0,R12=1,R13=2,R14=2,R15=5,R16=4,R17=5,R18=4,R19=4,R20=2,R21=2,R22=4,R23=4,R24=1,R25=2,R26=1,R27=4,R28=1,R29=1,R30=2,R31=0,R32=3,R33=3,R34=2,R35=2,R36=3,R37=4,R38=1,R39=1,R40=2,R41=3,R42=2,R43=2,R44=0,R45=0,R46=3,R47=2,R48=0,R49=2,R50=0,R51=3,R52=1,R53=1,R54=2,R55=0),
    "mrsid":       dict(R01=2,R02=4,R03=2,R04=2,R05=3,R06=3,R07=3,R08=2,R09=1,R10=2,R11=0,R12=1,R13=2,R14=2,R15=4,R16=4,R17=5,R18=4,R19=4,R20=2,R21=2,R22=4,R23=3,R24=0,R25=0,R26=1,R27=4,R28=1,R29=0,R30=2,R31=0,R32=1,R33=1,R34=3,R35=2,R36=3,R37=4,R38=1,R39=0,R40=2,R41=2,R42=2,R43=2,R44=0,R45=0,R46=3,R47=2,R48=0,R49=2,R50=0,R51=3,R52=1,R53=1,R54=2,R55=0),
    "web_img":     dict(R01=2,R02=2,R03=3,R04=3,R05=2,R06=4,R07=1,R08=1,R09=0,R10=2,R11=1,R12=0,R13=2,R14=1,R15=4,R16=0,R17=0,R18=1,R19=3,R20=1,R21=5,R22=0,R23=2,R24=1,R25=1,R26=5,R27=5,R28=5,R29=5,R30=3,R31=5,R32=3,R33=3,R34=4,R35=4,R36=3,R37=5,R38=4,R39=5,R40=4,R41=5,R42=5,R43=4,R44=3,R45=3,R46=4,R47=4,R48=3,R49=3,R50=2,R51=5,R52=4,R53=4,R54=4,R55=0),
    "gpu_texture": dict(R01=1,R02=2,R03=2,R04=0,R05=2,R06=2,R07=0,R08=0,R09=0,R10=1,R11=0,R12=0,R13=3,R14=0,R15=4,R16=2,R17=3,R18=1,R19=3,R20=2,R21=4,R22=3,R23=3,R24=1,R25=0,R26=3,R27=0,R28=2,R29=4,R30=2,R31=4,R32=3,R33=2,R34=3,R35=3,R36=2,R37=4,R38=2,R39=5,R40=3,R41=3,R42=4,R43=3,R44=0,R45=0,R46=3,R47=3,R48=3,R49=3,R50=1,R51=5,R52=1,R53=3,R54=2,R55=0),
    "grib":        dict(R01=3,R02=5,R03=3,R04=3,R05=3,R06=0,R07=3,R08=4,R09=2,R10=4,R11=1,R12=4,R13=3,R14=4,R15=2,R16=0,R17=0,R18=3,R19=3,R20=2,R21=4,R22=2,R23=1,R24=0,R25=1,R26=5,R27=3,R28=4,R29=1,R30=5,R31=5,R32=2,R33=2,R34=3,R35=3,R36=4,R37=4,R38=5,R39=5,R40=4,R41=4,R42=4,R43=4,R44=5,R45=5,R46=1,R47=4,R48=1,R49=3,R50=0,R51=5,R52=4,R53=3,R54=4,R55=0),
    "hydro_s100":  dict(R01=3,R02=3,R03=4,R04=5,R05=0,R06=0,R07=5,R08=3,R09=4,R10=4,R11=1,R12=4,R13=2,R14=3,R15=2,R16=4,R17=1,R18=4,R19=4,R20=2,R21=3,R22=3,R23=2,R24=2,R25=0,R26=5,R27=3,R28=3,R29=1,R30=5,R31=5,R32=3,R33=3,R34=3,R35=4,R36=4,R37=4,R38=4,R39=5,R40=2,R41=4,R42=3,R43=2,R44=2,R45=1,R46=4,R47=4,R48=2,R49=3,R50=2,R51=5,R52=4,R53=4,R54=3,R55=2),
    "defense":     dict(R01=4,R02=4,R03=3,R04=4,R05=3,R06=3,R07=4,R08=5,R09=2,R10=5,R11=1,R12=3,R13=3,R14=3,R15=3,R16=3,R17=2,R18=3,R19=3,R20=2,R21=4,R22=3,R23=2,R24=2,R25=1,R26=5,R27=3,R28=2,R29=0,R30=5,R31=4,R32=3,R33=3,R34=3,R35=3,R36=4,R37=4,R38=5,R39=5,R40=4,R41=4,R42=4,R43=4,R44=3,R45=2,R46=4,R47=4,R48=1,R49=2,R50=1,R51=5,R52=4,R53=2,R54=3,R55=0),
    "planetary_astro": dict(R01=5,R02=4,R03=4,R04=5,R05=0,R06=2,R07=4,R08=3,R09=2,R10=5,R11=1,R12=3,R13=1,R14=2,R15=1,R16=2,R17=0,R18=4,R19=3,R20=2,R21=4,R22=2,R23=1,R24=2,R25=0,R26=5,R27=3,R28=4,R29=1,R30=5,R31=5,R32=4,R33=3,R34=3,R35=3,R36=4,R37=4,R38=4,R39=5,R40=4,R41=4,R42=4,R43=4,R44=2,R45=1,R46=4,R47=4,R48=3,R49=3,R50=1,R51=5,R52=5,R53=3,R54=4,R55=3),
    "virtual_mem": dict(R01=5,R02=5,R03=5,R04=5,R05=0,R06=4,R07=5,R08=4,R09=4,R10=4,R11=3,R12=4,R13=0,R14=0,R15=0,R16=3,R17=3,R18=2,R19=3,R20=0,R21=0,R22=5,R23=2,R24=5,R25=0,R26=3,R27=3,R28=4,R29=0,R30=2,R31=5,R32=4,R33=3,R34=4,R35=4,R36=4,R37=3,R38=5,R39=5,R40=5,R41=5,R42=5,R43=5,R44=4,R45=1,R46=4,R47=4,R48=4,R49=3,R50=0,R51=5,R52=0,R53=4,R54=3,R55=4),
    "remote_service": dict(R01=3,R02=3,R03=3,R04=3,R05=2,R06=3,R07=4,R08=2,R09=1,R10=3,R11=0,R12=3,R13=3,R14=2,R15=3,R16=4,R17=5,R18=5,R19=4,R20=4,R21=0,R22=3,R23=3,R24=0,R25=5,R26=5,R27=4,R28=3,R29=4,R30=5,R31=4,R32=2,R33=3,R34=3,R35=3,R36=4,R37=3,R38=5,R39=5,R40=4,R41=5,R42=5,R43=4,R44=0,R45=0,R46=3,R47=3,R48=3,R49=3,R50=0,R51=5,R52=0,R53=4,R54=3,R55=0),
    "db_raster":   dict(R01=4,R02=4,R03=4,R04=4,R05=1,R06=2,R07=5,R08=3,R09=3,R10=4,R11=1,R12=3,R13=2,R14=2,R15=2,R16=4,R17=4,R18=4,R19=4,R20=2,R21=0,R22=4,R23=3,R24=4,R25=4,R26=4,R27=3,R28=3,R29=1,R30=4,R31=4,R32=4,R33=3,R34=3,R35=3,R36=4,R37=3,R38=4,R39=5,R40=3,R41=5,R42=4,R43=2,R44=0,R45=0,R46=3,R47=4,R48=3,R49=4,R50=3,R51=5,R52=2,R53=3,R54=4,R55=2),
    "doc_cad":     dict(R01=2,R02=2,R03=2,R04=2,R05=2,R06=3,R07=3,R08=2,R09=1,R10=3,R11=0,R12=1,R13=2,R14=1,R15=3,R16=2,R17=1,R18=2,R19=4,R20=1,R21=4,R22=2,R23=1,R24=1,R25=0,R26=5,R27=4,R28=3,R29=3,R30=4,R31=4,R32=3,R33=3,R34=3,R35=3,R36=3,R37=4,R38=4,R39=3,R40=2,R41=4,R42=3,R43=2,R44=0,R45=0,R46=3,R47=3,R48=1,R49=2,R50=0,R51=5,R52=3,R53=3,R54=3,R55=4),
    "gis_raster":  dict(R01=4,R02=4,R03=3,R04=4,R05=0,R06=3,R07=4,R08=3,R09=1,R10=3,R11=3,R12=1,R13=2,R14=2,R15=2,R16=2,R17=2,R18=3,R19=2,R20=1,R21=4,R22=2,R23=1,R24=3,R25=0,R26=2,R27=3,R28=2,R29=0,R30=2,R31=3,R32=4,R33=2,R34=3,R35=3,R36=3,R37=3,R38=5,R39=5,R40=5,R41=4,R42=4,R43=5,R44=2,R45=1,R46=3,R47=4,R48=2,R49=2,R50=0,R51=5,R52=2,R53=2,R54=2,R55=0),
    "eo_sar":      dict(R01=4,R02=4,R03=3,R04=4,R05=0,R06=1,R07=3,R08=4,R09=1,R10=4,R11=0,R12=3,R13=1,R14=1,R15=1,R16=1,R17=0,R18=3,R19=1,R20=1,R21=4,R22=2,R23=1,R24=0,R25=0,R26=3,R27=2,R28=2,R29=0,R30=4,R31=4,R32=1,R33=1,R34=3,R35=3,R36=3,R37=3,R38=5,R39=5,R40=5,R41=4,R42=4,R43=5,R44=0,R45=0,R46=3,R47=3,R48=2,R49=2,R50=0,R51=5,R52=3,R53=2,R54=2,R55=0),
    "dem_grid":    dict(R01=2,R02=0,R03=2,R04=3,R05=0,R06=0,R07=2,R08=2,R09=1,R10=1,R11=0,R12=0,R13=0,R14=0,R15=0,R16=0,R17=0,R18=2,R19=3,R20=0,R21=4,R22=1,R23=0,R24=1,R25=0,R26=2,R27=3,R28=2,R29=0,R30=2,R31=4,R32=2,R33=1,R34=3,R35=3,R36=2,R37=2,R38=5,R39=5,R40=5,R41=4,R42=5,R43=5,R44=1,R45=1,R46=3,R47=4,R48=3,R49=2,R50=0,R51=5,R52=2,R53=1,R54=2,R55=0),
    "raw_legacy":  dict(R01=3,R02=2,R03=1,R04=3,R05=0,R06=1,R07=1,R08=1,R09=0,R10=1,R11=0,R12=0,R13=0,R14=0,R15=0,R16=0,R17=0,R18=2,R19=1,R20=0,R21=4,R22=1,R23=0,R24=1,R25=0,R26=1,R27=2,R28=1,R29=0,R30=1,R31=3,R32=1,R33=1,R34=2,R35=2,R36=2,R37=2,R38=5,R39=5,R40=5,R41=4,R42=5,R43=5,R44=0,R45=0,R46=3,R47=3,R48=2,R49=1,R50=0,R51=5,R52=1,R53=1,R54=1,R55=0),
}

VECTOR_BASE: dict[str, dict[str, int]] = {
    "gpkg_v":      dict(V01=5,V02=4,V03=5,V04=4,V05=4,V06=5,V07=5,V08=5,V09=3,V10=4,V11=4,V12=3,V13=4,V14=1,V15=3,V16=4,V17=5,V18=2,V19=4,V20=5,V21=3,V22=5,V23=5,V24=4,V25=3,V26=5,V27=5,V28=5,V29=2,V30=5,V31=5,V32=5,V33=5,V34=5,V35=5,V36=5,V37=5,V38=5,V39=5,V40=4,V41=5,V42=5,V43=5,V44=5,V45=3,V46=4,V47=5,V48=4,V49=5,V50=4,V51=5,V52=5,V53=5,V54=5,V55=5),
    "parquet":     dict(V01=5,V02=3,V03=4,V04=5,V05=3,V06=2,V07=5,V08=4,V09=0,V10=5,V11=5,V12=3,V13=5,V14=5,V15=5,V16=5,V17=5,V18=2,V19=4,V20=5,V21=5,V22=5,V23=4,V24=5,V25=1,V26=4,V27=4,V28=5,V29=3,V30=5,V31=5,V32=2,V33=5,V34=4,V35=5,V36=5,V37=5,V38=3,V39=5,V40=2,V41=5,V42=3,V43=1,V44=4,V45=2,V46=4,V47=5,V48=4,V49=4,V50=3,V51=5,V52=4,V53=5,V54=5,V55=0),
    "arrow":       dict(V01=5,V02=3,V03=4,V04=5,V05=3,V06=1,V07=5,V08=4,V09=0,V10=4,V11=5,V12=3,V13=5,V14=4,V15=5,V16=4,V17=5,V18=1,V19=1,V20=5,V21=3,V22=5,V23=3,V24=5,V25=0,V26=4,V27=3,V28=5,V29=3,V30=4,V31=5,V32=2,V33=4,V34=4,V35=5,V36=4,V37=5,V38=3,R40=0,V39=5,V40=2,V41=5,V42=3,V43=1,V44=2,V45=1,V46=4,V47=5,V48=4,V49=4,V50=2,V51=5,V52=2,V53=5,V54=4,V55=0),
    "flatgeobuf":  dict(V01=5,V02=3,V03=4,V04=4,V05=2,V06=1,V07=5,V08=5,V09=0,V10=3,V11=3,V12=3,V13=4,V14=0,V15=2,V16=4,V17=5,V18=1,V19=4,V20=4,V21=5,V22=5,V23=2,V24=4,V25=0,V26=3,V27=4,V28=5,V29=4,V30=4,V31=5,V32=2,V33=3,V34=5,V35=4,V36=4,V37=5,V38=5,V39=5,V40=5,V41=4,V42=5,V43=5,V44=0,R45=0,V45=0,V46=4,V47=5,V48=5,V49=4,V50=1,V51=5,V52=4,V53=5,V54=4,V55=0),
    "pmtiles":     dict(V01=4,V02=0,V03=0,V04=3,V05=1,V06=3,V07=1,V08=0,V09=0,V10=3,V11=2,V12=1,V13=5,V14=4,V15=2,V16=5,V17=5,V18=1,V19=4,V20=3,V21=5,V22=5,V23=1,V24=3,V25=0,V26=3,V27=3,V28=4,V29=5,V30=4,V31=5,V32=2,V33=4,V34=4,V35=3,V36=4,V37=5,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=0,V45=0,V46=4,V47=4,V48=4,V49=4,V50=1,V51=5,V52=2,V53=5,V54=5,V55=3),
    "mvt":         dict(V01=4,V02=0,V03=0,V04=3,V05=1,V06=3,V07=1,V08=0,V09=0,V10=3,V11=2,V12=1,V13=5,V14=3,V15=2,V16=4,V17=2,V18=1,V19=3,V20=2,V21=4,V22=4,V23=1,V24=2,V25=0,V26=4,V27=4,V28=5,V29=5,V30=4,V31=5,V32=2,V33=4,V34=4,V35=3,V36=5,V37=3,V38=5,V39=5,V40=4,V41=4,V42=5,V43=5,V44=0,V45=0,V46=4,V47=4,V48=4,V49=3,V50=0,V51=5,V52=2,V53=4,V54=5,V55=0),
    "postgis":     dict(V01=5,V02=5,V03=4,V04=5,V05=5,V06=5,V07=5,V08=5,V09=2,V10=5,V11=5,V12=5,V13=4,V14=3,V15=4,V16=5,V17=0,V18=2,V19=5,V20=4,V21=0,V22=0,V23=5,V24=4,V25=5,V26=5,V27=5,V28=5,V29=2,V30=5,V31=5,V32=5,V33=5,V34=4,V35=5,V36=5,V37=4,V38=4,V39=5,V40=4,V41=5,V42=5,V43=4,V44=0,V45=0,V46=4,V47=5,V48=3,V49=5,V50=5,V51=5,V52=4,V53=5,V54=5,V55=2),
    "pgdump":      dict(V01=5,V02=5,V03=4,V04=5,V05=4,V06=4,V07=5,V08=3,V09=0,V10=3,V11=4,V12=4,V13=0,V14=0,V15=0,V16=4,V17=5,V18=5,V19=0,V20=0,V21=0,V22=4,V23=0,V24=3,V25=0,V26=4,V27=3,V28=3,V29=0,V30=4,V31=5,V32=2,R33=0,V33=4,V34=4,V35=4,V36=4,V37=1,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=0,V45=0,V46=4,V47=4,V48=3,V49=3,V50=0,V51=5,V52=4,V53=3,V54=4,V55=0),
    "sqlite":      dict(V01=5,V02=4,V03=4,V04=4,V05=4,V06=5,V07=5,V08=3,V09=1,V10=3,V11=4,V12=3,V13=4,V14=1,V15=3,V16=4,V17=5,V18=2,V19=3,V20=4,V21=3,V22=5,V23=5,V24=3,V25=3,V26=4,V27=4,V28=4,V29=1,V30=4,V31=5,V32=5,V33=5,V34=3,V35=4,V36=5,V37=4,V38=5,V39=4,V40=2,V41=3,V42=4,V43=3,V44=5,V45=3,V46=4,V47=4,V48=4,V49=5,V50=4,V51=5,V52=4,V53=3,V54=5,V55=2),
    "openfilegdb": dict(V01=5,V02=4,V03=5,V04=4,V05=4,V06=5,V07=5,V08=3,V09=1,V10=4,V11=4,V12=3,V13=4,V14=1,V15=2,V16=4,V17=3,V18=1,V19=4,V20=4,V21=2,V22=4,V23=4,V24=3,V25=2,V26=2,V27=5,V28=4,V29=0,V30=4,V31=4,V32=5,V33=4,V34=4,V35=4,V36=5,V37=5,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=5,V45=3,V46=3,V47=4,V48=3,V49=3,V50=1,V51=5,V52=3,R53=0,V53=4,V54=3,V55=3),
    "filegdb":     dict(V01=5,V02=4,V03=4,V04=4,V05=4,V06=5,V07=5,V08=2,V09=1,V10=3,V11=4,V12=3,V13=4,V14=1,V15=2,V16=4,V17=3,V18=0,V19=4,V20=4,V21=0,V22=0,V23=3,V24=2,V25=1,V26=1,V27=4,V28=2,V29=0,V30=4,V31=0,V32=4,V33=3,V34=3,V35=2,V36=3,V37=4,V38=1,V39=0,V40=1,V41=1,V42=1,V43=2,V44=0,V45=0,V46=3,V47=3,V48=0,V49=2,V50=0,V51=1,V52=1,V53=0,V54=2,V55=0),
    "geojson":     dict(V01=5,V02=2,V03=5,V04=3,V05=1,V06=0,V07=2,V08=1,V09=0,V10=2,V11=1,V12=2,V13=1,V14=0,V15=0,V16=1,V17=5,V18=4,V19=0,V20=0,V21=1,V22=5,V23=1,V24=2,V25=0,V26=5,V27=5,V28=5,V29=5,V30=5,V31=5,V32=3,V33=4,V34=4,V35=3,V36=5,V37=4,V38=5,V39=5,V40=5,V41=4,V42=5,V43=5,V44=4,V45=4,V46=4,V47=4,V48=4,V49=2,V50=0,V51=5,V52=4,V53=4,V54=5,V55=0),
    "geojsonseq":  dict(V01=5,V02=2,V03=5,V04=3,V05=1,V06=0,V07=2,V08=1,V09=0,V10=1,V11=1,V12=2,V13=1,V14=0,V15=0,V16=3,V17=5,V18=5,V19=0,V20=0,V21=1,V22=5,V23=1,V24=3,V25=0,V26=5,V27=4,V28=5,V29=4,V30=4,V31=5,V32=3,V33=3,V34=4,V35=4,V36=4,V37=3,V38=5,V39=5,V40=5,V41=4,V42=5,V43=5,V44=3,V45=2,V46=4,V47=5,V48=4,V49=4,V50=0,V51=5,V52=4,V53=5,V54=5,V55=0),
    "jsonfg":      dict(V01=5,V02=4,V03=5,V04=4,V05=1,V06=1,V07=5,V08=3,V09=0,V10=3,V11=2,V12=2,V13=1,V14=0,V15=0,V16=2,V17=5,V18=4,V19=0,V20=0,V21=1,V22=5,V23=1,V24=2,V25=0,V26=5,V27=2,V28=3,V29=4,V30=4,V31=5,V32=2,V33=3,V34=4,V35=4,V36=4,V37=4,V38=5,V39=5,V40=5,V41=4,V42=5,V43=5,V44=0,V45=0,V46=4,V47=4,V48=4,V49=2,V50=0,V51=5,V52=3,V53=4,V54=3,V55=0),
    "topojson":    dict(V01=4,V02=1,V03=1,V04=2,V05=0,V06=3,V07=2,V08=0,V09=0,V10=2,V11=1,V12=5,V13=2,V14=0,V15=0,V16=1,V17=5,V18=3,V19=0,V20=0,V21=0,V22=4,V23=0,V24=1,V25=0,V26=3,V27=3,V28=4,V29=5,V30=3,V31=5,V32=1,V33=1,V34=3,V35=2,V36=2,V37=3,V38=5,V39=5,V40=5,V41=4,V42=5,V43=5,V44=2,V45=1,V46=4,V47=3,V48=4,V49=2,V50=0,V51=5,V52=2,V53=2,V54=4,V55=0),
    "esrijson":    dict(V01=4,V02=3,V03=4,V04=3,V05=2,V06=0,V07=4,V08=0,V09=1,V10=2,V11=2,V12=2,V13=1,V14=0,V15=0,V16=1,V17=5,V18=3,V19=0,V20=0,V21=0,V22=4,V23=0,V24=1,V25=0,V26=2,V27=4,V28=3,V29=4,V30=3,V31=3,V32=1,V33=1,V34=3,V35=3,V36=3,V37=3,V38=5,V39=5,V40=5,V41=4,V42=5,R43=0,V43=5,V44=3,V45=1,V46=4,V47=3,V48=4,V49=2,V50=0,V51=5,V52=2,V53=3,V54=3,V55=0),
    "shapefile":   dict(V01=4,V02=2,V03=3,V04=1,V05=0,V06=0,V07=4,V08=0,V09=0,V10=0,V11=0,V12=1,V13=3,V14=0,V15=1,V16=2,V17=0,V18=1,V19=1,V20=4,V21=1,V22=4,V23=2,V24=3,V25=1,V26=2,V27=5,V28=5,V29=0,V30=4,V31=4,V32=4,V33=4,V34=1,V35=0,V36=5,V37=4,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=5,V45=5,V46=2,V47=2,V48=2,V49=1,V50=0,V51=5,V52=3,V53=1,V54=4,V55=0),
    "mapinfo":     dict(V01=4,V02=0,V03=2,V04=2,V05=0,V06=0,V07=4,V08=0,V09=4,V10=1,V11=2,V12=1,V13=3,V14=0,V15=1,V16=2,V17=1,V18=2,V19=2,V20=3,V21=0,V22=3,V23=1,V24=2,V25=1,V26=2,V27=3,V28=2,V29=0,V30=3,V31=3,V32=3,V33=3,V34=3,V35=2,V36=4,V37=4,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=5,V45=4,V46=3,V47=3,V48=2,V49=2,V50=0,V51=5,V52=2,V53=1,V54=2,V55=0),
    "csv":         dict(V01=3,V02=2,V03=4,V04=1,V05=0,V06=0,V07=1,V08=0,V09=0,V10=0,V11=1,V12=0,V13=1,V14=0,V15=0,V16=3,V17=5,V18=5,V19=0,V20=0,V21=1,V22=5,V23=1,V24=3,V25=0,V26=5,V27=5,V28=5,V29=3,V30=4,V31=5,V32=2,V33=4,V34=3,V35=2,V36=5,V37=2,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=4,V45=4,V46=4,V47=4,V48=4,V49=3,V50=0,V51=5,V52=5,V53=4,V54=5,V55=0),
    "gml":         dict(V01=5,V02=4,V03=4,V04=4,V05=3,V06=3,V07=5,V08=3,V09=1,V10=4,V11=4,V12=3,V13=0,V14=0,V15=0,V16=2,V17=3,V18=3,V19=0,V20=0,V21=0,V22=4,V23=0,V24=2,V25=0,V26=5,V27=4,V28=3,V29=1,V30=5,V31=5,V32=2,V33=4,V34=3,V35=3,V36=5,V37=2,V38=5,V39=5,V40=2,V41=4,V42=4,V43=3,V44=5,R45=0,V45=4,V46=4,V47=3,V48=1,V49=2,V50=0,V51=5,V52=4,V53=2,V54=3,V55=0),
    "gml_xsd":     dict(V01=5,V02=4,V03=4,V04=5,V05=4,V06=4,V07=5,V08=2,V09=0,V10=4,V11=5,V12=3,V13=0,V14=0,V15=0,V16=2,V17=3,V18=2,V19=0,V20=0,V21=0,V22=3,V23=0,V24=1,V25=0,V26=5,V27=3,V28=2,V29=0,V30=5,V31=5,V32=1,V33=3,V34=3,V35=3,V36=4,V37=2,V38=4,V39=5,V40=2,V41=3,V42=3,V43=2,V44=2,V45=1,V46=3,V47=3,V48=0,V49=2,V50=0,V51=5,V52=3,V53=2,V54=2,V55=0),
    "kml":         dict(V01=4,V02=2,V03=4,V04=2,V05=0,V06=3,V07=1,V08=0,V09=4,V10=3,V11=1,V12=1,V13=0,V14=1,V15=0,V16=1,V17=4,V18=3,V19=0,V20=0,V21=0,V22=4,V23=0,V24=1,V25=0,V26=5,V27=5,V28=4,V29=3,V30=4,V31=4,V32=2,V33=3,V34=3,V35=2,V36=4,V37=3,V38=5,V39=5,V40=4,V41=3,V42=4,V43=4,V44=3,V45=4,V46=4,V47=3,V48=1,V49=2,V50=0,V51=5,V52=3,V53=2,V54=4,V55=2),
    "gps_xml":     dict(V01=2,V02=2,V03=4,V04=2,V05=0,V06=3,V07=1,V08=0,V09=0,V10=2,V11=2,V12=1,V13=0,V14=0,V15=0,V16=1,V17=5,V18=4,V19=0,V20=0,V21=0,V22=4,V23=0,V24=2,V25=0,V26=4,V27=4,V28=4,V29=2,V30=4,V31=5,V32=2,V33=2,V34=3,V35=3,V36=3,V37=3,V38=5,V39=5,V40=4,V41=4,V42=5,V43=5,V44=3,V45=4,V46=4,V47=4,V48=2,V49=2,V50=0,V51=5,V52=4,V53=3,V54=4,V55=0),
    "osm":         dict(V01=4,V02=0,V03=4,V04=3,V05=0,V06=3,V07=1,V08=0,V09=0,V10=3,V11=1,V12=4,V13=4,V14=2,V15=0,V16=5,V17=5,V18=2,V19=0,V20=0,V21=0,V22=4,V23=1,V24=3,V25=0,V26=4,V27=4,V28=4,V29=1,V30=5,V31=5,V32=1,V33=3,V34=3,V35=3,V36=5,V37=5,V38=5,V39=5,V40=4,V41=5,V42=5,V43=4,V44=4,V45=2,V46=4,V47=4,V48=3,V49=3,V50=0,V51=5,V52=4,V53=5,V54=5,V55=0),
    "oapif":       dict(V01=5,V02=3,V03=4,V04=4,V05=1,V06=3,V07=4,V08=2,V09=0,V10=4,V11=3,V12=2,V13=1,V14=0,V15=1,V16=4,V17=4,V18=3,V19=3,V20=3,V21=4,V22=0,V23=4,V24=3,V25=2,V26=5,V27=4,V28=4,V29=5,V30=5,V31=5,V32=3,V33=3,V34=4,V35=4,V36=4,V37=3,V38=5,V39=5,V40=4,V41=5,V42=5,V43=4,V44=0,V45=0,V46=3,V47=4,V48=4,V49=3,V50=0,V51=5,V52=0,V53=5,V54=4,V55=0),
    "ogc_xml_api": dict(V01=5,V02=3,V03=4,V04=3,V05=1,V06=3,V07=5,V08=1,V09=0,V10=3,V11=3,V12=2,V13=0,V14=0,V15=0,V16=2,V17=4,V18=2,V19=2,V20=2,V21=1,V22=0,V23=3,V24=1,V25=1,V26=5,V27=4,V28=3,V29=2,V30=5,V31=5,V32=1,V33=2,V34=2,V35=2,V36=4,V37=2,V38=5,V39=5,V40=3,V41=4,V42=4,V43=3,V44=0,V45=0,V46=3,V47=3,V48=1,V49=2,V50=0,V51=5,V52=0,V53=2,V54=2,V55=0),
    "adbc":        dict(V01=4,V02=2,V03=4,V04=5,V05=3,V06=3,V07=4,V08=2,V09=0,V10=3,V11=4,V12=2,V13=5,V14=4,V15=5,V16=5,V17=4,V18=0,V19=3,V20=3,V21=3,V22=0,V23=5,V24=5,V25=3,V26=4,V27=2,V28=4,V29=1,V30=4,V31=4,V32=1,V33=3,V34=4,V35=4,V36=4,V37=3,V38=3,V39=5,V40=2,V41=4,V42=3,V43=1,V44=0,V45=0,V46=3,V47=4,V48=3,V49=3,V50=2,V51=5,V52=0,V53=5,V54=3,V55=0),
    "tiledb_v":    dict(V01=5,V02=3,V03=4,V04=4,V05=2,V06=1,V07=5,V08=3,V09=0,V10=3,V11=4,V12=2,V13=4,V14=5,V15=5,V16=5,V17=4,V18=0,V19=4,V20=4,V21=5,V22=1,V23=4,V24=4,V25=4,V26=3,V27=2,V28=4,V29=1,V30=3,V31=4,V32=3,V33=3,V34=4,V35=4,V36=4,V37=3,V38=2,V39=5,V40=1,V41=4,V42=3,V43=1,V44=0,V45=0,V46=3,V47=4,V48=3,V49=4,V50=4,V51=5,V52=3,V53=4,V54=3,V55=5),
    "netcdf_v":    dict(V01=3,V02=3,V03=4,V04=4,V05=2,V06=3,V07=4,V08=2,V09=0,V10=4,V11=3,V12=2,V13=3,V14=3,V15=3,V16=4,V17=4,V18=1,V19=0,V20=3,V21=2,V22=4,V23=2,V24=2,V25=2,V26=5,V27=2,V28=4,V29=0,V30=4,V31=5,V32=3,V33=3,V34=3,V35=3,V36=4,V37=4,V38=4,V39=5,V40=2,V41=5,V42=4,V43=2,V44=3,V45=2,V46=4,V47=4,V48=2,V49=3,V50=4,V51=5,V52=4,V53=3,V54=4,V55=5),
    "vrt_v":       dict(V01=5,V02=4,V03=4,V04=4,V05=2,V06=4,V07=5,V08=3,V09=2,V10=3,V11=3,V12=2,V13=0,V14=0,V15=1,V16=4,V17=2,V18=4,V19=2,V20=2,V21=2,V22=5,V23=3,V24=3,V25=0,V26=3,V27=4,V28=3,V29=0,V30=3,V31=5,V32=1,V33=3,V34=4,V35=4,V36=5,V37=3,V38=5,V39=5,V40=4,V41=5,V42=5,V43=4,V44=4,V45=2,V46=3,V47=4,V48=1,V49=2,V50=0,V51=5,V52=2,V53=4,V54=3,V55=3),
    "mem_v":       dict(V01=5,V02=4,V03=4,V04=5,V05=2,V06=4,V07=5,V08=4,V09=3,V10=3,V11=4,V12=2,V13=3,V14=0,V15=2,V16=2,V17=5,V18=0,V19=1,V20=5,V21=0,V22=0,V23=3,V24=4,V25=2,V26=3,V27=3,V28=4,V29=0,V30=2,V31=5,V32=5,V33=2,V34=4,V35=4,V36=3,V37=2,V38=5,V39=5,V40=5,V41=5,V42=5,V43=5,V44=3,V45=1,V46=4,V47=4,V48=4,V49=3,V50=0,V51=5,V52=0,V53=4,V54=2,V55=4),
    "db_other":    dict(V01=4,V02=3,V03=4,V04=4,V05=4,V06=4,V07=4,V08=1,V09=0,V10=3,V11=4,V12=3,V13=3,V14=2,V15=3,V16=5,V17=0,V18=0,V19=4,V20=3,V21=0,V22=0,V23=5,V24=2,V25=5,V26=2,V27=3,V28=3,V29=0,V30=3,V31=1,V32=4,V33=3,V34=3,V35=3,V36=3,V37=3,V38=2,V39=1,V40=1,V41=2,V42=2,V43=1,V44=0,V45=0,V46=3,V47=3,V48=1,V49=3,V50=4,V51=2,V52=1,V53=2,V54=2,V55=0),
    "cad_prop":    dict(V01=4,V02=4,V03=4,V04=3,V05=1,V06=3,V07=3,V08=0,V09=5,V10=3,V11=2,V12=2,V13=3,V14=1,V15=0,V16=3,V17=5,V18=0,V19=1,V20=2,V21=0,V22=0,V23=1,V24=1,V25=0,V26=1,V27=4,V28=2,V29=0,V30=4,V31=0,V32=2,V33=2,V34=3,V35=2,V36=3,V37=4,V38=1,V39=0,V40=1,V41=3,V42=2,V43=1,V44=0,V45=0,V46=3,V47=2,V48=0,V49=2,V50=0,V51=2,V52=1,V53=2,V54=1,V55=0),
    "cad_open":    dict(V01=4,V02=3,V03=4,V04=2,V05=0,V06=2,V07=2,V08=0,V09=4,V10=2,V11=2,V12=1,V13=1,V14=0,V15=0,V16=2,V17=5,V18=2,V19=0,V20=1,V21=0,V22=4,V23=0,V24=2,V25=0,V26=2,V27=4,V28=3,V29=0,V30=4,V31=3,V32=2,V33=2,V34=3,V35=2,V36=4,V37=4,V38=5,V39=5,V40=5,V41=4,V42=5,V43=5,V44=0,V45=0,V46=3,V47=3,V48=2,V49=2,V50=0,V51=5,V52=2,V53=3,V54=3,V55=1),
    "spreadsheet": dict(V01=1,V02=0,V03=3,V04=3,V05=0,V06=3,V07=0,V08=0,V09=0,V10=1,V11=2,V12=0,V13=2,V14=1,V15=1,V16=1,V17=5,V18=1,V19=0,V20=1,V21=0,V22=4,V23=1,V24=2,V25=0,V26=4,V27=4,V28=4,V29=1,V30=3,V31=4,V32=3,V33=2,V34=3,V35=2,V36=3,V37=4,V38=4,V39=5,V40=4,V41=4,V42=4,V43=4,V44=0,V45=0,V46=3,V47=3,V48=2,V49=2,V50=0,V51=5,V52=2,V53=3,V54=3,V55=0),
    "domain_std":  dict(V01=4,V02=2,V03=4,V04=3,V05=2,V06=3,V07=3,V08=0,V09=1,V10=3,V11=3,V12=3,V13=2,V14=0,V15=0,V16=2,V17=3,V18=2,V19=0,V20=1,V21=0,V22=3,V23=1,V24=2,V25=0,V26=4,V27=3,V28=2,V29=0,V30=5,V31=5,V32=2,V33=2,V34=3,V35=3,V36=3,V37=3,V38=5,V39=5,V40=4,V41=4,V42=4,V43=4,V44=0,V45=0,V46=3,V47=3,V48=2,V49=2,V50=0,V51=5,V52=3,V53=3,V54=3,V55=0),
    "cloud_api":   dict(V01=4,V02=2,V03=4,V04=3,V05=1,V06=3,V07=3,V08=0,V09=0,V10=3,V11=3,V12=2,V13=1,V14=0,V15=2,V16=4,V17=4,V18=3,V19=3,V20=3,V21=3,V22=0,V23=3,V24=2,V25=3,V26=2,V27=2,V28=3,V29=3,V30=2,V31=2,V32=3,V33=3,V34=3,V35=3,V36=3,V37=2,V38=5,V39=5,V40=4,V41=4,V42=4,V43=4,V44=0,V45=0,V46=3,V47=3,V48=3,V49=3,V50=0,V51=5,V52=0,V53=3,V54=2,V55=1),
    "pdf_v":       dict(V01=4,V02=0,V03=2,V04=2,V05=0,V06=3,V07=4,V08=0,V09=5,V10=3,V11=1,V12=1,V13=2,V14=2,V15=0,V16=2,V17=5,V18=0,V19=0,V20=1,V21=1,V22=4,V23=0,V24=1,V25=0,V26=5,V27=4,V28=2,V29=3,V30=4,V31=4,V32=2,V33=4,V34=3,V35=3,V36=4,V37=4,V38=4,V39=3,V40=2,V41=4,V42=3,V43=2,V44=0,V45=0,V46=3,V47=3,V48=1,V49=2,V50=0,V51=5,V52=3,V53=3,V54=3,V55=4),
    "grass_v":     dict(V01=4,V02=3,V03=4,V04=3,V05=1,V06=3,V07=4,V08=0,V09=0,V10=2,V11=3,V12=5,V13=3,V14=0,V15=1,V16=3,V17=0,V18=0,V19=3,V20=3,V21=0,V22=0,V23=2,V24=2,V25=1,V26=4,V27=3,V28=2,V29=0,V30=3,V31=4,V32=1,V33=1,V34=3,V35=3,V36=3,V37=2,V38=2,V39=3,V40=1,V41=4,V42=3,V43=1,V44=0,V45=0,V46=3,V47=3,V48=2,V49=2,V50=0,V51=5,V52=2,V53=2,V54=3,V55=4),
    "legacy_vec":  dict(V01=3,V02=1,V03=3,V04=2,V05=0,V06=1,V07=2,V08=0,V09=1,V10=1,V11=2,V12=1,V13=2,V14=0,V15=0,V16=2,V17=2,V18=1,V19=0,V20=1,V21=0,V22=3,V23=0,V24=1,V25=0,V26=2,V27=2,V28=1,V29=0,V30=2,V31=4,V32=1,V33=1,V34=2,V35=2,V36=2,V37=2,V38=5,V39=5,V40=5,V41=3,V42=4,V43=5,V44=0,V45=0,V46=3,V47=3,V48=2,V49=2,V50=0,V51=5,V52=2,V53=1,V54=2,V55=0),
}

# Clean stray keys from dict definitions
for _tbl in (RASTER_BASE, VECTOR_BASE):
    for _k, _d in _tbl.items():
        prefix = "R" if _tbl is RASTER_BASE else "V"
        for _mk in list(_d.keys()):
            if not _mk.startswith(prefix):
                del _d[_mk]


def find_local(short_name: str, local_drivers: dict[str, Any]) -> dict[str, Any] | None:
    if short_name in local_drivers:
        return local_drivers[short_name]
    aliases = {
        "Memory": "MEM",
        "GMT": "OGR_GMT",
        "PDS": "OGR_PDS",
        "VRT": "VRT",
        "INTERLIS 1": "Interlis 1",
        "IDRISI": "Idrisi",
        "CARTO": "Carto",
        "PLScenes": "PLSCENES",
        "ZMAP": "ZMap",
        "AVCBIN": "AVCBin",
        "KMLSuperoverlay": "KMLSUPEROVERLAY",
        "AIRSAR": "AirSAR",
        "GRASSASCIIGrid": "GRASSASCIIGrid",
    }
    if short_name in aliases and aliases[short_name] in local_drivers:
        return local_drivers[aliases[short_name]]
    low = short_name.lower()
    for k, v in local_drivers.items():
        if k.lower() == low:
            return v
    return None


def opt_richness_score(n_opts: int) -> int:
    if n_opts == 0:
        return 0
    if n_opts <= 2:
        return 1
    if n_opts <= 5:
        return 2
    if n_opts <= 12:
        return 3
    if n_opts <= 24:
        return 4
    return 5


def doc_quality_score(doc_bytes: int, n_sections: int) -> int:
    if doc_bytes < 500:
        return 0
    if doc_bytes < 1500:
        return 1
    if doc_bytes < 3500:
        return 2
    if doc_bytes < 9000:
        return 3
    if doc_bytes < 25000:
        return 4
    return 5


def build_raster_driver(doc: dict[str, Any], local_drivers: dict[str, Any], deps_by_id: dict[str, Any], inv: dict[str, Any], findings: dict[str, Any]) -> dict[str, Any]:
    sn = doc["index_short_name"]
    loc = find_local(sn, local_drivers)
    arch = classify_raster_archetype(sn, loc, doc)
    scores = dict(RASTER_BASE[arch])

    # Specific raster tweaks so siblings in same archetype aren't identical
    tweaks: dict[str, dict[str, int]] = {
        "PNG": dict(R01=2, R04=5, R05=0, R13=2, R14=2, R15=3, R50=5, R52=5, R53=4, R47=5),
        "JPEG": dict(R01=1, R03=0, R04=0, R05=2, R13=2, R14=1, R15=4, R50=0, R52=3, R53=4),
        "WEBP": dict(R01=1, R03=3, R04=4, R05=4, R13=3, R14=1, R15=5, R16=0, R18=0, R50=0, R52=3, R53=4),
        "JPEGXL": dict(R01=4, R02=4, R03=4, R04=5, R05=5, R06=5, R13=4, R14=4, R15=5, R18=3, R29=2, R27=2, R52=4, R53=4),
        "AVIF": dict(R01=2, R03=3, R04=4, R05=4, R06=5, R13=4, R14=2, R15=5, R27=2, R29=5, R51=4, R53=4),
        "HEIF": dict(R01=2, R03=3, R04=3, R05=4, R06=5, R13=3, R15=5, R27=2, R29=2, R51=1, R39=3, R53=2),
        "GIF": dict(R01=1, R02=0, R04=2, R05=0, R06=2, R13=1, R15=2, R52=3, R53=1),
        "BMP": dict(R01=1, R02=1, R04=2, R05=0, R13=0, R14=0, R15=0, R52=3, R53=1),
        "EXR": dict(R01=4, R02=4, R04=5, R05=3, R06=4, R13=4, R14=4, R15=4, R27=1, R29=0, R52=3, R53=3),
        "PDS4": dict(R01=5, R02=5, R04=5, R10=5, R12=4, R52=5, R53=4, R55=3),
        "FITS": dict(R01=5, R02=4, R04=5, R10=5, R12=3, R30=5, R52=5, R53=4, R55=3),
        "BAG": dict(R01=3, R02=2, R03=4, R04=5, R09=4, R12=4, R30=5, R52=4, R53=4, R55=3),
        "S102": dict(R01=3, R02=2, R03=4, R04=5, R09=4, R12=4, R30=5, R52=4, R53=5, R55=0),
        "S104": dict(R01=3, R02=3, R03=4, R04=5, R09=4, R12=5, R30=5, R52=4, R53=5, R55=0),
        "S111": dict(R01=3, R02=3, R03=4, R04=5, R09=4, R12=5, R30=5, R52=4, R53=5, R55=0),
        "HFA": dict(R01=4, R02=4, R03=3, R04=4, R11=5, R13=1, R17=4, R18=3, R27=5, R52=3, R53=2),
        "ENVI": dict(R01=5, R02=5, R03=3, R04=5, R10=4, R13=0, R19=2, R27=4, R52=3, R53=3),
        "SAFE": dict(R01=2, R02=4, R03=3, R04=4, R10=5, R12=4, R13=2, R17=4, R30=5, R53=4),
        "SENTINEL2": dict(R01=2, R02=4, R03=3, R04=4, R10=5, R12=4, R13=2, R17=4, R30=5, R53=4),
        "SNAP_TIFF": dict(R01=5, R02=5, R03=4, R04=5, R07=5, R10=5, R13=4, R16=4, R17=4, R18=4, R53=3),
        "MEM": dict(R55=5, R52=0, R18=2),
        "GDALG": dict(R55=4, R52=2, R53=4, R21=5),
        "DERIVED": dict(R55=0, R52=0, R53=2),
        "SQLite": dict(R55=4, R53=2, R38=4),
        "OpenFileGDB": dict(R55=4, R32=2, R53=4),
        "PostGISRaster": dict(R55=4, R25=5, R53=3),
        "GeoRaster": dict(R39=0, R31=0, R38=1, R40=1, R41=3, R42=2, R43=1, R48=0, R51=2, R52=1, R53=2),
        "GRASS": dict(R55=4, R38=2, R39=3, R53=2),
        "PDF": dict(R55=4, R53=3, R39=3),
        "CAD": dict(R55=4, R32=1, R53=2),
        "SRTMHGT": dict(R01=2, R04=4, R07=2, R19=3, R26=3, R27=4, R30=4, R52=4, R53=2),
        "AAIGrid": dict(R01=3, R04=3, R07=1, R19=2, R26=3, R27=4, R52=4, R53=1),
        "XYZ": dict(R01=3, R04=3, R07=0, R19=3, R26=3, R27=4, R52=3, R53=1),
        "WMTS": dict(R20=5, R25=5, R29=5, R53=4),
        "WMS": dict(R20=3, R25=4, R29=4, R53=3),
        "WCS": dict(R20=3, R25=4, R29=2, R53=2),
        "OGCAPI": dict(R20=4, R25=5, R29=4, R53=5, R55=4),
        "NITF": dict(R01=4, R02=4, R03=3, R08=5, R10=5, R13=3, R30=5, R52=4, R53=3),
        "DTED": dict(R01=2, R02=0, R04=4, R07=3, R30=5, R52=4, R53=2),
        "RRASTER": dict(R01=4, R02=4, R04=4, R11=4, R19=2, R27=2, R28=3, R53=2),
        "PCIDSK": dict(R55=4, R53=2),
        "MiraMonRaster": dict(R55=3, R53=2),
        "E57": dict(R01=3, R02=2, R07=3, R26=4, R30=4, R53=3),
        "MSG": dict(R38=1, R39=1, R31=1, R53=1),
        "NGW": dict(R55=4, R25=5, R53=3),
    }
    if sn in tweaks:
        scores.update(tweaks[sn])

    # Wire live GDAL 3.13.2 runtime flags
    dep = dep_scores(RASTER_DEPS.get(sn, ["builtin"]), deps_by_id)
    scores["R39"] = dep["lic_score"]
    scores["R40"] = dep["minimalism_score"]
    scores["R41"] = dep["maint_score"]
    scores["R42"] = dep["portability_score"]
    scores["R43"] = dep["footprint_score"]
    if dep["source_inspection_prohibited"]:
        scores["R31"] = min(scores["R31"], 1 if sn in ("ECW", "JP2ECW") else 0 if dep["license_class"] == "proprietary_closed" else 3)

    if loc is not None:
        scores["R21"] = 5 if loc["dcap_virtualio"] and (loc["dcap_create"] or loc["dcap_createcopy"]) else (4 if loc["dcap_virtualio"] else 0)
        if loc["is_multidim"]:
            scores["R12"] = 5
        elif loc["dcap_subdatasets"]:
            scores["R12"] = max(scores["R12"], 3)
        if loc["dcap_coordinate_epoch"]:
            scores["R09"] = 5
        # R32 Write capability
        if loc["dcap_create"] and loc["dcap_createcopy"] and (loc["dcap_update"] or loc["is_multidim"]):
            scores["R32"] = 5
        elif loc["dcap_create"] and loc["dcap_createcopy"]:
            scores["R32"] = 4
        elif loc["dcap_createcopy"] or loc["dcap_create"]:
            scores["R32"] = 3
        elif sn in ("STACIT", "STACTA", "GTI", "WMS", "WMTS", "WCS", "OGCAPI", "SENTINEL2", "SAFE", "EEDAI", "PLMosaic", "DAAS"):
            scores["R32"] = 2
        else:
            scores["R32"] = 1
        n_opts = len(loc["creation_options"]) + len(loc["open_options"])
        scores["R33"] = max(scores["R33"], opt_richness_score(n_opts)) if sn in ("COG", "GTiff", "Zarr", "netCDF", "GPKG") else opt_richness_score(n_opts)
        # Keep built-in availability high if built in local GDAL 3.13.2
        if sn in ("TileDB", "KEA", "JP2Grok", "JP2KAK", "JPIPKAK", "ECW", "JP2ECW", "MrSID", "JP2MrSID", "GeoRaster", "GRASS", "EXR", "BASISU", "KTX2", "DDS", "GTA", "MSG"):
            pass
        elif "Built-in" in " ".join(doc.get("index_cells", [])):
            scores["R38"] = 5
        else:
            scores["R38"] = max(scores["R38"], 4)
        creation_opts = loc["creation_options"]
        open_opts = loc["open_options"]
        creation_datatypes = loc["creation_datatypes"]
        is_dual = bool(loc["is_raster"] and loc["is_vector"])
        if is_dual and sn not in ("JP2OpenJPEG", "JP2KAK"):
            scores["R55"] = max(scores["R55"], 4 if sn in ("GPKG", "MBTiles", "netCDF", "PDF", "MEM", "OpenFileGDB", "BAG", "PDS4", "PCIDSK", "GDALG", "CAD", "NGW", "VICAR", "FITS") else 2)
    else:
        creation_opts = doc.get("creation_opts_doc", [])
        open_opts = doc.get("open_opts_doc", [])
        creation_datatypes = ""
        is_dual = sn in ("TileDB", "GRASS", "JP2KAK")
        n_opts = len(creation_opts) + len(open_opts)
        scores["R33"] = max(1 if n_opts else 0, min(scores["R33"], opt_richness_score(n_opts) + 1))

    scores["R36"] = doc_quality_score(doc["doc_bytes"], len(doc["sections"]))
    if doc.get("doc_has_deprecated"):
        scores["R53"] = min(scores["R53"], 1)

    # Empirical gdal-autotest2 scores
    at = autotest_scores(RASTER_AUTOTEST_MAP.get(sn, []), inv, findings, "raster")
    scores["R44"] = at["depth_score"]
    scores["R45"] = at["fuzz_score"]
    scores["R46"] = at["clean_score"]
    if sn == "JP2KAK":
        scores["R47"] = 1  # documented x86_64 vs ARM64 checksum drift in jp2kak_test.py!
        scores["R35"] = 1  # infinite loop hazard + catch(...) leaks + -fexceptions

    # Ensure strictly 55 integer scores R01..R55
    scores = {f"R{i:02d}": clamp(scores.get(f"R{i:02d}", 2)) for i in range(1, 56)}

    recs = RASTER_OPTION_RECS.get(sn)
    if not recs:
        if creation_opts or open_opts:
            recs = {"General": f"Exposes {len(creation_opts)} creation option(s) and {len(open_opts)} open option(s) in GDAL 3.13; keep defaults for read/archive conversion unless targeting a specific legacy consumer, and prefer COG/GTiff/Zarr/netCDF for new output."}
        else:
            recs = {"General": "No driver-specific creation/open options exposed; use standard GDAL dataset options (-a_srs, -a_nodata) if ingesting, and convert to COG, Zarr, or netCDF-4 for modern storage."}

    return {
        "short_name": sn,
        "long_name": loc["long_name"] if loc else doc["index_long_name"],
        "track": "raster",
        "archetype": arch,
        "built_locally": loc is not None,
        "is_dual_mode": is_dual,
        "is_multidim": bool(loc and loc["is_multidim"]),
        "dcap_create": bool(loc and loc["dcap_create"]) if loc else ("Yes" in (doc["index_cells"][2:3] or [""])),
        "dcap_createcopy": bool(loc and loc["dcap_createcopy"]) if loc else ("Yes" in (doc["index_cells"][3:4] or [""])),
        "dcap_virtualio": bool(loc and loc["dcap_virtualio"]) if loc else doc["doc_mentions_vsi"],
        "creation_datatypes": creation_datatypes,
        "extensions": loc["extensions"] if loc else "",
        "doc_url": doc["url"],
        "build_req": (doc["index_cells"][5] if len(doc.get("index_cells", [])) > 5 else doc["build_section"][:120]),
        "dependencies": dep,
        "autotest2": at,
        "creation_options_count": len(creation_opts),
        "open_options_count": len(open_opts),
        "creation_options": creation_opts[:40],
        "open_options": open_opts[:25],
        "option_recommendations": recs,
        "scores": scores,
    }


def build_vector_driver(doc: dict[str, Any], local_drivers: dict[str, Any], deps_by_id: dict[str, Any], inv: dict[str, Any], findings: dict[str, Any]) -> dict[str, Any]:
    sn = doc["index_short_name"]
    loc = find_local(sn, local_drivers)
    arch = classify_vector_archetype(sn)
    scores = dict(VECTOR_BASE[arch])

    tweaks: dict[str, dict[str, int]] = {
        "S57": dict(V04=3, V06=3, V07=2, V09=3, V12=4, V30=5, V38=5, V52=4, V53=3),
        "GTFS": dict(V01=2, V04=2, V06=4, V07=1, V17=5, V18=4, V26=4, V27=4, V28=5, V29=4, V30=5, V52=4, V53=4),
        "XODR": dict(V01=3, V02=4, V04=3, V06=3, V07=4, V12=4, V26=4, V30=5, V38=2, V53=4),
        "PDS": dict(V01=1, V04=3, V07=3, V30=5, V52=4, V53=3),
        "DXF": dict(V01=4, V02=3, V09=5, V27=5, V30=5, V52=3, V53=3),
        "DGN": dict(V01=4, V02=3, V09=4, V27=3, V30=4, V52=2, V53=1),
        "CAD": dict(V01=4, V02=3, V09=4, V32=1, V55=4, V53=2),
        "XLSX": dict(V27=5, V28=5, V53=4, V52=2),
        "ODS": dict(V26=5, V27=4, V52=4, V53=3),
        "XLS": dict(V16=0, V26=1, V39=4, V41=3, V52=1, V53=0),
        "LIBKML": dict(V09=5, V14=2, V32=4, V41=2, V40=2, V44=3, V53=2),
        "KML": dict(V09=3, V14=0, V32=3, V41=4, V40=4, V44=4, V53=2),
        "MSSQLSpatial": dict(V25=5, V19=5, V23=5, V39=1, V31=1, V53=3),
        "MySQL": dict(V25=4, V19=4, V23=4, V39=3, V31=4, V53=2),
        "OCI": dict(V25=5, V19=5, V23=5, V39=0, V31=0, V53=2),
        "HANA": dict(V25=5, V19=5, V23=5, V39=0, V31=0, V53=2),
        "IDB": dict(V25=4, V19=4, V39=0, V31=0, V53=0),
        "MongoDBv3": dict(V25=4, V19=4, V23=3, V39=2, V31=2, V53=2),
        "NGW": dict(V55=4, V53=3),
        "Elasticsearch": dict(V25=4, V19=4, V23=4, V28=5, V29=4, V53=3),
        "ADBC BigQuery": dict(V16=5, V21=4, V23=5, V24=5, V31=2, V53=5),
        "INTERLIS 1": dict(V30=4, V26=4, V52=3),
        "SOSI": dict(V30=4, V26=4, V52=3),
        "MEM": dict(V55=5, V53=4),
        "Memory": dict(V55=5, V53=2),  # deprecated alias name for MEM
        "AIVector": dict(V26=1, V31=2, V53=3, V36=3),
    }
    if sn in tweaks:
        scores.update(tweaks[sn])

    dep = dep_scores(VECTOR_DEPS.get(sn, ["builtin"]), deps_by_id)
    scores["V39"] = dep["lic_score"]
    scores["V40"] = dep["minimalism_score"]
    scores["V41"] = dep["maint_score"]
    scores["V42"] = dep["portability_score"]
    scores["V43"] = dep["footprint_score"]
    if dep["source_inspection_prohibited"]:
        scores["V31"] = min(scores["V31"], 1 if sn in ("MongoDBv3",) else 0)

    if loc is not None:
        scores["V22"] = 5 if loc["dcap_virtualio"] and (loc["dcap_create"] or loc["dcap_update"]) else (4 if loc["dcap_virtualio"] else 0)
        if loc["dcap_coordinate_epoch"]:
            scores["V08"] = 5
        if loc["dcap_feature_styles"]:
            scores["V09"] = max(scores["V09"], 4)
        # V02 advanced geometries
        adv = int(loc["dcap_z_geometries"]) + int(loc["dcap_measured_geometries"]) + int(loc["dcap_curve_geometries"]) * 2
        if adv > 0:
            scores["V02"] = max(scores["V02"], min(5, adv + (1 if loc["dcap_curve_geometries"] else 0)))
        if loc["dcap_geom_precision"]:
            scores["V03"] = 5
        # V05 constraints
        c_pts = sum(int(loc[k]) for k in ("dcap_notnull_fields", "dcap_unique_fields", "dcap_default_fields", "dcap_field_domains"))
        if c_pts >= 4:
            scores["V05"] = max(scores["V05"], 4)
        elif c_pts >= 2:
            scores["V05"] = max(scores["V05"], 3)
        # V06 multi-layer/nonspatial/relationships
        m_pts = (3 if loc["dcap_multiple_vector_layers"] else 0) + (1 if loc["dcap_nonspatial"] else 0) + (1 if loc["dcap_relationships"] else 0)
        if m_pts > 0:
            scores["V06"] = max(scores["V06"], min(5, m_pts))
        # V19/V20 indexing flags
        if loc["dcap_fast_spatial_filter"]:
            scores["V19"] = max(scores["V19"], 3)
        f_pts = (2 if loc["dcap_fast_feature_count"] else 0) + (2 if loc["dcap_fast_get_extent"] else 0)
        if f_pts == 4:
            scores["V20"] = max(scores["V20"], 4)
        elif f_pts >= 2:
            scores["V20"] = max(scores["V20"], 2)
        if loc["dcap_arrow_stream"]:
            scores["V24"] = max(scores["V24"], 4)
        # V32 CRUD
        crud = (1 if loc["dcap_create"] else 0) + (1 if loc["dcap_update"] or loc["dcap_random_write"] else 0) + (1 if loc["dcap_create_field"] else 0) + (1 if loc["dcap_delete_field"] or loc["dcap_alter_field"] else 0) + (1 if loc["dcap_upsert"] or loc["dcap_rename_layer"] else 0)
        scores["V32"] = max(scores["V32"] if loc["dcap_create"] else 0, crud) if sn not in ("GeoJSON", "GeoJSONSeq", "CSV", "Parquet", "Arrow", "FlatGeobuf") else scores["V32"]
        c_opts = loc["creation_options"]
        l_opts = loc["layer_creation_options"]
        o_opts = loc["open_options"]
        n_opts = len(c_opts) + len(l_opts) + len(o_opts)
        scores["V33"] = opt_richness_score(n_opts)
        if "Built-in" in " ".join(doc.get("index_cells", [])):
            scores["V38"] = 5
        else:
            scores["V38"] = max(scores["V38"], 4)
        is_dual = bool(loc["is_raster"] and loc["is_vector"])
        if is_dual:
            scores["V55"] = max(scores["V55"], 4 if sn in ("GPKG", "MBTiles", "netCDF", "PDF", "MEM", "OpenFileGDB", "BAG", "PDS4", "PCIDSK", "GDALG", "CAD", "NGW", "VICAR", "FITS") else 2)
    else:
        c_opts = doc.get("creation_opts_doc", [])
        l_opts = []
        o_opts = doc.get("open_opts_doc", [])
        is_dual = sn in ("TileDB", "GRASS")
        n_opts = len(c_opts) + len(o_opts)
        scores["V33"] = max(1 if n_opts else 0, min(scores["V33"], opt_richness_score(n_opts) + 1))

    scores["V36"] = doc_quality_score(doc["doc_bytes"], len(doc["sections"]))
    if doc.get("doc_has_deprecated"):
        scores["V53"] = min(scores["V53"], 1)

    at = autotest_scores(VECTOR_AUTOTEST_MAP.get(sn, []), inv, findings, "vector")
    scores["V44"] = at["depth_score"]
    scores["V45"] = at["fuzz_score"]
    scores["V46"] = at["clean_score"]

    scores = {f"V{i:02d}": clamp(scores.get(f"V{i:02d}", 2)) for i in range(1, 56)}

    recs = VECTOR_OPTION_RECS.get(sn)
    if not recs:
        if c_opts or l_opts or o_opts:
            recs = {"General": f"Exposes {len(c_opts)} dataset creation, {len(l_opts)} layer creation, and {len(o_opts)} open option(s); prefer UTF-8, explicit CRS, and spatial indexing where supported. For new general-purpose datasets prefer GPKG, GeoParquet, FlatGeobuf, or PostGIS."}
        else:
            recs = {"General": "No driver-specific creation/open options exposed; use standard ogr2ogr -t_srs/-nln/-makevalid flags when ingesting and convert to GPKG, GeoParquet, or PostGIS for long-term use."}

    return {
        "short_name": sn,
        "long_name": loc["long_name"] if loc else doc["index_long_name"],
        "track": "vector",
        "archetype": arch,
        "built_locally": loc is not None,
        "is_dual_mode": is_dual,
        "dcap_create": bool(loc and loc["dcap_create"]) if loc else ("Yes" in (doc["index_cells"][2:3] or [""])),
        "dcap_transactions": bool(loc and loc["dcap_transactions"]) if loc else False,
        "dcap_multiple_layers": bool(loc and loc["dcap_multiple_vector_layers"]) if loc else False,
        "dcap_fast_spatial_filter": bool(loc and loc["dcap_fast_spatial_filter"]) if loc else False,
        "dcap_virtualio": bool(loc and loc["dcap_virtualio"]) if loc else doc["doc_mentions_vsi"],
        "creation_field_datatypes": loc["creation_field_datatypes"] if loc else "",
        "extensions": loc["extensions"] if loc else "",
        "doc_url": doc["url"],
        "build_req": (doc["index_cells"][4] if len(doc.get("index_cells", [])) > 4 else doc["build_section"][:120]),
        "dependencies": dep,
        "autotest2": at,
        "creation_options_count": len(c_opts),
        "layer_creation_options_count": len(l_opts),
        "open_options_count": len(o_opts),
        "creation_options": c_opts[:35],
        "layer_creation_options": l_opts[:35],
        "open_options": o_opts[:25],
        "option_recommendations": recs,
        "scores": scores,
    }


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    local_drivers = json.loads((SCRATCH / "local_gdal_drivers.json").read_text())
    docs = json.loads((SCRATCH / "gdal_docs" / "driver_docs_parsed.json").read_text())
    inv = json.loads((SCRATCH / "autotest2_inventory.json").read_text())
    findings = json.loads((SCRATCH / "autotest2_findings.json").read_text())
    deps_raw = json.loads((DATA_DIR / "dependencies.json").read_text())
    deps_by_id = {d["id"]: d for d in deps_raw["dependencies"]}

    raster_evals = [build_raster_driver(d, local_drivers, deps_by_id, inv, findings) for d in docs["raster"]]
    vector_evals = [build_vector_driver(d, local_drivers, deps_by_id, inv, findings) for d in docs["vector"]]

    (DATA_DIR / "raster_drivers.json").write_text(json.dumps(raster_evals, indent=2))
    (DATA_DIR / "vector_drivers.json").write_text(json.dumps(vector_evals, indent=2))

    # Persist autotest2 summary for chapters & charts
    at_summary = {
        "repo": "https://github.com/schwehr/gdal-autotest2",
        "excluded_paths": ["cpp/third_party/kakadu (strict no-source-inspection policy)"],
        "totals": {
            k: {
                "files": len(v),
                "lines": sum(x["lines"] for x in v.values()),
                "tests": sum(x["py_tests"] + x["cc_tests"] for x in v.values()),
                "asserts": sum(x["asserts"] for x in v.values()),
                "fuzzers": sum(1 for x in v.values() if x["is_fuzzer"]),
                "skips": sum(x["skips"] for x in v.values()),
            }
            for k, v in inv.items()
        },
        "jp2kak_evidence": {
            "python_file": "python/gdrivers/jp2kak_test.py",
            "python_stats": inv["python_gdrivers"].get("python/gdrivers/jp2kak_test.py", {}),
            "cpp_files": {k: v for k, v in sorted(inv["cpp_frmts"].items()) if "jp2kak" in k},
            "key_findings": [
                "Requires C++ exceptions (-fexceptions) because Kakadu APIs throw kdu_exception / JP2KAKException.",
                "USE_JPIP and JP2KAK_THREADS (>0) are compiled out in google3 builds.",
                "Upstream GDAL catch(...) blocks at jp2kakdataset.cpp:721 (malformed J2K_SUBFILE:) and jp2kakdataset.cpp:2534 (invalid creation parameter) leak poRawInput / oCodeStream, requiring absl::LeakCheckDisabler.",
                "FailingReadBand test notes an infinite while(true) loop risk on persistent source read failures inside JP2KAKCreateCopy_WriteTile.",
                "Create() is unimplemented (fails explicitly); only CreateCopy() is supported.",
                "GDT_Float64 is unsupported (fails in strict mode, warns in non-strict mode).",
                "x86_64 vs ARM64 lossy CreateCopy checksums diverge ([22001, 21421, 22090] vs [22021, 21823, 22165]).",
                "Signed 32-bit offset overflow caveat noted around neg_off = (-1 << 31).",
                "Dedicated fuzzer exists: cpp/frmts/jp2kak/jp2kakdataset_fuzzer.cc (49 lines).",
                "Reports BOTH DCAP_RASTER=YES and DCAP_VECTOR=YES (GMLJP2 vector/annotation boxes).",
            ],
        },
        "leak_and_bug_highlights": findings,
    }
    (DATA_DIR / "autotest2_summary.json").write_text(json.dumps(at_summary, indent=2))

    print(f"Built {len(raster_evals)} raster drivers, {len(vector_evals)} vector drivers")
    print(f"Raster source-prohibited: {sum(1 for d in raster_evals if d['dependencies']['source_inspection_prohibited'])}")
    print(f"Vector source-prohibited: {sum(1 for d in vector_evals if d['dependencies']['source_inspection_prohibited'])}")
    print(f"Raster built locally: {sum(1 for d in raster_evals if d['built_locally'])}")
    print(f"Vector built locally: {sum(1 for d in vector_evals if d['built_locally'])}")


if __name__ == "__main__":
    main()
