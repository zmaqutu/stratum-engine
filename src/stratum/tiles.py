from collections.abc import Iterator

from .models import Tile, validate_zoom


def generate_tiles(zoom: int) -> Iterator[Tile]:
    """Yield theoretical XYZ coordinates in x-major order."""
    validate_zoom(zoom)
    dimension = 1 << zoom
    for x in range(dimension):
        for y in range(dimension):
            yield Tile(zoom, x, y)
