"""
config.py - 全域配置設定
SAO Underworld Multi-Agent Simulation System
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# LLM 模型配置
# ─────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

GM_MODEL = os.getenv("OPENAI_GM_MODEL", "gpt-5.4-mini")
CHARACTER_MODEL = os.getenv("OPENAI_CHARACTER_MODEL", "gpt-5.4-mini")
NARRATOR_MODEL = os.getenv("OPENAI_NARRATOR_MODEL", "gpt-5.4-mini")

# ─────────────────────────────────────────────
# 模擬參數
# ─────────────────────────────────────────────
DEFAULT_ARC = os.getenv("DEFAULT_ARC", "arc1_rucolit_village")
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "zh-TW")
MAX_INTERACTION_TURNS = int(os.getenv("MAX_INTERACTION_TURNS", "10"))

# ─────────────────────────────────────────────
# Token 花費限制（中止條件 2）
# ─────────────────────────────────────────────
# 每局 session 最大允許消耗的 Token 數（prompt + completion 合計）
MAX_TOKENS_PER_SESSION = int(os.getenv("MAX_TOKENS_PER_SESSION", "100000"))

# 到達此門檻時在 CLI 顯示警告（預設 80%）
TOKEN_WARN_THRESHOLD = int(os.getenv("TOKEN_WARN_THRESHOLD", "80000"))

# ─────────────────────────────────────────────
# 自動模擬暫停設定
# ─────────────────────────────────────────────
# 純模擬模式下，每幾回合暫停一次詢問是否繼續
MAX_AUTO_TURNS_BEFORE_CONFIRM = int(os.getenv("MAX_AUTO_TURNS_BEFORE_CONFIRM", "20"))

# ─────────────────────────────────────────────
# 資料庫路徑
# ─────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "uw_world.db")

# ─────────────────────────────────────────────
# 互動模式常數
# ─────────────────────────────────────────────
class InteractionMode:
    SIMULATION = "simulation"   # GM 全自動推進
    PLAYER = "player"           # 玩家扮演桐人
    GM = "gm"                   # 玩家擔任 GM
    MIXED = "mixed"             # 混合（執行時切換）


# ─────────────────────────────────────────────
# 章節結束條件說明（中止條件 1）
# GM Agent 會依據此資訊決定何時宣告章節結束
# ─────────────────────────────────────────────
ARC_END_CONDITIONS = {
    "arc1_rucolit_village": (
        "愛麗絲越界事件完結——整合騎士出現並將愛麗絲帶走後，"
        "桐人與尤吉歐目送愛麗絲離去，Arc 1 正式結束。"
    ),
    "arc2_sword_academy": (
        "桐人與尤吉歐在劍術學院取得足夠的劍術等級，"
        "成功突破整合騎士防線並到達教會高層，Arc 2 正式結束。"
    ),
    "arc3_administrator": (
        "管理者被擊敗，尤吉歐完成最終抉擇並犧牲，"
        "桐人獨自面對崩潰的世界，Arc 3 正式結束。"
    ),
}
