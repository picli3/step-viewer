from pathlib import Path
from models.step_file import StepFile


class StepScanner:
    EXTENSIONS = {'.step', '.stp', '.STEP', '.STP'}

    @classmethod
    def scan_directory(cls, directory: Path) -> list[StepFile]:
        if not directory.is_dir():
            return []

        step_files = []
        for item in directory.iterdir():
            if item.is_file() and item.suffix in cls.EXTENSIONS:
                stat = item.stat()
                step_files.append(StepFile(
                    path=item,
                    name=item.name,
                    size=stat.st_size,
                    mtime=stat.st_mtime
                ))

        return sorted(step_files, key=lambda f: f.name.lower())
