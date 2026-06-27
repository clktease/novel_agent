"""
characters/memory.py - 角色分層記憶管理器
處理工作記憶、短期記憶和長期記憶的存取
"""

from typing import Any
from langgraph.store.base import BaseStore


class CharacterMemoryManager:
    """
    管理角色的分層記憶系統
    Layer 1: 工作記憶（當前對話 messages list）
    Layer 2: 短期記憶（checkpointer，同 session 內）
    Layer 3: 長期記憶（BaseStore，跨 session 持久化）
    """

    def __init__(self, store: BaseStore, character_name: str):
        self.store = store
        self.character = character_name
        self._persona_ns = ("persona", character_name)
        self._memory_ns = ("memory", character_name)
        self._episode_ns = ("episodes", character_name)

    # ─────────────────────────────────────────
    # Persona 存取（不變的角色設定）
    # ─────────────────────────────────────────

    def save_persona(self, persona_data: dict[str, Any]) -> None:
        """初始化並儲存角色 Persona 到長期記憶"""
        self.store.put(self._persona_ns, "core", persona_data)

    def get_persona(self) -> dict[str, Any] | None:
        """讀取角色 Persona"""
        result = self.store.get(self._persona_ns, "core")
        return result.value if result else None

    # ─────────────────────────────────────────
    # 長期記憶（重要事件、關係變化）
    # ─────────────────────────────────────────

    def save_memory(self, memory_key: str, memory_data: dict[str, Any]) -> None:
        """儲存重要記憶到長期記憶"""
        self.store.put(self._memory_ns, memory_key, memory_data)

    def get_memory(self, memory_key: str) -> dict[str, Any] | None:
        """讀取特定記憶"""
        result = self.store.get(self._memory_ns, memory_key)
        return result.value if result else None

    def search_memories(self, query: str, limit: int = 5) -> list[str]:
        """
        搜索相關記憶（返回給 Agent 的摘要列表）
        實際使用向量搜索；目前使用簡單列舉
        """
        try:
            items = list(self.store.search(self._memory_ns))
            memories = []
            for item in items[:limit]:
                val = item.value if hasattr(item, "value") else item
                if isinstance(val, dict) and "summary" in val:
                    memories.append(val["summary"])
            return memories
        except Exception:
            return []

    def get_all_memories(self) -> list[dict[str, Any]]:
        """取得所有長期記憶"""
        try:
            items = list(self.store.search(self._memory_ns))
            return [item.value if hasattr(item, "value") else item for item in items]
        except Exception:
            return []

    # ─────────────────────────────────────────
    # 事件記憶（情節記錄）
    # ─────────────────────────────────────────

    def save_episode(self, episode_id: str, episode: dict[str, Any]) -> None:
        """儲存重要情節事件"""
        self.store.put(self._episode_ns, episode_id, episode)

    def get_recent_episodes(self, limit: int = 3) -> list[str]:
        """取得最近幾個情節摘要"""
        try:
            items = list(self.store.search(self._episode_ns))
            summaries = []
            for item in items[-limit:]:
                val = item.value if hasattr(item, "value") else item
                if isinstance(val, dict) and "summary" in val:
                    summaries.append(val["summary"])
            return summaries
        except Exception:
            return []

    # ─────────────────────────────────────────
    # 情境記憶注入（為角色 Agent 準備 context）
    # ─────────────────────────────────────────

    def get_memory_context_for_prompt(self, current_scene: str) -> str:
        """
        為當前場景整合相關記憶，返回可注入 System Prompt 的文字
        """
        memories = self.search_memories(current_scene, limit=3)
        episodes = self.get_recent_episodes(limit=2)

        lines = []
        if memories:
            lines.append("【你的重要記憶】")
            lines.extend(f"・{m}" for m in memories)
        if episodes:
            lines.append("【最近發生的事】")
            lines.extend(f"・{e}" for e in episodes)

        return "\n".join(lines) if lines else ""


# ─────────────────────────────────────────────
# 世界記憶管理器（共享世界事件記錄）
# ─────────────────────────────────────────────

class WorldMemoryManager:
    """管理全域世界事件記憶"""

    def __init__(self, store: BaseStore):
        self.store = store
        self._world_ns = ("world_lore", "global")
        self._events_ns = ("world_events", "global")

    def save_world_event(self, event_id: str, event: dict[str, Any]) -> None:
        """儲存世界事件"""
        self.store.put(self._events_ns, event_id, event)

    def get_recent_world_events(self, limit: int = 5) -> list[str]:
        """取得最近的世界事件摘要"""
        try:
            items = list(self.store.search(self._events_ns))
            summaries = []
            for item in items[-limit:]:
                val = item.value if hasattr(item, "value") else item
                if isinstance(val, dict) and "summary" in val:
                    summaries.append(val["summary"])
            return summaries
        except Exception:
            return []

    def save_lore_fact(self, fact_key: str, fact: dict[str, Any]) -> None:
        """儲存世界觀事實（給 GM 使用）"""
        self.store.put(self._world_ns, fact_key, fact)
