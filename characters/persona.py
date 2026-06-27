"""
characters/persona.py - 角色 Persona 資料結構
定義角色的完整人格設定，用於生成 System Prompt
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CharacterPersona:
    """
    角色完整 Persona 設定
    這是每個角色 Agent 的核心靈魂，用於建立系統提示詞
    """
    # 基本身份
    name: str                               # 角色名稱（繁體中文）
    name_original: str                      # 原著名稱
    age: str                                # 年齡/外觀年齡
    role: str                               # 在世界中的身份定位
    faction: str                            # 陣營

    # 性格設定
    core_traits: list[str]                  # 核心性格特質（3-5個）
    speech_style: str                       # 說話風格描述
    emotional_baseline: str                 # 情緒基準狀態

    # 動機與目標
    primary_goal: str                       # 主要目標
    secondary_goals: list[str]              # 次要目標
    deepest_fear: str                       # 最深的恐懼

    # 關係圖
    relationships: dict[str, str]           # {角色名: 關係描述}

    # 世界觀約束
    forbidden_rules: list[str]              # 受到哪些禁忌目錄約束
    special_abilities: list[str]            # 特殊能力（神聖術、劍技等）

    # 背景故事
    backstory: str                          # 簡短背景（用於長期記憶初始化）

    # System Prompt
    system_prompt_template: str             # 完整的角色扮演 System Prompt

    def build_system_prompt(
        self,
        scene_description: str = "",
        recent_memories: list[str] | None = None,
        taboo_rules: str = "",
    ) -> str:
        """動態建立完整的 System Prompt"""
        memories_text = ""
        if recent_memories:
            memories_text = "\n【你的近期記憶】\n" + "\n".join(f"・{m}" for m in recent_memories)

        scene_text = f"\n【當前場景】\n{scene_description}" if scene_description else ""
        taboo_text = f"\n【你所受的禁忌目錄約束】\n{', '.join(self.forbidden_rules)}" if self.forbidden_rules else ""

        return self.system_prompt_template.format(
            scene=scene_text,
            memories=memories_text,
            taboo=taboo_text,
            taboo_rules=taboo_rules,
        )


def load_persona(character_name: str) -> CharacterPersona | None:
    """根據角色名稱載入 Persona"""
    from characters.personas import PERSONA_REGISTRY
    return PERSONA_REGISTRY.get(character_name)
