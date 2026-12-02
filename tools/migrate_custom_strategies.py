"""Preview and stage a merge of legacy strategies/custom directories."""

import argparse
import hashlib
import json
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from lobster_quant.src.data.models import Strategy

PRESETS = Path(__file__).resolve().parents[1] / "lobster_quant" / "src" / "config" / "presets"
SAFE_ID = re.compile(r"[A-Za-z0-9_-]+\Z")


@dataclass(frozen=True)
class Candidate:
    path: Path
    raw: bytes
    strategy: Strategy

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.raw).hexdigest()


def _absolute_time(value: datetime | None, legacy_zone: timezone | None) -> datetime | None:
    if value is None or (value.tzinfo is None and legacy_zone is None):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=legacy_zone)
    return value.astimezone(timezone.utc)


def _pick(candidates: list[Candidate], legacy_zone: timezone | None) -> tuple[Candidate | None, str]:
    if len({item.strategy.model_dump_json() for item in candidates}) == 1:
        return candidates[0], "single record or equivalent copies"
    for field in ("updatedAt", "createdAt"):
        dated = [(_absolute_time(getattr(item.strategy, field), legacy_zone), item) for item in candidates]
        if field == "updatedAt" and any(item.strategy.updatedAt is not None and stamp is None for stamp, item in dated):
            return None, "update times are not comparable"
        if field == "updatedAt" and all(stamp is None for stamp, _ in dated):
            continue
        if field == "updatedAt":
            dated = [(stamp or _absolute_time(item.strategy.createdAt, legacy_zone), item) for stamp, item in dated]
        stamps = [stamp for stamp, _ in dated if stamp is not None]
        if len(stamps) != len(candidates):
            return None, "timestamps require review"
        newest = max(stamps)
        winners = [item for stamp, item in dated if stamp == newest]
        if len({item.strategy.model_dump_json() for item in winners}) == 1:
            return winners[0], f"latest comparable {field} (creation time for records without an update)"
        return None, "different records have the same latest timestamp"
    return None, "timestamps require review"


def preview(sources: list[Path], legacy_zone: timezone | None) -> tuple[dict, dict[str, bytes]]:
    groups: dict[str, list[Candidate]] = {}
    issues = []
    reserved = {path.stem.casefold() for path in PRESETS.glob("*.json")}
    for source in sorted(set(sources)):
        if not source.is_dir():
            raise ValueError(f"Source directory does not exist: {source}")
        for path in sorted(source.glob("*.json")):
            raw = None
            try:
                raw = path.read_bytes()
                strategy = Strategy.model_validate_json(raw.decode("utf-8-sig"))
                if path.stem != strategy.id or not SAFE_ID.fullmatch(strategy.id):
                    raise ValueError("strategy ID must match its filename and use letters, digits, underscores or hyphens")
                if strategy.isPreset or strategy.id.casefold() in reserved:
                    raise ValueError("record is a preset or conflicts with a bundled preset")
            except (OSError, ValueError) as error:
                issue = {"source": str(path), "error": str(error)}
                if raw is not None:
                    issue["sha256"] = hashlib.sha256(raw).hexdigest()
                issues.append(issue)
                continue
            groups.setdefault(strategy.id.casefold(), []).append(Candidate(path, raw, strategy))

    records, files = [], {}
    for candidates in groups.values():
        if len({item.strategy.id for item in candidates}) > 1:
            winner, reason = None, "case-only ID conflict"
        else:
            winner, reason = _pick(candidates, legacy_zone)
        records.append({
            "id": candidates[0].strategy.id,
            "sources": [{
                "path": str(item.path),
                "sha256": item.digest,
                "createdAt": item.strategy.createdAt.isoformat(),
                "updatedAt": item.strategy.updatedAt.isoformat() if item.strategy.updatedAt else None,
            } for item in candidates],
            "winner": str(winner.path) if winner else None,
            "reason": reason,
        })
        if winner:
            files[f"{winner.strategy.id}.json"] = winner.raw
    return {"records": records, "issues": issues}, files


def stage(destination: Path, files: dict[str, bytes]) -> None:
    """Publish a complete new directory, or verify an identical existing one."""
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".strategy-migration-") as work:
        staged = Path(work) / "custom"
        staged.mkdir()
        for name, raw in files.items():
            (staged / name).write_bytes(raw)
        lock = destination.with_name(f".{destination.name}.migration.lock")
        with lock.open("x", encoding="utf-8"):
            pass
        try:
            if destination.exists():
                entries = list(destination.iterdir())
                if {path.name for path in entries} != set(files) or any(
                    path.is_symlink() or not path.is_file() or path.read_bytes() != files[path.name]
                    for path in entries
                ):
                    raise ValueError(f"Destination contains different data: {destination}")
            else:
                staged.rename(destination)
        finally:
            lock.unlink()


def _offset(text: str) -> timezone:
    match = re.fullmatch(r"([+-])(\d{2}):([0-5]\d)", text)
    if not match or int(match[2]) >= 24:
        raise argparse.ArgumentTypeError("expected a UTC offset such as +08:00")
    minutes = int(match[2]) * 60 + int(match[3])
    return timezone(timedelta(minutes=minutes if match[1] == "+" else -minutes))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, action="append", required=True, help="a legacy strategies/custom directory")
    parser.add_argument("--legacy-utc-offset", type=_offset, help="offset for naive times, only if known for every source")
    parser.add_argument("--stage", type=Path, help="new directory for the verified merge, default is read-only preview")
    args = parser.parse_args()
    sources = [source.resolve() for source in args.source]
    report, files = preview(sources, args.legacy_utc_offset)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    if report["issues"] or any(record["winner"] is None for record in report["records"]):
        parser.exit(2, "Resolve the reported issues on copies of the source before staging.\n")
    if args.stage:
        destination = args.stage.resolve()
        if any(destination == source or destination in source.parents or source in destination.parents for source in sources):
            parser.error("staging directory must be separate from all sources")
        stage(destination, files)


if __name__ == "__main__":
    main()
