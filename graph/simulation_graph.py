"""
graph/simulation_graph.py - 主 LangGraph 模擬圖（單步執行設計）

圖結構（每次 graph.invoke() 只走一條路徑後返回 END）：

    [entry_router]
         │
         ├─── player_input 存在 ──────────────────► [character]
         │                                               │
         └─── 正常推進 ──► [gm] ──► route_after_gm      │
                                         │               │
                                         ├── chapter_ended = True ──► [END]
                                         ├── token_limit 超限 ──────► [END]
                                         ├── 玩家角色 ──► [wait_for_player] ──► [END]
                                         └── AI 角色  ──► [character]
                                                              │
                                                   route_after_character
                                                              │
                                                  ├── 每3回合 ──► [narrator] ──► [END]
                                                  └── 其他    ──► [END]
"""

from langgraph.graph import StateGraph, END
from langgraph.store.base import BaseStore

from world.state import WorldState
from graph.nodes import (
    entry_router,
    gm_node,
    character_node,
    narrator_node,
    wait_for_player_node,
    route_after_gm,
    route_after_character,
)


def build_simulation_graph(checkpointer, store: BaseStore):
    """
    建立並編譯主模擬圖（單步執行版）

    每次呼叫 graph.invoke() 只執行一個邏輯步驟後返回 END，
    讓 main.py 可以在每步之間：
    - 列印輸出給用戶
    - 檢查中止條件（章節結束 / Token 超限）
    - 在自動模式下每 N 回合暫停詢問用戶
    """
    builder = StateGraph(WorldState)

    # ── 加入節點 ──────────────────────────────
    builder.add_node("gm", gm_node)
    builder.add_node("character", character_node)
    builder.add_node("narrator", narrator_node)
    builder.add_node("wait_for_player", wait_for_player_node)

    # ── 設定條件入口點 ────────────────────────
    # entry_router 決定從 gm 還是 character 開始
    builder.set_conditional_entry_point(
        entry_router,
        {
            "gm": "gm",
            "character": "character",
        }
    )

    # ── GM 後的條件路由 ───────────────────────
    # route_after_gm 包含兩個中止條件的檢查
    builder.add_conditional_edges(
        "gm",
        route_after_gm,
        {
            "character": "character",
            "wait_for_player": "wait_for_player",
            END: END,           # 章節結束 or Token 超限
        }
    )

    # ── 等待玩家後直接結束 ────────────────────
    # 讓 main.py 接手，讀取玩家輸入後再次 invoke
    builder.add_edge("wait_for_player", END)

    # ── 角色後的條件路由 ──────────────────────
    builder.add_conditional_edges(
        "character",
        route_after_character,
        {
            "narrator": "narrator",
            END: END,
        }
    )

    # ── 旁白後直接結束（完成一個完整回合）──────
    builder.add_edge("narrator", END)

    # ── 編譯圖 ────────────────────────────────
    graph = builder.compile(
        checkpointer=checkpointer,
        store=store,
    )

    return graph
