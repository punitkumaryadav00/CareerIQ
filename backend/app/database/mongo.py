"""MongoDB connection manager with Atlas SRV support and persistent local fallback.

In production, connects to MongoDB / MongoDB Atlas via PyMongo using MONGODB_URI.
In local offline development/testing (when ALLOW_LOCAL_MONGO_FALLBACK=true and no
external MongoDB server is reachable or pymongo is not yet installed), provides a
thread-safe persistent MongoDB-compatible document store backed by atomic JSON snapshots
so every feature, index constraint, query operator, and CRUD flow works reliably.
"""
from __future__ import annotations

import copy
import json
import logging
import re
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from app.core.config import get_settings
from app.database.indexes import ensure_indexes
from app.models.helpers import generate_object_id

logger = logging.getLogger(__name__)

try:
    from pymongo import MongoClient  # type: ignore
    from pymongo.errors import DuplicateKeyError as PyMongoDuplicateKeyError  # type: ignore

    HAS_PYMONGO = True
except ImportError:  # pragma: no cover
    MongoClient = None
    PyMongoDuplicateKeyError = Exception
    HAS_PYMONGO = False


class LocalDuplicateKeyError(Exception):
    """Raised when a unique index constraint is violated in local fallback mode."""


class _InsertOneResult:
    def __init__(self, inserted_id: Any) -> None:
        self.inserted_id = inserted_id


class _InsertManyResult:
    def __init__(self, inserted_ids: List[Any]) -> None:
        self.inserted_ids = inserted_ids


class _UpdateResult:
    def __init__(self, matched_count: int, modified_count: int, upserted_id: Any = None) -> None:
        self.matched_count = matched_count
        self.modified_count = modified_count
        self.upserted_id = upserted_id


class _DeleteResult:
    def __init__(self, deleted_count: int) -> None:
        self.deleted_count = deleted_count


def _get_nested(doc: Dict[str, Any], dotted_key: str) -> Any:
    current: Any = doc
    for part in dotted_key.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def _set_nested(doc: Dict[str, Any], dotted_key: str, value: Any) -> None:
    parts = dotted_key.split(".")
    current = doc
    for part in parts[:-1]:
        if part not in current or not isinstance(current[part], dict):
            current[part] = {}
        current = current[part]
    current[parts[-1]] = value


def _unset_nested(doc: Dict[str, Any], dotted_key: str) -> None:
    parts = dotted_key.split(".")
    current = doc
    for part in parts[:-1]:
        if not isinstance(current, dict) or part not in current:
            return
        current = current[part]
    if isinstance(current, dict):
        current.pop(parts[-1], None)


def _match_value(actual: Any, condition: Any) -> bool:
    if isinstance(condition, dict) and any(k.startswith("$") for k in condition):
        for op, expected in condition.items():
            if op == "$eq":
                if actual != expected:
                    return False
            elif op == "$ne":
                if actual == expected:
                    return False
            elif op == "$in":
                if isinstance(actual, list):
                    if not any(item in expected for item in actual):
                        return False
                elif actual not in expected:
                    return False
            elif op == "$nin":
                if isinstance(actual, list):
                    if any(item in expected for item in actual):
                        return False
                elif actual in expected:
                    return False
            elif op == "$gt":
                if actual is None or actual <= expected:
                    return False
            elif op == "$gte":
                if actual is None or actual < expected:
                    return False
            elif op == "$lt":
                if actual is None or actual >= expected:
                    return False
            elif op == "$lte":
                if actual is None or actual > expected:
                    return False
            elif op == "$exists":
                exists = actual is not None
                if bool(expected) != exists:
                    return False
            elif op == "$regex":
                flags = re.IGNORECASE if "i" in str(condition.get("$options", "")) else 0
                if isinstance(actual, list):
                    if not any(re.search(str(expected), str(x), flags) for x in actual):
                        return False
                elif actual is None or not re.search(str(expected), str(actual), flags):
                    return False
            elif op == "$options":
                continue
            elif op == "$all":
                if not isinstance(actual, list) or not all(item in actual for item in expected):
                    return False
        return True

    if isinstance(actual, list) and not isinstance(condition, list):
        return condition in actual
    return actual == condition


def _matches(doc: Dict[str, Any], query: Optional[Dict[str, Any]]) -> bool:
    if not query:
        return True
    for key, condition in query.items():
        if key == "$and":
            if not all(_matches(doc, sub) for sub in condition):
                return False
        elif key == "$or":
            if not any(_matches(doc, sub) for sub in condition):
                return False
        elif key == "$nor":
            if any(_matches(doc, sub) for sub in condition):
                return False
        else:
            actual = _get_nested(doc, key)
            if not _match_value(actual, condition):
                return False
    return True


def _apply_projection(doc: Dict[str, Any], projection: Optional[Dict[str, int]]) -> Dict[str, Any]:
    if not projection:
        return copy.deepcopy(doc)
    include_keys = [k for k, v in projection.items() if v and k != "_id"]
    exclude_keys = [k for k, v in projection.items() if not v]
    if include_keys:
        out: Dict[str, Any] = {}
        if projection.get("_id", 1) != 0 and "_id" in doc:
            out["_id"] = copy.deepcopy(doc["_id"])
        for k in include_keys:
            val = _get_nested(doc, k)
            if val is not None:
                _set_nested(out, k, copy.deepcopy(val))
        return out
    out = copy.deepcopy(doc)
    for k in exclude_keys:
        _unset_nested(out, k)
    return out


class LocalCursor:
    """PyMongo-compatible cursor supporting sort, skip, limit, and iteration."""

    def __init__(self, docs: List[Dict[str, Any]], projection: Optional[Dict[str, int]] = None) -> None:
        self._docs = docs
        self._projection = projection

    def sort(self, key_or_list: Any, direction: int = 1) -> "LocalCursor":
        if isinstance(key_or_list, str):
            specs = [(key_or_list, direction)]
        else:
            specs = list(key_or_list)
        for field, order in reversed(specs):
            reverse = order < 0
            self._docs.sort(
                key=lambda d: (
                    _get_nested(d, field) is not None,
                    str(_get_nested(d, field))
                    if not isinstance(_get_nested(d, field), (int, float, bool))
                    else _get_nested(d, field),
                ),
                reverse=reverse,
            )
        return self

    def skip(self, count: int) -> "LocalCursor":
        self._docs = self._docs[max(0, count) :]
        return self

    def limit(self, count: int) -> "LocalCursor":
        if count > 0:
            self._docs = self._docs[:count]
        return self

    def __iter__(self):
        for doc in self._docs:
            yield _apply_projection(doc, self._projection)

    def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        docs = self._docs[:length] if length else self._docs
        return [_apply_projection(d, self._projection) for d in docs]


class LocalCollection:
    """Thread-safe persistent MongoDB-compatible collection for local fallback mode."""

    def __init__(self, db: "LocalDatabase", name: str) -> None:
        self._db = db
        self.name = name

    def _rows(self) -> List[Dict[str, Any]]:
        return self._db._data.setdefault(self.name, [])

    def _unique_indexes(self) -> List[Tuple[str, ...]]:
        return self._db._unique_indexes.setdefault(self.name, [])

    def create_index(self, keys: Sequence[Tuple[str, int]], unique: bool = False, **kwargs: Any) -> str:
        with self._db._lock:
            field_tuple = tuple(k for k, _ in keys)
            if unique and field_tuple not in self._unique_indexes():
                self._unique_indexes().append(field_tuple)
            return kwargs.get("name") or "_".join(f"{k}_{d}" for k, d in keys)

    def _check_unique(self, doc: Dict[str, Any], exclude_id: Any = None) -> None:
        for fields in self._unique_indexes():
            key_vals = tuple(_get_nested(doc, f) for f in fields)
            if all(v is None for v in key_vals):
                continue
            for existing in self._rows():
                if exclude_id is not None and existing.get("_id") == exclude_id:
                    continue
                if tuple(_get_nested(existing, f) for f in fields) == key_vals:
                    raise LocalDuplicateKeyError(
                        f"Duplicate key on {self.name} for fields {fields}: {key_vals}"
                    )

    def insert_one(self, document: Dict[str, Any]) -> _InsertOneResult:
        with self._db._lock:
            doc = copy.deepcopy(document)
            doc.setdefault("_id", generate_object_id())
            doc["_id"] = str(doc["_id"])
            self._check_unique(doc)
            self._rows().append(doc)
            self._db._persist()
            return _InsertOneResult(doc["_id"])

    def insert_many(self, documents: Iterable[Dict[str, Any]]) -> _InsertManyResult:
        inserted_ids: List[Any] = []
        with self._db._lock:
            for raw in documents:
                doc = copy.deepcopy(raw)
                doc.setdefault("_id", generate_object_id())
                doc["_id"] = str(doc["_id"])
                self._check_unique(doc)
                self._rows().append(doc)
                inserted_ids.append(doc["_id"])
            self._db._persist()
        return _InsertManyResult(inserted_ids)

    def find_one(
        self, filter: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None
    ) -> Optional[Dict[str, Any]]:
        with self._db._lock:
            for doc in self._rows():
                if _matches(doc, filter):
                    return _apply_projection(doc, projection)
            return None

    def find(
        self, filter: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None
    ) -> LocalCursor:
        with self._db._lock:
            matched = [copy.deepcopy(doc) for doc in self._rows() if _matches(doc, filter)]
        return LocalCursor(matched, projection)

    def count_documents(self, filter: Optional[Dict[str, Any]] = None) -> int:
        with self._db._lock:
            return sum(1 for doc in self._rows() if _matches(doc, filter))

    def _apply_update(self, doc: Dict[str, Any], update: Dict[str, Any]) -> None:
        for op, fields in update.items():
            if op == "$set":
                for k, v in fields.items():
                    _set_nested(doc, k, copy.deepcopy(v))
            elif op == "$unset":
                for k in fields.keys():
                    _unset_nested(doc, k)
            elif op == "$inc":
                for k, delta in fields.items():
                    cur = _get_nested(doc, k) or 0
                    _set_nested(doc, k, cur + delta)
            elif op == "$push":
                for k, val in fields.items():
                    cur = _get_nested(doc, k)
                    if not isinstance(cur, list):
                        cur = []
                        _set_nested(doc, k, cur)
                    cur.append(copy.deepcopy(val))
            elif op == "$addToSet":
                for k, val in fields.items():
                    cur = _get_nested(doc, k)
                    if not isinstance(cur, list):
                        cur = []
                        _set_nested(doc, k, cur)
                    if val not in cur:
                        cur.append(copy.deepcopy(val))
            elif op == "$pull":
                for k, val in fields.items():
                    cur = _get_nested(doc, k)
                    if isinstance(cur, list):
                        _set_nested(doc, k, [item for item in cur if item != val])

    def update_one(
        self, filter: Dict[str, Any], update: Dict[str, Any], upsert: bool = False
    ) -> _UpdateResult:
        with self._db._lock:
            for doc in self._rows():
                if _matches(doc, filter):
                    candidate = copy.deepcopy(doc)
                    self._apply_update(candidate, update)
                    self._check_unique(candidate, exclude_id=doc["_id"])
                    doc.clear()
                    doc.update(candidate)
                    self._db._persist()
                    return _UpdateResult(1, 1)
            if upsert:
                new_doc = {k: copy.deepcopy(v) for k, v in filter.items() if not k.startswith("$")}
                new_doc.setdefault("_id", generate_object_id())
                new_doc["_id"] = str(new_doc["_id"])
                self._apply_update(new_doc, update)
                self._check_unique(new_doc)
                self._rows().append(new_doc)
                self._db._persist()
                return _UpdateResult(0, 0, upserted_id=new_doc["_id"])
            return _UpdateResult(0, 0)

    def update_many(self, filter: Dict[str, Any], update: Dict[str, Any]) -> _UpdateResult:
        matched = 0
        with self._db._lock:
            for doc in self._rows():
                if _matches(doc, filter):
                    self._apply_update(doc, update)
                    matched += 1
            if matched:
                self._db._persist()
        return _UpdateResult(matched, matched)

    def delete_one(self, filter: Dict[str, Any]) -> _DeleteResult:
        with self._db._lock:
            rows = self._rows()
            for idx, doc in enumerate(rows):
                if _matches(doc, filter):
                    rows.pop(idx)
                    self._db._persist()
                    return _DeleteResult(1)
            return _DeleteResult(0)

    def delete_many(self, filter: Dict[str, Any]) -> _DeleteResult:
        with self._db._lock:
            rows = self._rows()
            remaining = [d for d in rows if not _matches(d, filter)]
            deleted = len(rows) - len(remaining)
            if deleted:
                self._db._data[self.name] = remaining
                self._db._persist()
            return _DeleteResult(deleted)

    def distinct(self, key: str, filter: Optional[Dict[str, Any]] = None) -> List[Any]:
        seen: List[Any] = []
        with self._db._lock:
            for doc in self._rows():
                if _matches(doc, filter):
                    val = _get_nested(doc, key)
                    if isinstance(val, list):
                        for item in val:
                            if item not in seen:
                                seen.append(item)
                    elif val is not None and val not in seen:
                        seen.append(val)
        return seen

    def aggregate(self, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        with self._db._lock:
            docs = [copy.deepcopy(d) for d in self._rows()]
        for stage in pipeline:
            if "$match" in stage:
                docs = [d for d in docs if _matches(d, stage["$match"])]
            elif "$group" in stage:
                spec = stage["$group"]
                group_key = spec.get("_id")
                buckets: Dict[Any, List[Dict[str, Any]]] = {}
                for d in docs:
                    k = _get_nested(d, group_key[1:]) if isinstance(group_key, str) and group_key.startswith("$") else group_key
                    buckets.setdefault(k, []).append(d)
                grouped: List[Dict[str, Any]] = []
                for k, items in buckets.items():
                    row: Dict[str, Any] = {"_id": k}
                    for field, expr in spec.items():
                        if field == "_id":
                            continue
                        if "$sum" in expr:
                            val = expr["$sum"]
                            if val == 1:
                                row[field] = len(items)
                            elif isinstance(val, str) and val.startswith("$"):
                                row[field] = sum(_get_nested(x, val[1:]) or 0 for x in items)
                        elif "$avg" in expr and isinstance(expr["$avg"], str):
                            nums = [
                                _get_nested(x, expr["$avg"][1:])
                                for x in items
                                if isinstance(_get_nested(x, expr["$avg"][1:]), (int, float))
                            ]
                            row[field] = round(sum(nums) / len(nums), 2) if nums else 0
                    grouped.append(row)
                docs = grouped
            elif "$sort" in stage:
                for field, order in reversed(list(stage["$sort"].items())):
                    docs.sort(key=lambda d: _get_nested(d, field) or 0, reverse=order < 0)
            elif "$limit" in stage:
                docs = docs[: int(stage["$limit"])]
        return docs


class LocalDatabase:
    """Persistent JSON-backed MongoDB-compatible database for local dev/testing."""

    def __init__(self, store_path: Optional[str] = None, persist: bool = True) -> None:
        self._lock = threading.RLock()
        self._store_path = Path(store_path) if store_path else None
        self._persist_enabled = persist and self._store_path is not None
        self._data: Dict[str, List[Dict[str, Any]]] = {}
        self._unique_indexes: Dict[str, List[Tuple[str, ...]]] = {}
        self._collections: Dict[str, LocalCollection] = {}
        if self._persist_enabled and self._store_path and self._store_path.exists():
            try:
                raw = json.loads(self._store_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self._data = raw
            except Exception as exc:
                logger.warning("Failed to load local store %s: %s; starting fresh.", self._store_path, exc)

    def _persist(self) -> None:
        if not self._persist_enabled or not self._store_path:
            return
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._store_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(self._data, indent=2, default=str), encoding="utf-8")
        tmp_path.replace(self._store_path)

    def __getitem__(self, name: str) -> LocalCollection:
        if name not in self._collections:
            self._collections[name] = LocalCollection(self, name)
        return self._collections[name]

    def list_collection_names(self) -> List[str]:
        return list(self._data.keys())

    def command(self, name: str) -> Dict[str, Any]:
        if name == "ping":
            return {"ok": 1, "backend": "local-persistent-store"}
        return {"ok": 1}


class DatabaseManager:
    """Singleton database lifecycle manager."""

    def __init__(self) -> None:
        self.client: Any = None
        self.db: Any = None
        self.backend_mode: str = "uninitialized"

    def connect(self, force_local: bool = False, local_persist: bool = True, local_path: Optional[str] = None) -> Any:
        settings = get_settings()
        if not force_local and HAS_PYMONGO and settings.mongodb_uri:
            try:
                client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=2500)
                client.admin.command("ping")
                self.client = client
                self.db = client[settings.mongodb_db_name]
                self.backend_mode = "mongodb"
                ensure_indexes(self.db)
                logger.info("Connected to MongoDB database '%s'.", settings.mongodb_db_name)
                return self.db
            except Exception as exc:
                if not settings.allow_local_mongo_fallback:
                    raise RuntimeError(f"MongoDB connection failed: {exc}") from exc
                logger.warning(
                    "MongoDB unavailable (%s). Using persistent local Mongo-compatible store for development.",
                    exc,
                )

        if not force_local and not settings.allow_local_mongo_fallback:
            raise RuntimeError("PyMongo is required when ALLOW_LOCAL_MONGO_FALLBACK is false.")

        store_path = local_path if local_path is not None else settings.local_mongo_store_path
        self.client = None
        self.db = LocalDatabase(store_path=store_path, persist=local_persist)
        self.backend_mode = "local-persistent-store" if local_persist else "local-memory-store"
        ensure_indexes(self.db)
        logger.info("Initialized CareerIQ %s.", self.backend_mode)
        return self.db

    def disconnect(self) -> None:
        if self.client is not None:
            try:
                self.client.close()
            except Exception:
                pass
        self.client = None
        self.db = None
        self.backend_mode = "disconnected"

    def health(self) -> Dict[str, Any]:
        if self.db is None:
            return {"connected": False, "mode": self.backend_mode}
        try:
            self.db.command("ping")
            return {"connected": True, "mode": self.backend_mode}
        except Exception as exc:
            return {"connected": False, "mode": self.backend_mode, "error": str(exc)}


db_manager = DatabaseManager()

DUPLICATE_KEY_ERRORS = (LocalDuplicateKeyError, PyMongoDuplicateKeyError)


def get_database() -> Any:
    if db_manager.db is None:
        db_manager.connect()
    return db_manager.db
