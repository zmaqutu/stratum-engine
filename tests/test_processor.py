import json
import shutil
import subprocess
from pathlib import Path

import pytest

from stratum.config import DEFAULT_PALETTE
from stratum.executor import BatchResult, encode_batch
from stratum.models import Tile
from stratum.processor import Processor, ProcessResult, build_command


def test_builds_gdal_command_with_literal_paths():
    assert build_command("input elevation.tif", DEFAULT_PALETTE, "result.webp") == [
        "gdaldem", "color-relief", "input elevation.tif", str(DEFAULT_PALETTE), "result.webp",
        "-of", "WEBP", "-alpha", "-co", "LOSSLESS=TRUE", "-q",
    ]


@pytest.mark.parametrize("failure", ["exit", "timeout"])
def test_gdal_failure_preserves_destination(monkeypatch, tmp_path, failure):
    output = tmp_path / "tile.webp"
    output.write_bytes(b"previous")

    def fail(command, **options):
        assert options["timeout"] == 5
        assert options["check"] and options["capture_output"]
        Path(command[4]).write_bytes(b"partial")
        if failure == "timeout":
            raise subprocess.TimeoutExpired(command, 5)
        raise subprocess.CalledProcessError(1, command, stderr="invalid raster")

    monkeypatch.setattr(subprocess, "run", fail)
    result = Processor(timeout=5).encode("input.tif", str(output))

    assert not result.ok
    assert ("timed out" if failure == "timeout" else "invalid raster") in result.error
    assert output.read_bytes() == b"previous"
    assert list(tmp_path.iterdir()) == [output]


def test_s3_publish_uses_separate_signed_copy(monkeypatch):
    calls = []

    def run(command, **options):
        calls.append((command, options["env"]["AWS_NO_SIGN_REQUEST"]))
        if command[0] == "gdaldem":
            assert options["env"]["AWS_REGION"] == "us-east-1"
            Path(command[4]).write_bytes(b"rendered")
        else:
            assert Path(command[3]).read_bytes() == b"rendered"

    monkeypatch.setattr(subprocess, "run", run)
    output = "/vsis3/example-output/elevation/0/0/0.webp"
    result = Processor().encode(
        "/vsis3/elevation-tiles-prod/v2/geotiff/0/0/0.tif", output,
        unsigned_source=True, source_region="us-east-1",
    )

    assert result.ok
    assert [auth for _, auth in calls] == ["YES", "NO"]
    assert calls[1][0] == ["gdal", "vsi", "copy", calls[0][0][4], output]


def test_batch_bounds_consumption_and_counts_failures():
    finished = []

    def tiles():
        yield Tile(2, 0, 0)
        assert len(finished) == 1
        yield Tile(2, 0, 1)
        pytest.fail("consumed more than the configured limit")

    def process(tile):
        finished.append(tile)
        return ProcessResult("tile.webp", "missing source" if tile.y else None)

    assert encode_batch(tiles(), process, workers=2, max_in_flight=1, limit=2) == BatchResult(1, 1)


@pytest.mark.skipif(
    any(shutil.which(tool) is None for tool in ("gdal_translate", "gdaldem", "gdalinfo", "gdallocationinfo")),
    reason="GDAL command-line tools are unavailable",
)
def test_synthetic_raster_to_webp(tmp_path):
    grid = tmp_path / "sample.asc"
    grid.write_text(
        "ncols 3\nnrows 2\nxllcorner 0\nyllcorner 0\ncellsize 1\n"
        "NODATA_value -9999\n-200 0 850\n2200 4700 -9999\n",
        encoding="ascii",
    )
    source = tmp_path / "sample.tif"
    output = tmp_path / "sample.webp"
    subprocess.run(["gdal_translate", "-q", "-of", "GTiff", str(grid), str(source)], check=True)

    assert Processor().encode(str(source), str(output)).ok
    info = subprocess.check_output(["gdalinfo", "-json", str(output)], text=True)
    raster = json.loads(info)
    assert raster["driverShortName"] == "WEBP"
    assert raster["size"] == [3, 2]
    assert [band["colorInterpretation"] for band in raster["bands"]] == ["Red", "Green", "Blue", "Alpha"]
    alpha = ["gdallocationinfo", "-valonly", "-b", "4", str(output)]
    assert subprocess.check_output([*alpha, "0", "0"], text=True).strip() == "255"
    assert subprocess.check_output([*alpha, "2", "1"], text=True).strip() == "0"
