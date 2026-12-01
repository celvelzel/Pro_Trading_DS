"""
Watchlist Store - JSON persistence for the tracked symbol list.

The store owns the on-disk watchlist contract: the file layout, the field
names and the upgrade applied to files written before groups existed.
"""

from pathlib import Path

from ..data.models import Watchlist
from .json_io import read_json, write_json


class WatchlistStore:
    """Manages watchlist persistence to a single JSON file."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

    def load(self) -> Watchlist:
        """Load the watchlist, returning an empty one when the file is unusable."""

        raw = read_json(self.file_path, default={})
        if not isinstance(raw, dict):
            return Watchlist()
        try:
            return Watchlist(**raw)
        except Exception:
            return Watchlist()

    def save(self, watchlist: Watchlist) -> None:
        """Write the watchlist to disk."""

        write_json(self.file_path, watchlist.model_dump())

    def add_default_group(self, watchlist: Watchlist) -> Watchlist:
        """Give a legacy file that only holds symbols a Default group.

        Files written before groups existed have symbols but no groups, so
        they are upgraded once and the upgraded content is written back.
        """

        watchlist.groups = {"Default": list(watchlist.symbols)}
        self.save(watchlist)
        return watchlist
