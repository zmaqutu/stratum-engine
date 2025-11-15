FROM ghcr.io/osgeo/gdal:ubuntu-small-3.11.5

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-venv \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/stratum

ENV PATH="/opt/stratum/bin:${PATH}"
WORKDIR /opt/stratum-src
COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/
RUN pip install --no-cache-dir . \
    && command -v gdaldem \
    && gdalinfo --version \
    && gdalinfo --format WEBP \
    && gdal vsi copy --help \
    && stratum --help

WORKDIR /data
ENTRYPOINT ["stratum"]
