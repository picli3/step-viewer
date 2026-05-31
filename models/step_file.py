from dataclasses import dataclass
from pathlib import Path
from datetime import datetime


@dataclass
class StepFile:
    path: Path
    name: str
    size: int
    mtime: float
    thumbnail_path: Path | None = None

    @property
    def mtime_datetime(self) -> datetime:
        return datetime.fromtimestamp(self.mtime)

    @property
    def size_mb(self) -> float:
        return self.size / (1024 * 1024)

    @property
    def extension(self) -> str:
        return self.path.suffix.lower()

    def __hash__(self):
        return hash(str(self.path))
