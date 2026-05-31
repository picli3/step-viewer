import hashlib
import sqlite3
from pathlib import Path
from typing import Optional
import shutil


class CacheManager:
    CACHE_DIR = Path.home() / ".local" / "share" / "stepviewer"
    DB_PATH = CACHE_DIR / "cache.db"
    THUMBNAILS_DIR = CACHE_DIR / "thumbnails"

    def __init__(self):
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self.THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS thumbnails (
                    file_path TEXT PRIMARY KEY,
                    file_hash TEXT NOT NULL,
                    mtime REAL NOT NULL,
                    thumbnail_path TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def _get_file_hash(self, path: Path) -> str:
        with open(path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()

    def _get_thumbnail_name(self, file_path: Path, file_hash: str) -> str:
        safe_name = hashlib.md5(str(file_path).encode()).hexdigest()
        return f"{safe_name}_{file_hash[:8]}.png"

    def get_cached_thumbnail(self, file_path: Path, mtime: float) -> Optional[Path]:
        with sqlite3.connect(self.DB_PATH) as conn:
            row = conn.execute(
                "SELECT thumbnail_path, file_hash, mtime FROM thumbnails WHERE file_path = ?",
                (str(file_path),)
            ).fetchone()

            if row:
                thumb_path, stored_hash, stored_mtime = row
                if stored_mtime == mtime:
                    thumb = Path(thumb_path)
                    if thumb.exists():
                        return thumb

        file_hash = self._get_file_hash(file_path)
        thumb_name = self._get_thumbnail_name(file_path, file_hash)
        thumb_path = self.THUMBNAILS_DIR / thumb_name

        with sqlite3.connect(self.DB_PATH) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO thumbnails (file_path, file_hash, mtime, thumbnail_path)
                   VALUES (?, ?, ?, ?)""",
                (str(file_path), file_hash, mtime, str(thumb_path))
            )
            conn.commit()

        return None

    def save_thumbnail(self, file_path: Path, thumbnail_data: bytes):
        file_hash = self._get_file_hash(file_path)
        mtime = file_path.stat().st_mtime
        thumb_name = self._get_thumbnail_name(file_path, file_hash)
        thumb_path = self.THUMBNAILS_DIR / thumb_name

        with open(thumb_path, 'wb') as f:
            f.write(thumbnail_data)

        with sqlite3.connect(self.DB_PATH) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO thumbnails (file_path, file_hash, mtime, thumbnail_path)
                   VALUES (?, ?, ?, ?)""",
                (str(file_path), file_hash, mtime, str(thumb_path))
            )
            conn.commit()

    def remove_from_cache(self, file_path: Path):
        with sqlite3.connect(self.DB_PATH) as conn:
            row = conn.execute(
                "SELECT thumbnail_path FROM thumbnails WHERE file_path = ?",
                (str(file_path),)
            ).fetchone()

            if row:
                thumb_path = Path(row[0])
                if thumb_path.exists():
                    thumb_path.unlink()

                conn.execute("DELETE FROM thumbnails WHERE file_path = ?", (str(file_path),))
                conn.commit()

    def invalidate_all(self):
        for thumb in self.THUMBNAILS_DIR.glob("*.png"):
            thumb.unlink()

        with sqlite3.connect(self.DB_PATH) as conn:
            conn.execute("DELETE FROM thumbnails")
            conn.commit()

    def move_to_trash(self, file_path: Path) -> bool:
        try:
            trash_dir = Path.home() / ".local" / "share" / "Trash" / "files"
            trash_dir.mkdir(parents=True, exist_ok=True)

            dest = trash_dir / file_path.name
            counter = 1
            while dest.exists():
                stem = file_path.stem
                suffix = file_path.suffix
                dest = trash_dir / f"{stem}_{counter}{suffix}"
                counter += 1

            shutil.move(str(file_path), str(dest))
            self.remove_from_cache(file_path)
            return True
        except Exception:
            return False
