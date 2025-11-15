import os
from dataclasses import dataclass
from pathlib import Path

from .models import Tile

PUBLIC_BUCKET = "elevation-tiles-prod"
DEFAULT_PALETTE = Path(__file__).with_name("elevation.txt")
MAX_BATCH_TILES = 1000
MAX_WORKERS = 32
MAX_IN_FLIGHT = 128


def _integer(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        raise ValueError(f"{name} must be an integer") from None


@dataclass(frozen=True, slots=True)
class Config:
    source_root: str
    output_root: str
    unsigned_source: bool
    source_region: str
    palette: Path
    timeout: int
    workers: int
    max_in_flight: int

    @classmethod
    def from_env(cls) -> "Config":
        source_bucket = os.environ.get("STRATUM_SOURCE_BUCKET", PUBLIC_BUCKET)
        source_prefix = os.environ.get("STRATUM_SOURCE_PREFIX", "v2/geotiff").strip("/")
        output_bucket = os.environ.get("STRATUM_OUTPUT_BUCKET", "")
        output_prefix = os.environ.get("STRATUM_OUTPUT_PREFIX", "elevation").strip("/")
        source_root = os.environ.get("STRATUM_SOURCE_ROOT") or (
            f"/vsis3/{source_bucket}/{source_prefix}".rstrip("/")
        )
        output_root = (
            f"/vsis3/{output_bucket}/{output_prefix}".rstrip("/")
            if output_bucket
            else str(Path(os.environ.get("STRATUM_OUTPUT_DIR", "tiles")) / output_prefix)
        )
        public_source = source_root.startswith(f"/vsis3/{PUBLIC_BUCKET}/")
        unsigned = os.environ.get(
            "STRATUM_SOURCE_UNSIGNED", "yes" if public_source else "no"
        ).lower()
        if unsigned not in {"yes", "no"}:
            raise ValueError("STRATUM_SOURCE_UNSIGNED must be yes or no")
        return cls(
            source_root=source_root,
            output_root=output_root,
            unsigned_source=unsigned == "yes",
            source_region=os.environ.get("STRATUM_SOURCE_REGION", "us-east-1" if public_source else ""),
            palette=Path(os.environ.get("STRATUM_PALETTE", str(DEFAULT_PALETTE))),
            timeout=_integer("STRATUM_GDAL_TIMEOUT", 120),
            workers=_integer("STRATUM_MAX_WORKERS", 4),
            max_in_flight=_integer("STRATUM_MAX_IN_FLIGHT", 16),
        )

    def source_path(self, tile: Tile) -> str:
        return tile.path(self.source_root, "tif")

    def output_path(self, tile: Tile) -> str:
        return tile.path(self.output_root, "webp")
