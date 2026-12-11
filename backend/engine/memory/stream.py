"""Minimal memory stream with episodic and reflection memories."""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal

_CJK_GENERIC_CHARS = frozenset(
    "我你他她它们的了呢吗啊吧呀和跟与在是有说问想先还别那这个只一不很"
    "怎什么样最近日昨前后自已己用戶用户记得"
)
_CJK_GENERIC_TERMS = frozenset(
    {
        "用户",
        "自己",
        "之前",
        "那个",
        "这个",
        "东西",
        "今天",
        "昨天",
        "最近",
        "怎么",
        "怎么样",
        "还记",
        "记得",
    }
)


@dataclass(frozen=True)
class MemoryItem:
    id: int
    owner_id: str
    subject_id: str
    kind: Literal["episodic", "reflection"]
    content: str
    importance: float
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class MemoryStream:
    def __init__(self, owner_id: str) -> None:
        self.owner_id = owner_id
        self._items: list[MemoryItem] = []
        self._next_id = 1

    def append_episodic(
        self,
        subject_id: str,
        content: str,
        importance: float,
        created_at: datetime | None = None,
    ) -> MemoryItem:
        return self._append(
            subject_id=subject_id,
            kind="episodic",
            content=content,
            importance=importance,
            created_at=created_at,
        )

    def append_reflection(
        self,
        subject_id: str,
        content: str,
        importance: float = 0.7,
        created_at: datetime | None = None,
    ) -> MemoryItem:
        return self._append(
            subject_id=subject_id,
            kind="reflection",
            content=content,
            importance=importance,
            created_at=created_at,
        )

    def reflect(
        self,
        subject_id: str,
        limit: int = 5,
        source_items: list[str] | None = None,
        importance: float = 0.7,
        created_at: datetime | None = None,
    ) -> MemoryItem | None:
        if source_items is None:
            recent_episodic = [
                item
                for item in self.list_recent(limit=limit, subject_id=subject_id)
                if item.kind == "episodic"
            ]
            source_items = [item.content for item in reversed(recent_episodic)]

        source_items = [content for content in source_items if content]
        if not source_items:
            return None

        content = "Reflection: " + " | ".join(source_items)
        return self.append_reflection(
            subject_id=subject_id,
            content=content,
            importance=importance,
            created_at=created_at,
        )

    def maybe_forget(
        self,
        item: MemoryItem,
        now: datetime | None = None,
    ) -> bool:
        now = now or datetime.now(timezone.utc)
        age_days = _age_days(item, now)
        if item.importance >= 0.7:
            return False
        return item.importance < 0.3 and age_days >= 14

    def _append(
        self,
        subject_id: str,
        kind: Literal["episodic", "reflection"],
        content: str,
        importance: float,
        created_at: datetime | None = None,
    ) -> MemoryItem:
        item = MemoryItem(
            id=self._next_id,
            owner_id=self.owner_id,
            subject_id=subject_id,
            kind=kind,
            content=content,
            importance=importance,
            created_at=created_at or datetime.now(timezone.utc),
        )
        self._items.append(item)
        self._next_id += 1
        return item

    def list_recent(
        self,
        limit: int = 10,
        subject_id: str | None = None,
    ) -> list[MemoryItem]:
        items = self._items
        if subject_id is not None:
            items = [item for item in items if item.subject_id == subject_id]
        return list(reversed(items))[:limit]

    def retrieve(
        self,
        query: str,
        subject_id: str | None = None,
        limit: int = 5,
        min_relevance: float = 0.0,
        now: datetime | None = None,
    ) -> list[MemoryItem]:
        items = self._items
        if subject_id is not None:
            items = [item for item in items if item.subject_id == subject_id]

        scored = []
        for item in items:
            if self.maybe_forget(item, now=now):
                continue
            relevance = _relevance_score(query, item.content)
            if relevance < min_relevance:
                continue
            scored.append((self._score(item, query, relevance), item.id, item))
        scored.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
        return [item for _, _, item in scored[:limit]]

    def _score(self, item: MemoryItem, query: str, relevance: float | None = None) -> float:
        relevance = _relevance_score(query, item.content) if relevance is None else relevance
        recency = item.id / max(self._next_id - 1, 1)
        return (relevance * 6.0) + item.importance + (recency * 0.1)


def _relevance_score(query: str, content: str) -> float:
    query_terms = _terms(query)
    if not query_terms:
        return 0.0

    normalized_content = content.lower()
    matches = sum(1 for term in query_terms if term in normalized_content)
    return matches / len(query_terms)


def _terms(text: str) -> list[str]:
    ascii_terms = re.findall(r"[A-Za-z0-9_]+", text.lower())
    cjk_terms = []
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        cjk_terms.extend(_cjk_anchor_terms(run))
    return _dedupe(ascii_terms + cjk_terms)


def _cjk_anchor_terms(run: str) -> list[str]:
    terms = []
    if len(run) == 1:
        return [] if run in _CJK_GENERIC_CHARS else [run]

    for size in (4, 3, 2):
        for index in range(0, len(run) - size + 1):
            term = run[index : index + size]
            if not _is_generic_cjk_term(term):
                terms.append(term)

    for char in run:
        if char not in _CJK_GENERIC_CHARS:
            terms.append(char)
    return terms


def _is_generic_cjk_term(term: str) -> bool:
    return term in _CJK_GENERIC_TERMS or all(char in _CJK_GENERIC_CHARS for char in term)


def _dedupe(terms: list[str]) -> list[str]:
    seen = set()
    deduped = []
    for term in terms:
        if term in seen:
            continue
        seen.add(term)
        deduped.append(term)
    return deduped


def _age_days(item: MemoryItem, now: datetime) -> float:
    created_at = item.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return max((now - created_at).total_seconds() / 86400, 0.0)
