"""
agents/character_agent.py - 角色 Agent 工廠
根據 Persona 動態生成角色 Agent
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.store.base import BaseStore

from characters.persona import load_persona, CharacterPersona
from characters.memory import CharacterMemoryManager
from world.state import WorldState
from agents.token_tracker import extract_usage, TokenUsage


class CharacterAgent:
    """
    角色 Agent
    根據角色 Persona 和記憶生成對話/行動輸出
    """

    def __init__(
        self,
        character_name: str,
        model_name: str = "gpt-5.4-mini",
        store: BaseStore | None = None,
        temperature: float = 0.9,
    ):
        self.character_name = character_name
        self.llm = ChatOpenAI(model=model_name, temperature=temperature)
        self.store = store
        self.persona: CharacterPersona | None = load_persona(character_name)
        self.memory_mgr = CharacterMemoryManager(store, character_name) if store else None

    def _get_context_from_state(self, state: WorldState) -> str:
        """從世界狀態中提取角色相關的情境"""
        recent_msgs = state.get("messages", [])[-8:]
        conversation = "\n".join(
            f"【{m.get('character', '旁白')}】{m.get('content', '')}"
            for m in recent_msgs
            if isinstance(m, dict)
        )

        gm_note = state.get("gm_directive", "")
        gm_hint = f"\n（場景氛圍提示：{gm_note}）" if gm_note else ""

        narrative = state.get("narrative_output", "")
        narrative_text = f"\n【旁白】{narrative}\n" if narrative else ""

        return f"""
{narrative_text}
【當前場景】{state.get('current_scene', '未知場景')}
【時間】{state.get('timeline', '未知時間')}

【近期對話】
{conversation or '（場景剛開始，你剛剛出現在這裡）'}
{gm_hint}
""".strip()

    def _build_action_prompt(self, state: WorldState, player_input: str | None = None) -> str:
        """建立行動提示詞"""
        if player_input:
            return f"""
【玩家輸入】：{player_input}

請根據你的性格，以繁體中文做出自然的回應。

輸出格式（JSON）：
{{
    "action_type": "dialogue" | "action" | "inner_thought",
    "content": "你說的話或做的事（主要內容，繁體中文）",
    "emotion": "當前情緒",
    "inner_thought": "（可選）你的內心獨白，不會被其他角色聽到"
}}
""".strip()
        else:
            return """
現在輪到你發言或行動。請根據場景和你的性格，自然地做出反應。

輸出格式（JSON）：
{
    "action_type": "dialogue" | "action" | "inner_thought",
    "content": "你說的話或做的事（繁體中文）",
    "emotion": "當前情緒",
    "inner_thought": "（可選）你的內心獨白"
}
""".strip()

    def invoke(
        self,
        state: WorldState,
        player_input: str | None = None,
    ) -> tuple[dict, TokenUsage]:
        """
        執行角色 Agent，生成該角色的回應。
        返回 (action_dict, TokenUsage)。
        """
        import json

        if not self.persona:
            return (
                {
                    "character": self.character_name,
                    "action_type": "dialogue",
                    "content": f"（{self.character_name} 沉默著）",
                    "emotion": "平靜",
                    "inner_thought": "",
                },
                TokenUsage(),
            )

        # 取得情境
        context = self._get_context_from_state(state)

        # 取得記憶
        memory_context = ""
        if self.memory_mgr:
            memory_context = self.memory_mgr.get_memory_context_for_prompt(
                state.get("current_scene", "")
            )

        # 建立 System Prompt
        system_prompt = self.persona.build_system_prompt(
            scene_description=context,
            recent_memories=memory_context.split("\n") if memory_context else None,
        )

        # 建立行動提示
        action_prompt = self._build_action_prompt(state, player_input)

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=action_prompt),
        ]

        response = self.llm.invoke(messages)
        usage = extract_usage(response)
        raw = response.content.strip()

        # 解析 JSON 輸出
        try:
            if raw.startswith("```"):
                lines = raw.split("\n")
                raw = "\n".join(lines[1:-1])
            action = json.loads(raw)
        except json.JSONDecodeError:
            # 如果解析失敗，把整個輸出當成對話
            action = {
                "action_type": "dialogue",
                "content": raw,
                "emotion": "平靜",
                "inner_thought": "",
            }

        action["character"] = self.character_name
        action.setdefault("violates_taboo", False)

        # 儲存重要事件到記憶
        if self.memory_mgr and action.get("action_type") == "dialogue":
            episode_key = f"ep_{state.get('turn_count', 0)}_{self.character_name}"
            self.memory_mgr.save_episode(episode_key, {
                "summary": f"在{state.get('current_scene', '某處')}，{self.character_name}說：「{action['content'][:60]}...」",
                "turn": state.get("turn_count", 0),
                "scene": state.get("current_scene", ""),
            })

        return action, usage


class CharacterAgentFactory:
    """角色 Agent 工廠，管理所有角色的 Agent 實例"""

    def __init__(self, model_name: str = "gpt-5.4-mini", store: BaseStore | None = None):
        self.model_name = model_name
        self.store = store
        self._agents: dict[str, CharacterAgent] = {}

    def get_agent(self, character_name: str) -> CharacterAgent:
        """取得或建立角色 Agent"""
        if character_name not in self._agents:
            self._agents[character_name] = CharacterAgent(
                character_name=character_name,
                model_name=self.model_name,
                store=self.store,
            )
        return self._agents[character_name]

    def invoke_character(
        self,
        character_name: str,
        state: WorldState,
        player_input: str | None = None,
    ) -> tuple[dict, TokenUsage]:
        """呼叫特定角色的 Agent，返回 (action_dict, TokenUsage)"""
        agent = self.get_agent(character_name)
        return agent.invoke(state, player_input)
