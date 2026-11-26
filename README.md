# Stratum Engine

Stratum is an early experimental geospatial processing and visualisation project. This repository contains the Python CLI, GDAL elevation renderer, and a CloudFormation template for future deployment. The independent `stratum-web` repository contains the map workspace.

## Local development

Use Python 3.12 or later and GDAL 3.11 with the GeoTIFF and WebP drivers. The CLI calls GDAL executables directly and has no Python runtime dependencies.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
stratum --help
gdalinfo --format WEBP
python -m pytest
```

The GDAL smoke test creates its own tiny GeoTIFF and runs when the GDAL utilities are on PATH.

```sh
stratum encode-local --input ./sample.tif --output ./output.webp
stratum encode-tile --z 10 --x 564 --y 614
stratum encode-zoom --zoom 7 --workers 4 --max-in-flight 16 --limit 10
```

`encode-tile` and `encode-zoom` default to anonymous reads from `/vsis3/elevation-tiles-prod/v2/geotiff/{z}/{x}/{y}.tif` in `us-east-1`. An anonymous HEAD request confirmed the sample key `v2/geotiff/10/564/614.tif`. Availability varies by tile. The default output is `tiles/elevation/{z}/{x}/{y}.webp`. The batch command requires a limit of 1–1,000 and starts at the northwest corner in x-major order. It reports individual failures, continues the sample, and returns a nonzero status if any tile fails.

Settings come from the process environment. To apply `.env.example` values, copy it to `.env` and load that file with your shell or use Docker’s `--env-file`. For a local XYZ tree, set `STRATUM_SOURCE_ROOT` to the directory containing `{z}/{x}/{y}.tif`. For another S3 source, set the bucket, prefix, source region, and signing mode as appropriate. Set `STRATUM_OUTPUT_BUCKET` only when publishing is intended and configure standard AWS authentication and `AWS_REGION` for the destination. For explicit `/vsis3/` input paths passed to `encode-local`, set GDAL’s `AWS_NO_SIGN_REQUEST=YES` and `AWS_REGION` if the source needs unsigned access. The separate upload subprocess always signs its requests.

The engine defaults to its bundled elevation palette. To use the optional `mby` palette from the repository root, pass `--palette` or set `STRATUM_PALETTE=./palettes/mby.cpt`.

```sh
stratum --palette ./palettes/mby.cpt encode-local --input ./sample.tif --output ./output.webp
```

## Docker

```sh
docker build -t stratum-engine .
mkdir -p output
docker run --rm \
  --mount "type=bind,src=$PWD/sample.tif,dst=/input/sample.tif,readonly" \
  --mount "type=bind,src=$PWD/output,dst=/data" \
  stratum-engine encode-local --input /input/sample.tif --output /data/sample.webp
```

The image uses Ubuntu 24.04 with Python 3.12 and OSGeo GDAL 3.11.5. A future EC2 worker could run the same image with an instance profile and access to instance metadata.

Build the optional `with-mby` target to include the palette and its license in the image.

```sh
docker build --target with-mby -t stratum-engine:mby .
docker run --rm \
  --mount "type=bind,src=$PWD/sample.tif,dst=/input/sample.tif,readonly" \
  --mount "type=bind,src=$PWD/output,dst=/data" \
  stratum-engine:mby --palette /opt/stratum/palettes/mby.cpt \
  encode-local --input /input/sample.tif --output /data/sample.webp
```

## Infrastructure

`infrastructure/template.yaml` defines the proposed `stratum-infrastructure` stack. It contains a private, retained S3 bucket, a read-only HTTPS CloudFront distribution using Origin Access Control, and an EC2 role and instance profile. The template provisions storage and delivery when deployed. Local validation is credential-free.

```sh
cfn-lint -t infrastructure/template.yaml
```

Processed objects would be served at `https://{CloudFrontDomainName}/elevation/{z}/{x}/{y}.webp`. Configure `CorsAllowedOrigins` for the browser origins you use and keep engine and infrastructure output prefixes aligned. See [architecture](docs/architecture.md) for the worker permissions and storage behaviour.

## Status and license

The renderer applies a bundled colour palette in metres to the first band of an already prepared DEM. It preserves raster dimensions and requires aligned Web Mercator inputs for XYZ layer use. Coverage discovery, area-to-tile conversion, job orchestration, and distributed processing are research directions in the [roadmap](docs/roadmap.md).

Stratum Engine is open source under the [MIT License](LICENSE). The optional `mby` palette by M. Burak Yikilmaz is [GPLv2](palettes/GPL-2.0.txt). The copy here expands the RGB fields for GDAL and retains the original colour stops. For the Project Dawn recording, exclude `palettes/` from the starter archive and render with the bundled palette. [Palette source](https://phillips.shef.ac.uk/pub/cpt-city/mby)

Third-party data and dependencies retain their own terms. Consult the [AWS Terrain Tiles registry](https://registry.opendata.aws/terrain-tiles/) and [dataset attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) before redistributing processed tiles.

The scaffolding and licensing commits use reconstructed author and committer timestamps of 10:00 and 10:03 SAST on 15 November 2025. The work took place later. Subsequent commits use their actual dates.
