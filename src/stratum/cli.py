import argparse
import logging
from pathlib import Path

from .config import MAX_BATCH_TILES, Config
from .executor import encode_batch
from .models import Tile
from .processor import ProcessResult, Processor
from .tiles import generate_tiles


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stratum", description="Encode elevation rasters with GDAL.")
    parser.add_argument(
        "--palette", type=Path, help="GDAL colour-relief palette file (.txt or RGB .cpt)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    local = commands.add_parser("encode-local", help="Encode an explicit input path")
    local.add_argument("--input", required=True, help="GeoTIFF file or GDAL VSI path")
    local.add_argument("--output", required=True, help="Local or /vsis3/ WebP path")

    single = commands.add_parser("encode-tile", help="Encode one XYZ tile")
    for axis in ("z", "x", "y"):
        single.add_argument(f"--{axis}", type=int, required=True)

    batch = commands.add_parser("encode-zoom", help="Encode a bounded sample at one zoom")
    batch.add_argument("--zoom", type=int, required=True)
    batch.add_argument("--workers", type=int)
    batch.add_argument("--max-in-flight", type=int)
    batch.add_argument("--limit", type=int, required=True, help=f"Maximum tiles (1–{MAX_BATCH_TILES})")
    return parser


def _report(result: ProcessResult) -> int:
    if result.error is not None:
        logging.error("%s: %s", result.output, result.error)
        return 1
    print(result.output)
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        config = Config.from_env()
        palette = args.palette or config.palette
        if not palette.is_file():
            raise ValueError(f"palette file not found: {palette}")
        if config.timeout < 1:
            raise ValueError("STRATUM_GDAL_TIMEOUT must be positive")
        processor = Processor(palette, config.timeout)
        if args.command == "encode-local":
            return _report(processor.encode(args.input, args.output))

        def process(tile: Tile) -> ProcessResult:
            return processor.encode(
                config.source_path(tile),
                config.output_path(tile),
                unsigned_source=config.unsigned_source,
                source_region=config.source_region,
            )

        if args.command == "encode-tile":
            return _report(process(Tile(args.z, args.x, args.y)))

        summary = encode_batch(
            generate_tiles(args.zoom),
            process,
            workers=config.workers if args.workers is None else args.workers,
            max_in_flight=config.max_in_flight if args.max_in_flight is None else args.max_in_flight,
            limit=args.limit,
        )
    except ValueError as exc:
        parser.error(str(exc))

    print(f"{summary.succeeded} succeeded, {summary.failed} failed")
    return int(summary.failed > 0)
