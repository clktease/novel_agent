"""
world/state.py - Underworld 世界狀態定義
包含共享 WorldState TypedDict 與角色私有狀態
"""

from typing import Annotated, Any
from typing_extensions import TypedDict
import operator


class CharacterAction(TypedDict):
    """角色的行動輸出結構"""
    character: str          # 角色名稱
    action_type: str        # "dialogue" | "action" | "inner_thought" | "skill"
    content: str            # 行動內容/對話內容
    target: str | None      # 行動對象（可選）
    emotion: str            # 情緒狀態
    violates_taboo: bool    # 是否違反禁忌目錄（通常為 False）


class WorldEvent(TypedDict):
    """世界事件記錄"""
    turn: int               # 第幾回合
    event_type: str         # "dialogue" | "action" | "gm_event" | "world_change"
    summary: str            # 事件摘要（用於記憶存取）
    participants: list[str] # 參與角色
    importance: int         # 重要性 1-10（決定是否存入長期記憶）


class WorldState(TypedDict):
    """
    全域共享世界狀態
    所有角色 Agent 和 GM Agent 共享此狀態
    """
    # ── 故事結構 ──────────────────────────────
    current_arc: str                            # 當前故事弧
    current_scene: str                          # 當前場景名稱
    scene_description: str                      # 場景描述（由 GM 設定）
    timeline: str                               # UW 紀年時間點
    turn_count: int                             # 當前回合數

    # ── 角色狀態 ──────────────────────────────
    active_characters: list[str]                # 場景中的活躍角色
    character_locations: dict[str, str]         # 各角色的位置
    player_character: str | None                # 玩家扮演的角色（玩家模式用）

    # ── 互動狀態 ──────────────────────────────
    interaction_mode: str                       # 當前互動模式
    current_speaker: str | None                 # 當前發言角色
    pending_character: str | None               # 下一個應發言的角色

    # ── 對話與事件記錄 ────────────────────────
    messages: Annotated[list[dict], operator.add]       # 本場景對話記錄（自動累加）
    recent_events: Annotated[list[WorldEvent], operator.add]  # 最近事件（自動累加）
    event_log: list[str]                        # 簡短事件日誌（GM 決策用）

    # ── 世界張力 ──────────────────────────────
    world_tension: int                          # 世界緊張度 0-100
    active_conflicts: list[str]                 # 當前活躍衝突
    forbidden_violations: list[str]             # 發生的禁忌目錄違反事件

    # ── GM 控制 ───────────────────────────────
    gm_directive: str | None                    # GM 給角色的隱性指令
    next_gm_event: str | None                   # GM 計劃的下一個事件
    narrative_output: str                       # GM 旁白（每回合 GM 設定的場景描述）
    narrator_output: str                        # 旁白 Agent 整合後的文學性段落

    # ── 玩家輸入暫存 ─────────────────────────
    player_input: str | None                    # 玩家本回合輸入（供 entry_router 分流）

    # ── 章節結束旗標（中止條件 1）─────────────
    chapter_ended: bool                         # GM 宣告章節已完結
    chapter_end_narrative: str                  # GM 宣告章節結束時的旁白文字

    # ── Token 花費追蹤（中止條件 2）───────────
    session_tokens_used: int                    # 本局累計消耗 Token（prompt + completion）
    session_prompt_tokens: int                  # 本局累計 prompt tokens
    session_completion_tokens: int              # 本局累計 completion tokens

    # ── 系統控制 ──────────────────────────────
    waiting_for_player: bool                    # 是否等待玩家輸入
    simulation_running: bool                    # 模擬是否繼續
    error_message: str | None                   # 錯誤訊息（若有）


def create_initial_world_state(arc: str = "arc1_rucolit_village", mode: str = "mixed") -> WorldState:
    """建立初始世界狀態（Arc 1: 結之村）"""
    return {
        "current_arc": arc,
        "current_scene": "盧利特村 - 村口",
        "scene_description": "",
        "timeline": "人界紀年 374 年，春季",
        "turn_count": 0,

        "active_characters": ["桐人", "尤吉歐", "愛麗絲"],
        "character_locations": {
            "桐人": "盧利特村 - 村口",
            "尤吉歐": "盧利特村 - 村口",
            "愛麗絲": "盧利特村 - 村口",
        },
        "player_character": "桐人" if mode == "player" else None,

        "interaction_mode": mode,
        "current_speaker": None,
        "pending_character": None,

        "messages": [],
        "recent_events": [],
        "event_log": [],

        "world_tension": 10,
        "active_conflicts": ["愛麗絲越界事件的預兆"],
        "forbidden_violations": [],

        "gm_directive": None,
        "next_gm_event": None,
        "narrative_output": "",
        "narrator_output": "",

        # 玩家輸入暫存
        "player_input": None,

        # 章節結束旗標
        "chapter_ended": False,
        "chapter_end_narrative": "",

        # Token 花費追蹤
        "session_tokens_used": 0,
        "session_prompt_tokens": 0,
        "session_completion_tokens": 0,

        "waiting_for_player": False,
        "simulation_running": True,
        "error_message": None,
    }
