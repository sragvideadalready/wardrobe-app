"""
BackupService -- backup and restore per architecture Section 6.12.

A backup is a single ZIP archive containing:
  - wardrobe.db (the SQLite database)
  - assets/images/original/   (all original clothing images)
  - assets/images/processed/  (all processed transparent PNGs)
  - assets/images/thumbnails/ (all thumbnails)

Restoring returns the application to exactly the state captured at backup
time: database and images together, never one without the other (6.12).

Weekly automatic backup scheduling mechanism (architecture decision left
to this milestone): a launch-time check. Last auto-backup timestamp is
stored in app_settings under key 'last_auto_backup_at'. If >= 7 days
have elapsed (or no backup exists), maybe_run_auto_backup() creates a
new backup silently in PROJECT_ROOT/backups/. Auto-backup failure never
crashes or blocks app launch.

No Qt in this class. Confirmations and dialogs are the caller's job.
"""

from __future__ import annotations

import sqlite3
import zipfile
from datetime import date, datetime
from pathlib import Path

from config.settings import (
    DATABASE_PATH,
    IMAGES_ORIGINAL_DIR,
    IMAGES_PROCESSED_DIR,
    IMAGES_THUMBNAILS_DIR,
    PROJECT_ROOT,
)

AUTO_BACKUP_DIR = PROJECT_ROOT / "backups"
AUTO_BACKUP_INTERVAL_DAYS = 7
LAST_AUTO_BACKUP_KEY = "last_auto_backup_at"

_DB_ZIP_PATH = "wardrobe.db"
_ORIGINAL_ZIP_PREFIX = "assets/images/original"
_PROCESSED_ZIP_PREFIX = "assets/images/processed"
_THUMBNAILS_ZIP_PREFIX = "assets/images/thumbnails"


class BackupService:
    """Creates and restores full ZIP backups of database + images."""

    def create_backup(self, output_path: "str | Path") -> Path:
        """
        Create a backup ZIP at output_path. Returns the path written.
        Raises on I/O failure. The caller must handle overwrite confirmation.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(str(output_path), "w", zipfile.ZIP_DEFLATED) as zf:
            if DATABASE_PATH.exists():
                zf.write(DATABASE_PATH, _DB_ZIP_PATH)

            for source_dir, zip_prefix in [
                (IMAGES_ORIGINAL_DIR, _ORIGINAL_ZIP_PREFIX),
                (IMAGES_PROCESSED_DIR, _PROCESSED_ZIP_PREFIX),
                (IMAGES_THUMBNAILS_DIR, _THUMBNAILS_ZIP_PREFIX),
            ]:
                if source_dir.exists():
                    for file_path in source_dir.iterdir():
                        if file_path.is_file() and file_path.name != ".gitkeep":
                            zf.write(file_path, f"{zip_prefix}/{file_path.name}")

        self._record_backup_timestamp()
        return output_path

    def restore_backup(self, backup_path: "str | Path") -> None:
        """
        Restore from a backup ZIP. Caller MUST show confirmation before
        calling — this is destructive (replaces existing database + images).
        Raises FileNotFoundError, ValueError (bad archive), or zipfile.BadZipFile.
        """
        backup_path = Path(backup_path)
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_path}")

        with zipfile.ZipFile(str(backup_path), "r") as zf:
            names = zf.namelist()
            if _DB_ZIP_PATH not in names:
                raise ValueError(
                    "This file does not appear to be a valid WardrobeOS backup "
                    "(wardrobe.db not found inside the archive)."
                )

            DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(_DB_ZIP_PATH) as src:
                DATABASE_PATH.write_bytes(src.read())

            for zip_prefix, dest_dir in [
                (_ORIGINAL_ZIP_PREFIX, IMAGES_ORIGINAL_DIR),
                (_PROCESSED_ZIP_PREFIX, IMAGES_PROCESSED_DIR),
                (_THUMBNAILS_ZIP_PREFIX, IMAGES_THUMBNAILS_DIR),
            ]:
                dest_dir.mkdir(parents=True, exist_ok=True)
                for name in names:
                    if name.startswith(f"{zip_prefix}/") and not name.endswith("/"):
                        dest = dest_dir / Path(name).name
                        with zf.open(name) as src:
                            dest.write_bytes(src.read())

    def maybe_run_auto_backup(self) -> bool:
        """
        Run an automatic backup if >= 7 days have elapsed since the last one.
        Called on app launch. Returns True if a backup was created.
        Silent on failure — never blocks app launch.
        """
        last_backup = self._get_last_backup_timestamp()
        if last_backup is not None:
            if (date.today() - last_backup).days < AUTO_BACKUP_INTERVAL_DAYS:
                return False
        try:
            AUTO_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            output_path = AUTO_BACKUP_DIR / f"wardrobe_auto_{timestamp}.zip"
            self.create_backup(output_path)
            return True
        except Exception:
            return False

    def _get_last_backup_timestamp(self) -> "date | None":
        if not DATABASE_PATH.exists():
            return None
        try:
            conn = sqlite3.connect(str(DATABASE_PATH))
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?;",
                (LAST_AUTO_BACKUP_KEY,),
            ).fetchone()
            conn.close()
            if row and row[0]:
                return datetime.fromisoformat(row[0]).date()
        except Exception:
            pass
        return None

    def _record_backup_timestamp(self) -> None:
        if not DATABASE_PATH.exists():
            return
        try:
            conn = sqlite3.connect(str(DATABASE_PATH))
            conn.execute(
                "INSERT INTO app_settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
                (LAST_AUTO_BACKUP_KEY, datetime.now().isoformat()),
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    def get_last_backup_display(self) -> str:
        """Human-readable string for when the last backup ran."""
        last = self._get_last_backup_timestamp()
        if last is None:
            return "No backup yet"
        return last.strftime("%B %d, %Y")
