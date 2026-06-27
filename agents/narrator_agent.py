"""
agents/narrator_agent.py - 旁白/敘事整合 Agent
將角色行動整合成文學性的敘事輸出
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from world.state import WorldState
from agents.token_tracker import extract_usage, TokenUsage


NARRATOR_SYSTEM_PROMPT = """\
你是《刀劍神域》Underworld 篇的「旁白」，以川原礫的文學風格寫作。

【寫作風格】
- 第三人稱，過去式（偶爾可用現在式製造臨場感）
- 細膩描寫人物的情感和內心
- 注重感官細節（光線、氣味、觸感）
- 在日常場景中埋下命運的伏筆
- 語言優美但不過度浮誇

【你的任務】
將剛才發生的角色行動整合成一段流暢的小說段落（100-200字）。
包括：角色的動作、對話（用「　　」引號格式）、場景的氛圍、情感的流動。

輸出只要小說文字，不要任何額外說明。
使用繁體中文。
"""


class NarratorAgent:
    """
    旁白 Agent
    將一輪角色互動整合成文學性段落
    """

    def __init__(self, model_name: str = "gpt-5.4-mini"):
        self.llm = ChatOpenAI(model=model_name, temperature=0.7)

    def narrate(self, state: WorldState, recent_actions: list[dict]) -> tuple[str, TokenUsage]:
        """
        接收最近幾個角色行動，輸出整合的旁白。
        返回 (narrative_text: str, usage: TokenUsage)。
        """
        if not recent_actions:
            return "", TokenUsage()

        # 整理行動摘要給旁白 AI
        actions_text = []
        for action in recent_actions:
            char = action.get("character", "未知")
            action_type = action.get("action_type", "dialogue")
            content = action.get("content", "")
            emotion = action.get("emotion", "")

            if action_type == "dialogue":
                actions_text.append(f"[對話] {char}（情緒：{emotion}）說：{content}")
            elif action_type == "action":
                actions_text.append(f"[行動] {char}（情緒：{emotion}）：{content}")
            elif action_type == "inner_thought":
                actions_text.append(f"[內心] {char}的內心：{content}")

        actions_summary = "\n".join(actions_text)
        scene = state.get("current_scene", "未知場景")
        narrative = state.get("narrative_output", "")

        user_prompt = f"""
【場景】{scene}
【GM 旁白基礎】{narrative}

【角色行動】
{actions_summary}

請將以上整合為一段流暢的小說段落。
""".strip()

        messages = [
            SystemMessage(content=NARRATOR_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

        response = self.llm.invoke(messages)
        usage = extract_usage(response)
        return response.content.strip(), usage
