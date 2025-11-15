from dataclasses import dataclass

MAX_ZOOM = 30


def validate_zoom(zoom: int) -> None:
    if type(zoom) is not int or not 0 <= zoom <= MAX_ZOOM:
        raise ValueError(f"zoom must be an integer between 0 and {MAX_ZOOM}")


@dataclass(frozen=True, slots=True)
class Tile:
    z: int
    x: int
    y: int

    def __post_init__(self) -> None:
        validate_zoom(self.z)
        dimension = 1 << self.z
        for name, value in (("x", self.x), ("y", self.y)):
            if type(value) is not int or not 0 <= value < dimension:
                raise ValueError(f"{name} must be an integer in [0, {dimension - 1}] at zoom {self.z}")

    def path(self, root: str, extension: str) -> str:
        return f"{root.rstrip('/')}/{self.z}/{self.x}/{self.y}.{extension}"
