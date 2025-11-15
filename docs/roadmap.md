# Research roadmap

These phases describe research directions and carry no delivery commitments.

| Phase | Engineering focus |
| --- | --- |
| 1 · Processing foundations | Validate single-tile colour relief, local tooling, source configuration, lazy XYZ math, bounded processing and map selection. |
| 2 · Geographic area processing | Convert bounds to tiles, estimate counts, check available coverage, process areas, design palettes and publish layers for viewing. |
| 3 · Job orchestration | Specify the API, asynchronous job lifecycle, persistent state, progress, cancellation and retry semantics. |
| 4 · Distributed processing | Partition work, evaluate AWS compute and scheduling, add resumable workloads, idempotency and failure recovery. |
| 5 · Performance engineering | Profile CPU, memory and S3 requests. Compare thread and process workers, native GDAL bindings and subprocesses, and measure adaptive concurrency and cost. |
| 6 · Additional terrain operations | Evaluate hillshade, slope, aspect, contours, classification, compositing, viewshed, hydrology and additional data sources. |
| 7 · Advanced spatial intelligence | Explore suitability analysis, spatial feature extraction, 3D terrain, elevation profiles, spatial analytics and geospatial machine learning. |
