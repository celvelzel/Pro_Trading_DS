"""
Alert Store - JSON persistence for alert rules and triggered alert history.

This module is the single owner of the on-disk alert contract. The alerts
API routes, the background alert monitor and strategy history all read and
write through it, so the file layout and field names are defined here only.
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path

from .json_io import read_json, write_json


def _utc_now_iso() -> str:
    """Return the current UTC time in the naive ISO format used on disk."""

    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat()


class AlertStore:
    """Manages alert rule and triggered history persistence to JSON files."""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.alerts_dir = self.data_dir / "alerts"
        self.rules_file = self.alerts_dir / "rules.json"
        self.history_file = self.alerts_dir / "triggered_history.json"
        self.alerts_dir.mkdir(parents=True, exist_ok=True)

    # ========================================================================
    # Alert Rules CRUD
    # ========================================================================

    def list_rules(self) -> list[dict]:
        """List all alert rules."""

        return read_json(self.rules_file, default=[])

    def create_rule(self, rule_data: dict) -> dict:
        """Create a new alert rule."""

        rules = self.list_rules()
        rule = {
            "id": str(uuid.uuid4()),
            "symbol": rule_data["symbol"].upper(),
            "condition": rule_data["condition"],
            "threshold": rule_data["threshold"],
            "enabled": rule_data.get("enabled", True),
            "createdAt": _utc_now_iso(),
            "triggeredAt": None,
        }
        rules.append(rule)
        write_json(self.rules_file, rules)
        return rule

    def update_rule(self, rule_id: str, updates: dict) -> dict | None:
        """Update an existing alert rule, returning None when it is unknown."""

        rules = self.list_rules()
        for index, rule in enumerate(rules):
            if rule.get("id") != rule_id:
                continue
            if "symbol" in updates:
                rules[index]["symbol"] = updates["symbol"].upper()
            if "condition" in updates:
                rules[index]["condition"] = updates["condition"]
            if "threshold" in updates:
                rules[index]["threshold"] = updates["threshold"]
            if "enabled" in updates:
                rules[index]["enabled"] = updates["enabled"]
            write_json(self.rules_file, rules)
            return rules[index]
        return None

    def delete_rule(self, rule_id: str) -> bool:
        """Delete an alert rule, reporting whether it existed."""

        rules = self.list_rules()
        remaining = [rule for rule in rules if rule.get("id") != rule_id]
        if len(remaining) == len(rules):
            return False
        write_json(self.rules_file, remaining)
        return True

    # ========================================================================
    # Triggered Alerts History
    # ========================================================================

    def get_triggered_history(self, limit: int = 50) -> list[dict]:
        """Get triggered alert history, newest first."""

        history = read_json(self.history_file, default=[])
        history.sort(key=lambda entry: entry.get("triggeredAt", ""), reverse=True)
        return history[:limit]

    def add_triggered(self, triggered_data: dict) -> dict:
        """Record a triggered alert."""

        history = read_json(self.history_file, default=[])
        entry = {
            "id": str(uuid.uuid4()),
            "ruleId": triggered_data["ruleId"],
            "symbol": triggered_data["symbol"],
            "condition": triggered_data["condition"],
            "threshold": triggered_data["threshold"],
            "currentValue": triggered_data["currentValue"],
            "message": triggered_data["message"],
            "triggeredAt": _utc_now_iso(),
            "read": False,
        }
        history.append(entry)
        if len(history) > 200:
            history = history[-200:]
        write_json(self.history_file, history)
        return entry

    def mark_all_read(self) -> None:
        """Mark all triggered alerts as read."""

        history = read_json(self.history_file, default=[])
        for entry in history:
            entry["read"] = True
        write_json(self.history_file, history)

    def get_unread_count(self) -> int:
        """Get the count of unread triggered alerts."""

        history = read_json(self.history_file, default=[])
        return sum(1 for entry in history if not entry.get("read", False))
