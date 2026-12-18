"""Safe JSON persistence for tracker collections."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)


class DataStoreError(Exception):
    """Raised when persistent tracker data cannot safely be read or written."""


class JsonStore:
    """Read and atomically write named JSON collections in a data directory."""

    FILES = {"users": "users.json", "projects": "projects.json", "tasks": "tasks.json"}

    def __init__(self, data_dir: str | Path) -> None:
        """Initialize storage and create the data directory when needed."""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def load(self, collection: str) -> list[dict[str, Any]]:
        """Load a collection; report missing files as empty and malformed files clearly."""
        path = self._path(collection)
        try:
            with path.open("r", encoding="utf-8") as file:
                payload = json.load(file)
        except FileNotFoundError:
            LOGGER.info("Data file %s does not exist yet; using an empty collection.", path)
            return []
        except json.JSONDecodeError as exc:
            LOGGER.error("Malformed JSON in %s: %s", path, exc)
            raise DataStoreError(f"{path} contains invalid JSON; fix or restore the file.") from exc
        except OSError as exc:
            raise DataStoreError(f"Unable to read {path}: {exc}") from exc
        if not isinstance(payload, list) or not all(isinstance(item, dict) for item in payload):
            raise DataStoreError(f"{path} must contain a JSON array of objects.")
        return payload

    def save(self, collection: str, records: list[dict[str, Any]]) -> None:
        """Atomically replace a collection file with JSON records."""
        path = self._path(collection)
        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.data_dir, delete=False
            ) as file:
                temporary_path = file.name
                json.dump(records, file, indent=2, ensure_ascii=False)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary_path, path)
        except OSError as exc:
            if temporary_path and os.path.exists(temporary_path):
                os.unlink(temporary_path)
            raise DataStoreError(f"Unable to write {path}: {exc}") from exc

    def _path(self, collection: str) -> Path:
        """Return the path for a known collection or reject an unknown one."""
        try:
            filename = self.FILES[collection]
        except KeyError as exc:
            raise ValueError(f"Unknown data collection: {collection}") from exc
        return self.data_dir / filename
