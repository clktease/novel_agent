"""
world/rules.py - Underworld 世界規則引擎
實作禁忌目錄（Taboo Index）與天命（Durability）系統
"""

from dataclasses import dataclass, field
from typing import Any


# ─────────────────────────────────────────────
# 禁忌目錄條款（節錄關鍵規則）
# ─────────────────────────────────────────────
TABOO_INDEX = {
    "禁止傷害人界居民": {
        "description": "人界居民不得對其他人界居民造成傷害，除非在決鬥禮之下",
        "severity": 10,
        "applies_to": ["所有人界居民"],
    },
    "禁止越界": {
        "description": "人界居民不得越過盡頭山脈進入暗黑界，亦不得讓身體接觸暗黑界的土地",
        "severity": 9,
        "applies_to": ["所有人界居民"],
    },
    "禁止攻擊整合騎士": {
        "description": "任何人界居民不得以武力抵抗整合騎士的逮捕",
        "severity": 9,
        "applies_to": ["所有人界居民"],
    },
    "禁止違抗公理教會命令": {
        "description": "人界居民必須遵守公理教會頒布的一切法令",
        "severity": 8,
        "applies_to": ["所有人界居民"],
    },
    "禁止竊盜": {
        "description": "人界居民不得竊取他人財物",
        "severity": 6,
        "applies_to": ["所有人界居民"],
    },
    "禁止欺騙教會官員": {
        "description": "人界居民不得向公理教會或其代表說謊",
        "severity": 7,
        "applies_to": ["所有人界居民"],
    },
}


# ─────────────────────────────────────────────
# 角色免疫規則（特例）
# ─────────────────────────────────────────────
RULE_EXEMPTIONS = {
    "桐人": ["禁止越界", "禁止傷害人界居民", "禁止攻擊整合騎士"],  # 外來者，不受系統約束
    "貝庫達": ["所有規則"],  # 外部入侵者，GM 帳號
}


@dataclass
class TabooViolationResult:
    """禁忌目錄違反檢查結果"""
    is_violation: bool
    rule_name: str
    severity: int
    character: str
    action: str
    consequence: str  # 觸犯後果描述
    is_breakthrough: bool  # 是否突破了系統限制（靈魂自發性行動）


def check_taboo_violation(
    character: str,
    intended_action: str,
    world_state: dict[str, Any],
) -> TabooViolationResult:
    """
    檢查角色的行動是否違反禁忌目錄
    在現實中這是靈魂層面的約束，正常居民根本無法執行違規行動
    只有「突破者」（桐人/愛麗絲覺醒後）才能違反
    """
    # 外來者/特例角色不受限制
    if character in RULE_EXEMPTIONS:
        exemptions = RULE_EXEMPTIONS[character]
        if "所有規則" in exemptions:
            return TabooViolationResult(
                is_violation=False,
                rule_name="",
                severity=0,
                character=character,
                action=intended_action,
                consequence="",
                is_breakthrough=False,
            )

    # 檢查各條禁忌
    for rule_name, rule_data in TABOO_INDEX.items():
        if character in RULE_EXEMPTIONS and rule_name in RULE_EXEMPTIONS[character]:
            continue

        # 簡單關鍵詞檢查（實際會由 LLM 做語義判斷）
        violation_keywords = {
            "禁止傷害人界居民": ["攻擊", "殺", "傷害", "砍"],
            "禁止越界": ["越過", "進入暗黑界", "越界", "觸碰邊境"],
            "禁止攻擊整合騎士": ["攻擊整合騎士", "反抗騎士"],
            "禁止竊盜": ["偷", "竊取", "搶"],
        }

        if rule_name in violation_keywords:
            for keyword in violation_keywords[rule_name]:
                if keyword in intended_action:
                    return TabooViolationResult(
                        is_violation=True,
                        rule_name=rule_name,
                        severity=rule_data["severity"],
                        character=character,
                        action=intended_action,
                        consequence=f"{character}的身體感到一陣無法抗拒的麻痺，手臂僵在半空中，根本無法完成這個動作。",
                        is_breakthrough=False,
                    )

    return TabooViolationResult(
        is_violation=False,
        rule_name="",
        severity=0,
        character=character,
        action=intended_action,
        consequence="",
        is_breakthrough=False,
    )


# ─────────────────────────────────────────────
# 天命（耐久度）系統
# ─────────────────────────────────────────────
DEFAULT_LIFESPANS = {
    "普通村民": 100,
    "整合騎士": 300,
    "貝爾庫利": 500,  # 幾百年
    "管理者": 9999,   # 長生不老（鑽系統漏洞）
}


def calculate_lifespan_cost(action: str) -> int:
    """計算行動消耗的天命值"""
    costs = {
        "揮劍": 1,
        "使用神聖術（小）": 5,
        "使用神聖術（大）": 20,
        "戰鬥": 3,
        "使用祕裝（整合騎士技）": 30,
    }
    for action_type, cost in costs.items():
        if action_type in action:
            return cost
    return 0


def get_taboo_index_description() -> str:
    """返回禁忌目錄的完整描述（用於 System Prompt 注入）"""
    lines = ["【禁忌目錄（Taboo Index）】", "以下是 Underworld 的最高法則，人界居民的靈魂被編程為無法違反："]
    for rule_name, rule_data in TABOO_INDEX.items():
        lines.append(f"・{rule_name}：{rule_data['description']}")
    lines.append("\n※ 注意：桐人（外來者）不受禁忌目錄約束。")
    return "\n".join(lines)
