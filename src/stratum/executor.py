import logging
from collections.abc import Callable, Iterable
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from itertools import islice

from .config import MAX_BATCH_TILES, MAX_IN_FLIGHT, MAX_WORKERS
from .models import Tile
from .processor import ProcessResult

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class BatchResult:
    succeeded: int
    failed: int


def encode_batch(
    tiles: Iterable[Tile],
    process: Callable[[Tile], ProcessResult],
    *,
    workers: int,
    max_in_flight: int,
    limit: int,
) -> BatchResult:
    for name, value, ceiling in (
        ("workers", workers, MAX_WORKERS),
        ("max-in-flight", max_in_flight, MAX_IN_FLIGHT),
        ("limit", limit, MAX_BATCH_TILES),
    ):
        if not 1 <= value <= ceiling:
            raise ValueError(f"{name} must be between 1 and {ceiling}")

    remaining = islice(tiles, limit)
    succeeded = failed = 0
    with ThreadPoolExecutor(max_workers=workers) as executor:
        pending = {
            executor.submit(process, tile): tile for tile in islice(remaining, max_in_flight)
        }
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                tile = pending.pop(future)
                try:
                    error = future.result().error
                except Exception:
                    logger.exception("Unexpected error for %s", tile)
                    error = "worker failed"

                if error is None:
                    succeeded += 1
                else:
                    failed += 1
                    logger.error("%s: %s", tile, error)

                completed = succeeded + failed
                if completed % 25 == 0:
                    logger.info("Completed %d tiles (%d succeeded, %d failed)", completed, succeeded, failed)

            for tile in islice(remaining, len(done)):
                pending[executor.submit(process, tile)] = tile

    return BatchResult(succeeded, failed)
