"""
agents/gm_agent.py - GM / 作者 Agent
負責推進劇情、設定場景、觸發事件
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.store.base import BaseStore

from world.lore import get_world_context_for_gm, get_arc_config, ARC_CONFIGS
from world.state import WorldState
from agents.token_tracker import extract_usage, TokenUsage
from config import ARC_END_CONDITIONS


GM_SYSTEM_PROMPT = """\
你是《刀劍神域》Underworld 篇的「作者/GM」。

你的職責：
1. 你掌握這個世界的全局視角，知道所有角色的命運走向
2. 你負責設定場景、描述環境、推進劇情
3. 你決定下一個故事事件是什麼
4. 你以文學的方式輸出旁白（第三人稱，過去式）
5. 你決定哪些角色在這個場景中互動，以及互動的導火線
6. 你判斷當前故事弧是否已到達結尾，並宣告章節結束

你的輸出格式：
你必須輸出一個 JSON 格式的 GM 指令，包含：
{{
    "scene_update": "對場景的更新描述（如果有）",
    "narrative": "旁白文字（文學性，描述當前發生的事）",
    "next_speaker": "接下來應該發言的角色名（從活躍角色中選）",
    "event_trigger": "是否觸發特殊事件（null 或事件名稱）",
    "world_tension_delta": 0,  // 世界緊張度變化（-5 到 +10）
    "gm_note": "給角色的隱性氛圍提示（不顯示給玩家）",
    "chapter_ended": false,  // 當故事弧到達終點時設為 true
    "chapter_end_narrative": ""  // 章節結束時的收尾旁白（chapter_ended=true 時必填）
}}

{world_context}

{arc_info}

【重要原則】
- 旁白要有文學深度，不要平鋪直敘
- 尊重角色的 Persona 設定，不要讓角色做出不符合性格的事
- 在 Arc 1 中，感覺應該是溫暖的日常帶著命運的暗影
- 使用繁體中文輸出所有內容
- 當達到章節結束條件時，將 chapter_ended 設為 true
"""


class GMAgent:
    """
    GM / 作者 Agent
    每個互動循環後分析世界狀態，決定下一步劇情走向
    """

    def __init__(self, model_name: str = "gpt-5.4-mini", store: BaseStore | None = None):
        self.llm = ChatOpenAI(model=model_name, temperature=0.8)
        self.store = store

    def _build_gm_prompt(self, state: WorldState) -> str:
        """建立 GM 的系統提示詞"""
        arc_id = state["current_arc"]
        arc_config = get_arc_config(arc_id)
        end_condition = ARC_END_CONDITIONS.get(arc_id, "「當你認為故事弧已完整結束時」")

        arc_info = f"""
【當前故事弧：{arc_config['name']}】
{arc_config['description']}

初始場景：{arc_config['initial_scene']}
時間線：{arc_config.get('initial_timeline', state['timeline'])}
關鍵事件預設序列：
""" + "\n".join(f"  - {e}" for e in arc_config.get("key_events", []))

        if arc_config.get("foreshadowing"):
            arc_info += f"\n\n預兆氛圍：{arc_config['foreshadowing']}"

        arc_info += f"\n\n【本章節結束條件】\n{end_condition}"

        return GM_SYSTEM_PROMPT.format(
            world_context=get_world_context_for_gm(),
            arc_info=arc_info,
        )

    def _build_situation_summary(self, state: WorldState) -> str:
        """建立當前情況摘要，給 GM 分析用"""
        recent_msgs = state.get("messages", [])[-6:]  # 最近6條訊息
        msg_summary = "\n".join(
            f"[{m.get('character', '旁白')}]: {m.get('content', '')[:100]}"
            for m in recent_msgs
            if isinstance(m, dict)
        )

        event_log = "\n".join(f"・{e}" for e in state.get("event_log", [])[-5:])

        return f"""
【當前世界狀態】
場景：{state.get('current_scene', '未知')}
時間：{state.get('timeline', '未知')}
活躍角色：{', '.join(state.get('active_characters', []))}
世界緊張度：{state.get('world_tension', 0)}/100
當前衝突：{', '.join(state.get('active_conflicts', []))}

【近期對話（最後6條）】
{msg_summary or '（場景剛開始，尚無對話）'}

【近期事件日誌】
{event_log or '（無）'}

【你的任務】
分析上述情況，決定：
1. 是否需要更新場景描述
2. 輸出一段文學性的旁白
3. 決定下一個發言的角色
4. 是否觸發任何預設事件
""".strip()

    def invoke(self, state: WorldState) -> tuple[dict, TokenUsage]:
        """
        執行 GM 節點。
        返回 (state_updates: dict, usage: TokenUsage)。
        """
        import json

        system_prompt = self._build_gm_prompt(state)
        situation = self._build_situation_summary(state)

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=situation),
        ]

        response = self.llm.invoke(messages)
        usage = extract_usage(response)
        raw = response.content.strip()

        # 嘗試解析 JSON
        try:
            # 移除可能的 markdown code block 包裝
            if raw.startswith("```"):
                lines = raw.split("\n")
                raw = "\n".join(lines[1:-1])
            gm_directive = json.loads(raw)
        except json.JSONDecodeError:
            # 如果解析失敗，使用純文字作為旁白
            gm_directive = {
                "scene_update": "",
                "narrative": raw,
                "next_speaker": state.get("active_characters", ["桐人"])[0],
                "event_trigger": None,
                "world_tension_delta": 0,
                "gm_note": "",
                "chapter_ended": False,
                "chapter_end_narrative": "",
            }

        # 計算新的世界緊張度
        current_tension = state.get("world_tension", 0)
        delta = gm_directive.get("world_tension_delta", 0)
        new_tension = max(0, min(100, current_tension + delta))

        # 建立更新
        updates = {
            "narrative_output": gm_directive.get("narrative", ""),
            "current_speaker": gm_directive.get("next_speaker"),
            "world_tension": new_tension,
            "gm_directive": gm_directive.get("gm_note", ""),
            "next_gm_event": gm_directive.get("event_trigger"),
            # 章節結束旗標
            "chapter_ended": bool(gm_directive.get("chapter_ended", False)),
            "chapter_end_narrative": gm_directive.get("chapter_end_narrative", ""),
        }

        if gm_directive.get("scene_update"):
            updates["scene_description"] = gm_directive["scene_update"]

        # 將旁白加入事件日誌
        if gm_directive.get("narrative"):
            narrative_short = gm_directive["narrative"][:80] + "..."
            updates["event_log"] = state.get("event_log", []) + [f"[旁白] {narrative_short}"]

        return updates, usage
