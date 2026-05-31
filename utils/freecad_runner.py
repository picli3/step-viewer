from pathlib import Path


class FreeCADRunner:
    @staticmethod
    def open_in_freecad(file_path: Path) -> bool:
        from services.thumbnail_gen import FreeCADManager

        freecad = FreeCADManager()
        return freecad.open_file(file_path)
