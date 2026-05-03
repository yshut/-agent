"""Small in-memory conversation state for multi-turn circuit design."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from threading import Lock
from typing import Dict, List, Optional
from uuid import uuid4


class ConversationManager:
    """Track chat messages and the latest generated circuit for each session."""

    def __init__(self, max_messages: int = 24):
        self.max_messages = max_messages
        self._lock = Lock()
        self._conversations: Dict[str, Dict] = {}

    def create(self, title: str = "") -> str:
        conv_id = uuid4().hex
        now = self._now()
        with self._lock:
            self._conversations[conv_id] = {
                "id": conv_id,
                "title": title or "电气图多轮设计",
                "created_at": now,
                "updated_at": now,
                "messages": [],
                "latest_circuit": None,
                "latest_artifact": None,
            }
        return conv_id

    def exists(self, conv_id: str) -> bool:
        with self._lock:
            return conv_id in self._conversations

    def add_message(self, conv_id: str, role: str, content: str) -> None:
        with self._lock:
            conv = self._require(conv_id)
            conv["messages"].append({
                "role": role,
                "content": content,
                "created_at": self._now(),
            })
            if len(conv["messages"]) > self.max_messages:
                conv["messages"] = conv["messages"][-self.max_messages:]
            conv["updated_at"] = self._now()

    def get_messages(self, conv_id: str) -> List[Dict]:
        with self._lock:
            return deepcopy(self._require(conv_id)["messages"])

    def set_latest_circuit(self, conv_id: str, circuit_data: Dict, artifact: Optional[Dict] = None) -> None:
        with self._lock:
            conv = self._require(conv_id)
            conv["latest_circuit"] = deepcopy(circuit_data)
            conv["latest_artifact"] = deepcopy(artifact) if artifact else None
            conv["updated_at"] = self._now()

    def get_latest_circuit(self, conv_id: str) -> Dict:
        with self._lock:
            return deepcopy(self._require(conv_id).get("latest_circuit") or {})

    def get_state(self, conv_id: str) -> Dict:
        with self._lock:
            conv = deepcopy(self._require(conv_id))
        latest = conv.get("latest_circuit") or {}
        return {
            "id": conv["id"],
            "title": conv["title"],
            "created_at": conv["created_at"],
            "updated_at": conv["updated_at"],
            "messages": conv["messages"],
            "latest_artifact": conv.get("latest_artifact"),
            "has_circuit": bool(latest),
            "component_count": len(latest.get("components", [])),
            "connection_count": len(latest.get("connections", [])),
        }

    def _require(self, conv_id: str) -> Dict:
        if conv_id not in self._conversations:
            raise KeyError(f"conversation not found: {conv_id}")
        return self._conversations[conv_id]

    def _now(self) -> str:
        return datetime.now().isoformat(timespec="seconds")


conversation_manager = ConversationManager()
