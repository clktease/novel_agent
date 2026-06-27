"""characters/personas/__init__.py - Persona 注冊表"""

from characters.personas.kirito import KIRITO_PERSONA
from characters.personas.eugeo import EUGEO_PERSONA
from characters.personas.alice import ALICE_PERSONA
from characters.personas.administrator import ADMINISTRATOR_PERSONA
from characters.personas.bercouli import BERCOULI_PERSONA
from characters.personas.cardinal import CARDINAL_PERSONA
from characters.personas.shasta import SHASTA_PERSONA
from characters.personas.vecta import VECTA_PERSONA

# 全域角色 Persona 注冊表
PERSONA_REGISTRY = {
    "桐人": KIRITO_PERSONA,
    "尤吉歐": EUGEO_PERSONA,
    "愛麗絲": ALICE_PERSONA,
    "管理者": ADMINISTRATOR_PERSONA,
    "貝爾庫利": BERCOULI_PERSONA,
    "卡迪娜爾": CARDINAL_PERSONA,
    "夏達夏": SHASTA_PERSONA,
    "貝庫達": VECTA_PERSONA,
}

# Arc 1 活躍角色
ARC1_CHARACTERS = ["桐人", "尤吉歐", "愛麗絲"]

__all__ = ["PERSONA_REGISTRY", "ARC1_CHARACTERS"]
