from itertools import islice

import pytest

from stratum.config import Config
from stratum.models import Tile
from stratum.tiles import generate_tiles


@pytest.mark.parametrize("coordinates", [(-1, 0, 0), (31, 0, 0), (1, 2, 0), (2, 0, -1)])
def test_rejects_invalid_xyz(coordinates):
    with pytest.raises(ValueError):
        Tile(*coordinates)


def test_high_zoom_generation_consumes_only_requested_tiles():
    tiles = generate_tiles(30)
    assert iter(tiles) is tiles
    assert list(islice(tiles, 3)) == [Tile(30, 0, y) for y in range(3)]
    assert next(tiles) == Tile(30, 0, 3)


def test_configured_s3_paths(monkeypatch):
    monkeypatch.setenv("STRATUM_SOURCE_BUCKET", "example-input")
    monkeypatch.setenv("STRATUM_SOURCE_PREFIX", "/dem/")
    monkeypatch.delenv("STRATUM_SOURCE_ROOT", raising=False)
    monkeypatch.setenv("STRATUM_OUTPUT_BUCKET", "example-output")
    monkeypatch.setenv("STRATUM_OUTPUT_PREFIX", "/elevation/")
    config = Config.from_env()

    tile = Tile(2, 1, 3)
    assert config.source_path(tile) == "/vsis3/example-input/dem/2/1/3.tif"
    assert config.output_path(tile) == "/vsis3/example-output/elevation/2/1/3.webp"
