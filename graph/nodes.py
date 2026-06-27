"""
graph/nodes.py - LangGraph 節點函數
每個節點代表模擬循環中的一個步驟（單步執行設計）

設計原則：
- 每次 graph.invoke() 只執行一個節點後返回 END
- Token 花費在每個節點執行後累計到 state
- GM 節點偵測章節結束旗標（中止條件 1）
- 超過 Token 上限時路由到 END（中止條件 2）
"""

from langgraph.graph import END
from langgraph.store.base import BaseStore

from world.state import WorldState, WorldEvent
from agents.gm_agent import GMAgent
from agents.character_agent import CharacterAgentFactory
from agents.narrator_agent import NarratorAgent
from agents.token_tracker import accumulate_tokens
from config import (
    GM_MODEL, CHARACTER_MODEL, NARRATOR_MODEL,
    MAX_TOKENS_PER_SESSION,
)


# ─────────────────────────────────────────────
# 條件入口路由器
# ─────────────────────────────────────────────

def entry_router(state: WorldState) -> str:
    """
    圖的條件入口點。
    - 若 state 中有 player_input（玩家剛輸入了指令）→ 直接執行 character 節點
    - 否則 → 執行 gm 節點（正常故事推進）
    """
    if state.get("player_input"):
        return "character"
    return "gm"


# ─────────────────────────────────────────────
# 節點：GM 分析與場景設定
# ─────────────────────────────────────────────

def gm_node(state: WorldState, *, store: BaseStore) -> dict:
    """
    GM 節點：分析世界狀態，設定下一步場景和旁白
    決定下一個發言的角色，以及是否宣告章節結束
    """
    gm = GMAgent(model_name=GM_MODEL, store=store)
    updates, usage = gm.invoke(state)

    # 增加回合數 + 累計 Token
    updates["turn_count"] = state.get("turn_count", 0) + 1
    updates.update(accumulate_tokens(state, usage))

    return updates


# ─────────────────────────────────────────────
# 節點：角色行動
# ─────────────────────────────────────────────

def character_node(state: WorldState, *, store: BaseStore) -> dict:
    """
    角色節點：讓當前應該發言的角色做出回應
    優先使用 state 中的 player_input；若無則由 AI 控制
    """
    factory = CharacterAgentFactory(model_name=CHARACTER_MODEL, store=store)

    current_speaker = state.get("current_speaker")
    if not current_speaker:
        active = state.get("active_characters", [])
        current_speaker = active[0] if active else "桐人"

    # 取得玩家輸入
    player_input = state.get("player_input")

    # 執行角色 Agent
    action, usage = factory.invoke_character(current_speaker, state, player_input)

    # 將行動加入訊息列表
    new_message = {
        "character": action["character"],
        "action_type": action.get("action_type", "dialogue"),
        "content": action.get("content", ""),
        "emotion": action.get("emotion", "平靜"),
        "inner_thought": action.get("inner_thought", ""),
    }

    # 建立世界事件記錄
    world_event = WorldEvent(
        turn=state.get("turn_count", 0),
        event_type=action.get("action_type", "dialogue"),
        summary=f"{current_speaker}: {action.get('content', '')[:60]}",
        participants=[current_speaker],
        importance=5,
    )

    updates = {
        "messages": [new_message],
        "recent_events": [world_event],
        "current_speaker": None,        # 重置，等待下一輪 GM 決定
        "waiting_for_player": False,
        "player_input": None,           # 清空玩家輸入，避免重複執行
    }
    updates.update(accumulate_tokens(state, usage))

    return updates


# ─────────────────────────────────────────────
# 節點：旁白整合
# ─────────────────────────────────────────────

def narrator_node(state: WorldState) -> dict:
    """
    旁白節點：將最近的角色行動整合成文學性段落
    輸出到 narrator_output（與 GM 的 narrative_output 分離）
    """
    narrator = NarratorAgent(model_name=NARRATOR_MODEL)

    # 取得最近幾條角色訊息
    recent_msgs = state.get("messages", [])[-3:]

    if not recent_msgs:
        return {}

    narration, usage = narrator.narrate(state, recent_msgs)

    updates = {
        "narrator_output": narration,
    }
    updates.update(accumulate_tokens(state, usage))

    return updates


# ─────────────────────────────────────────────
# 節點：等待玩家輸入
# ─────────────────────────────────────────────

def wait_for_player_node(state: WorldState) -> dict:
    """
    等待玩家節點：設定等待標誌，讓 CLI 知道要請求輸入
    執行完後路由到 END，將控制權還給 main.py
    """
    return {
        "waiting_for_player": True,
    }


# ─────────────────────────────────────────────
# 路由函數
# ─────────────────────────────────────────────

def route_after_gm(state: WorldState) -> str:
    """
    GM 節點後的路由邏輯。

    中止條件檢查（優先於正常路由）：
    1. chapter_ended = True → END（章節結束）
    2. session_tokens_used >= MAX_TOKENS_PER_SESSION → END（Token 超限）

    正常路由：
    - 玩家角色要發言 → wait_for_player（等待玩家輸入後結束）
    - 其他角色 → character（AI 控制，繼續到 character 節點）
    """
    # ── 中止條件 1：章節結束 ────────────────
    if state.get("chapter_ended", False):
        return END

    # ── 中止條件 2：Token 超限 ───────────────
    tokens_used = state.get("session_tokens_used", 0)
    if tokens_used >= MAX_TOKENS_PER_SESSION:
        return END

    # ── 正常路由 ────────────────────────────
    mode = state.get("interaction_mode", "mixed")
    current_speaker = state.get("current_speaker")
    player_character = state.get("player_character")

    if (
        mode in ("player", "mixed")
        and player_character
        and current_speaker == player_character
    ):
        return "wait_for_player"

    return "character"


def route_after_character(state: WorldState) -> str:
    """
    角色節點後的路由邏輯。
    每3回合輸出一次整合旁白，其餘直接返回 END。
    """
    turn = state.get("turn_count", 0)
    if turn % 3 == 0:
        return "narrator"

    return END
