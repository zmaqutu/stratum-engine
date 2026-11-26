FROM ghcr.io/osgeo/gdal:ubuntu-small-3.11.5 AS engine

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

FROM engine AS with-mby
COPY palettes/mby.cpt palettes/GPL-2.0.txt /opt/stratum/palettes/

FROM engine AS standard
