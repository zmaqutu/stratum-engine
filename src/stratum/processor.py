import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from .config import DEFAULT_PALETTE


@dataclass(frozen=True, slots=True)
class ProcessResult:
    output: str
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def _is_vsi(path: str) -> bool:
    return re.match(r"^/vsi[a-z0-9_]+/", path) is not None


def build_command(source: str, palette: Path, output: str) -> list[str]:
    return [
        "gdaldem", "color-relief", source, str(palette), output,
        "-of", "WEBP", "-alpha", "-co", "LOSSLESS=TRUE", "-q",
    ]


@dataclass(frozen=True, slots=True)
class Processor:
    palette: Path = DEFAULT_PALETTE
    timeout: int = 120

    def encode(
        self, source: str, output: str, *, unsigned_source: bool | None = None, source_region: str = ""
    ) -> ProcessResult:
        try:
            self._encode(source, output, unsigned_source, source_region)
        except subprocess.TimeoutExpired as exc:
            return ProcessResult(output, f"{exc.cmd[0]} timed out after {self.timeout}s")
        except subprocess.CalledProcessError as exc:
            details = (exc.stderr or exc.stdout or "").strip()
            return ProcessResult(output, f"{exc.cmd[0]} exited with {exc.returncode}: {details}")
        except (OSError, ValueError) as exc:
            return ProcessResult(output, str(exc))
        return ProcessResult(output)

    def _encode(self, source: str, output: str, unsigned_source: bool | None, source_region: str) -> None:
        palette = self.palette.absolute()
        if not palette.is_file():
            raise ValueError(f"palette file not found: {palette}")
        if self.timeout < 1:
            raise ValueError("GDAL timeout must be positive")

        source_vsi = _is_vsi(source)
        output_vsi = _is_vsi(output)
        source = source if source_vsi else str(Path(source).absolute())
        if output_vsi and not output.startswith("/vsis3/"):
            raise ValueError("virtual output paths must use /vsis3/bucket/key.webp")
        if not output.lower().endswith(".webp"):
            raise ValueError("output must end in .webp")

        destination = None if output_vsi else Path(output).absolute()
        staging_parent = None
        if destination is not None:
            if not source_vsi and Path(source).resolve() == destination.resolve():
                raise ValueError("input and output must be different files")
            staging_parent = destination.parent
            staging_parent.mkdir(parents=True, exist_ok=True)

        render_env = {**os.environ, "GDAL_PAM_ENABLED": "NO"}
        if source.startswith("/vsis3/"):
            render_env["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
            if unsigned_source is not None:
                render_env["AWS_NO_SIGN_REQUEST"] = "YES" if unsigned_source else "NO"
            if source_region:
                render_env["AWS_REGION"] = source_region
                render_env["AWS_DEFAULT_REGION"] = source_region

        with TemporaryDirectory(prefix=".stratum-", dir=staging_parent) as directory:
            staged = Path(directory) / "tile.webp"
            self._run(build_command(source, palette, str(staged)), render_env)
            if destination is not None:
                staged.replace(destination)
            else:
                self._run(
                    ["gdal", "vsi", "copy", str(staged), output],
                    {**os.environ, "AWS_NO_SIGN_REQUEST": "NO"},
                )

    def _run(self, command: list[str], env: dict[str, str]) -> None:
        subprocess.run(
            command, check=True, capture_output=True, text=True,
            errors="replace", timeout=self.timeout, env=env,
        )
