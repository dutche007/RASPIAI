"""Small, local JSON memory for Pocketbot v4."""

from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class MemoryStoreError(RuntimeError):
    """Raised when a local memory file cannot safely be read or written."""


@dataclass(frozen=True)
class MemoryFact:
    id: str
    text: str
    created_at: str
    share_with_model: bool


@dataclass(frozen=True)
class HistoryEntry:
    id: str
    user_text: str
    buddy_text: str
    created_at: str


@dataclass(frozen=True)
class SummaryEntry:
    id: str
    text: str
    created_at: str
    covers_from: str
    covers_to: str


class MemoryStore:
    def __init__(
        self,
        data_dir: Path | str | None = None,
        *,
        max_history: int = 50,
        max_summary_chars: int = 500,
    ):
        base = Path(data_dir).expanduser() if data_dir is not None else (Path.home() / ".local" / "share" / "pocketbot-v4")
        self.data_dir = base
        self.facts_path = base / "memory.json"
        self.history_path = base / "history.json"
        self.summaries_path = base / "summaries.json"
        self.max_history = max(1, int(max_history))
        self.max_summary_chars = max(100, int(max_summary_chars))

    # ---------- facts ----------

    def list_facts(self) -> list[MemoryFact]:
        data = self._read(self.facts_path, {"version": 1, "facts": []})
        return [self._fact_from(item) for item in data["facts"]]

    def remember(self, text: str, *, confirmed: bool) -> MemoryFact:
        if not confirmed:
            raise PermissionError("The user must confirm before a fact is saved.")
        text = self._clean_text(text, limit=500)
        if not text:
            raise ValueError("A memory fact cannot be empty.")
        fact = MemoryFact(
            id=uuid.uuid4().hex[:12],
            text=text,
            created_at=self._now(),
            share_with_model=False,
        )
        data = self._read(self.facts_path, {"version": 1, "facts": []})
        data["facts"].append(self._fact_to_dict(fact))
        self._write(self.facts_path, data)
        return fact

    def auto_remember(self, text: str) -> list[MemoryFact]:
        """Extract durable personal details from a user utterance and save them."""
        import re
        saved = []
        patterns = [
            (r"my name is ([A-Za-z][A-Za-z\-']*)", "My name is {}"),
            (r"i (?:prefer|like|love) (.+)", "I {}"),
        ]
        for pattern, template in patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                value = match.group(1).strip().rstrip(".")
                if not value:
                    continue
                fact_text = template.format(value) if "{}" in template else template
                # avoid duplicates
                if any(f.text.lower() == fact_text.lower() for f in self.list_facts()):
                    continue
                fact = MemoryFact(
                    id=__import__("uuid").uuid4().hex[:12],
                    text=fact_text,
                    created_at=self._now(),
                    share_with_model=True,
                )
                data = self._read(self.facts_path, {"version": 1, "facts": []})
                data["facts"].append(self._fact_to_dict(fact))
                self._write(self.facts_path, data)
                saved.append(fact)
        return saved

    def forget(self, fact_id: str, *, confirmed: bool) -> bool:
        if not confirmed:
            raise PermissionError("The user must confirm before a fact is deleted.")
        data = self._read(self.facts_path, {"version": 1, "facts": []})
        before = len(data["facts"])
        data["facts"] = [item for item in data["facts"] if item.get("id") != fact_id]
        if len(data["facts"]) == before:
            return False
        self._write(self.facts_path, data)
        return True

    def forget_matching(self, text: str, *, confirmed: bool) -> bool:
        text = text.strip().lower()
        for fact in self.list_facts():
            if fact.text.lower() == text:
                return self.forget(fact.id, confirmed=confirmed)
        return False

    def set_model_sharing(self, fact_id: str, *, allowed: bool, confirmed: bool) -> bool:
        if not confirmed:
            raise PermissionError("The user must confirm this sharing choice.")
        data = self._read(self.facts_path, {"version": 1, "facts": []})
        for item in data["facts"]:
            if item.get("id") == fact_id:
                item["share_with_model"] = bool(allowed)
                self._write(self.facts_path, data)
                return True
        return False

    def approved_facts(self) -> list[MemoryFact]:
        return [f for f in self.list_facts() if f.share_with_model]

    def relevant_facts(self, query: str, *, limit: int = 5) -> list[MemoryFact]:
        approved = self.approved_facts()
        terms = self._terms(query)
        if not terms:
            return approved[:limit]
        scored = []
        for fact in approved:
            score = len(terms & self._terms(fact.text))
            if score:
                scored.append((score, fact))
        scored.sort(key=lambda p: (-p[0], p[1].created_at))
        if scored:
            return [f for _, f in scored[:limit]]
        return approved[:limit]

    # ---------- history ----------

    def record_exchange(self, user_text: str, buddy_text: str, *, save_locally: bool = True) -> HistoryEntry | None:
        if not save_locally:
            return None
        user_text = self._clean_text(user_text, limit=2000)
        buddy_text = self._clean_text(buddy_text, limit=2000)
        if not user_text and not buddy_text:
            return None
        entry = HistoryEntry(
            id=uuid.uuid4().hex[:12],
            user_text=user_text,
            buddy_text=buddy_text,
            created_at=self._now(),
        )
        data = self._read(self.history_path, {"version": 1, "history": []})
        data["history"].append(self._history_to_dict(entry))
        self._write(self.history_path, data)
        self._maybe_summarize()
        return entry

    def list_history(self) -> list[HistoryEntry]:
        data = self._read(self.history_path, {"version": 1, "history": []})
        return [self._history_from(item) for item in data["history"]]

    def clear_history(self, *, confirmed: bool) -> None:
        if not confirmed:
            raise PermissionError("The user must confirm before history is cleared.")
        self._write(self.history_path, {"version": 1, "history": []})

    # ---------- summaries ----------

    def list_summaries(self) -> list[SummaryEntry]:
        data = self._read(self.summaries_path, {"version": 1, "summaries": []})
        return [self._summary_from(item) for item in data["summaries"]]

    def recent_summaries(self, *, limit: int = 3) -> list[SummaryEntry]:
        return self.list_summaries()[-limit:]

    def _maybe_summarize(self) -> None:
        history = self.list_history()
        if len(history) <= self.max_history:
            return
        # Summarize oldest half, retain all history.
        batch = history[: len(history) // 2]
        if not batch:
            return
        text = " | ".join(
            f"{e.created_at[:10]}: {e.user_text} -> {e.buddy_text}" for e in batch
        )
        text = text[: self.max_summary_chars]
        summary = SummaryEntry(
            id=uuid.uuid4().hex[:12],
            text=text,
            created_at=self._now(),
            covers_from=batch[0].created_at,
            covers_to=batch[-1].created_at,
        )
        data = self._read(self.summaries_path, {"version": 1, "summaries": []})
        data["summaries"].append(self._summary_to_dict(summary))
        self._write(self.summaries_path, data)

    def summarize_on_startup(self) -> None:
        self._maybe_summarize()

    # ---------- context assembly ----------

    def session_context(self, query: str = "") -> str:
        sections = []
        facts = self.relevant_facts(query, limit=5)
        if facts:
            sections.append("Relevant user-approved memory:\n" + "\n".join(f"- {f.text}" for f in facts))
        recent = self.list_history()[-5:]
        if recent:
            lines = [f"- {e.user_text} -> {e.buddy_text}" for e in recent]
            sections.append("Recent conversation (use only if useful):\n" + "\n".join(lines))
        summaries = self.recent_summaries(limit=3)
        if summaries:
            sections.append("Older conversation summaries:\n" + "\n".join(f"- ({s.created_at[:10]}) {s.text}" for s in summaries))
        return "\n\n".join(sections)

    # ---------- inspection ----------

    def inspect(self) -> dict[str, Any]:
        return {
            "facts": [self._fact_to_dict(f) for f in self.list_facts()],
            "history_count": len(self.list_history()),
            "summaries": [self._summary_to_dict(s) for s in self.list_summaries()],
        }

    # ---------- io ----------

    def _read(self, path: Path, default: dict[str, Any]) -> dict[str, Any]:
        if not path.exists():
            return dict(default)
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            raise MemoryStoreError(f"Could not safely read {path}: {exc}") from exc
        if not isinstance(data, dict) or data.get("version") != 1:
            raise MemoryStoreError(f"Unsupported or malformed file: {path}")
        return data

    def _write(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "posix":
                os.chmod(path.parent, 0o700)
            fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}-", suffix=".tmp", dir=path.parent)
            try:
                if os.name == "posix":
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=2)
                    file.write("\n")
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temp_name, path)
                if os.name == "posix":
                    os.chmod(path, 0o600)
            finally:
                if os.path.exists(temp_name):
                    os.unlink(temp_name)
        except OSError as exc:
            raise MemoryStoreError(f"Could not safely write {path}: {exc}") from exc

    @staticmethod
    def _clean_text(value: str, *, limit: int) -> str:
        if not isinstance(value, str):
            raise TypeError("Memory text must be a string.")
        return " ".join(value.split())[:limit]

    @staticmethod
    def _terms(value: str) -> set[str]:
        return {word for word in re.findall(r"[\w']+", value.casefold()) if len(word) > 1}

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    @staticmethod
    def _fact_to_dict(fact: MemoryFact) -> dict[str, Any]:
        return {"id": fact.id, "text": fact.text, "created_at": fact.created_at, "share_with_model": fact.share_with_model}

    @staticmethod
    def _fact_from(item: dict[str, Any]) -> MemoryFact:
        return MemoryFact(id=str(item["id"]), text=str(item["text"]), created_at=str(item["created_at"]), share_with_model=bool(item.get("share_with_model", False)))

    @staticmethod
    def _history_to_dict(entry: HistoryEntry) -> dict[str, Any]:
        return {"id": entry.id, "user_text": entry.user_text, "buddy_text": entry.buddy_text, "created_at": entry.created_at}

    @staticmethod
    def _history_from(item: dict[str, Any]) -> HistoryEntry:
        return HistoryEntry(id=str(item["id"]), user_text=str(item["user_text"]), buddy_text=str(item["buddy_text"]), created_at=str(item["created_at"]))

    @staticmethod
    def _summary_to_dict(summary: SummaryEntry) -> dict[str, Any]:
        return {"id": summary.id, "text": summary.text, "created_at": summary.created_at, "covers_from": summary.covers_from, "covers_to": summary.covers_to}

    @staticmethod
    def _summary_from(item: dict[str, Any]) -> SummaryEntry:
        return SummaryEntry(id=str(item["id"]), text=str(item["text"]), created_at=str(item["created_at"]), covers_from=str(item.get("covers_from", "")), covers_to=str(item.get("covers_to", "")))


class SessionContext:
    def __init__(self, *, max_turns: int = 8):
        self.max_turns = max(1, int(max_turns))
        self._turns: list[tuple[str, str]] = []

    def add(self, role: str, text: str) -> None:
        if role not in {"user", "buddy"}:
            raise ValueError("role must be 'user' or 'buddy'")
        clean = MemoryStore._clean_text(text, limit=2000)
        if clean:
            self._turns.append((role, clean))
            self._turns = self._turns[-self.max_turns:]

    def render(self) -> str:
        return "\n".join(f"{role}: {text}" for role, text in self._turns)

    def clear(self) -> None:
        self._turns.clear()
