"""
memory/store.py - 記憶儲存初始化
提供 InMemoryStore（開發用）和 SqliteStore（持久化用）
"""

import os
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import MemorySaver


def create_memory_store():
    """
    建立記憶 Store
    目前使用 InMemoryStore（輕量，重啟後清空）
    如需持久化，可換成 SqliteStore 或 PostgresStore
    """
    store = InMemoryStore()
    return store


def create_checkpointer():
    """
    建立 Checkpointer（對話歷史持久化）
    目前使用 MemorySaver（輕量）
    """
    return MemorySaver()


def initialize_character_memories(store: InMemoryStore) -> None:
    """
    初始化所有角色的 Persona 到記憶 Store
    第一次啟動時呼叫
    """
    from characters.personas import PERSONA_REGISTRY

    for char_name, persona in PERSONA_REGISTRY.items():
        namespace = ("persona", char_name)
        existing = store.get(namespace, "core")
        if existing is None:
            store.put(namespace, "core", {
                "name": persona.name,
                "role": persona.role,
                "faction": persona.faction,
                "core_traits": persona.core_traits,
                "goals": [persona.primary_goal] + persona.secondary_goals,
                "deepest_fear": persona.deepest_fear,
                "backstory": persona.backstory,
                "relationships": persona.relationships,
            })

    # 初始化世界觀事實
    world_ns = ("world_lore", "global")
    store.put(world_ns, "arc1_initial", {
        "summary": "Arc 1 開始：桐人抵達盧利特村，與幼年尤吉歐和愛麗絲相遇。三人命運的羁絆剛剛開始。",
        "timeline": "人界紀年 374 年，春季",
        "active_arc": "arc1_rucolit_village",
    })
