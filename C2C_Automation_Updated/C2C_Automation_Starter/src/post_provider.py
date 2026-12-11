from abc import ABC, abstractmethod
from pathlib import Path
import csv
import json

class PostProvider(ABC):
    @abstractmethod
    def fetch_posts(self) -> list[dict]:
        """Return post records as dictionaries."""
        raise NotImplementedError

class LocalFilePostProvider(PostProvider):
    """Loads post records from a local JSON or CSV export for development/testing."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

    def fetch_posts(self) -> list[dict]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"Input file not found: {self.file_path}")

        suffix = self.file_path.suffix.lower()
        if suffix == ".json":
            with self.file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, list):
                raise ValueError("JSON input must contain a list of post objects.")
            return [item for item in data if isinstance(item, dict)]

        if suffix == ".csv":
            with self.file_path.open("r", encoding="utf-8-sig", newline="") as file:
                return list(csv.DictReader(file))

        raise ValueError("Unsupported file type. Please provide a .json or .csv file.")
