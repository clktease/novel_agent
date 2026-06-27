# SAO Underworld Multi-Agent Simulation

一個以《刀劍神域》Underworld 篇為世界觀的多 Agent 小說模擬系統。

## 架構

```
Custom LangGraph + 分層記憶系統
├── GM Agent (gpt-5.4-mini)          — 故事導演，推進劇情
├── Character Agents (gpt-5.4-mini) — 8個角色各自的 Persona + 記憶
├── Narrator Agent             — 整合行動為文學性段落
└── InMemoryStore              — 角色長期記憶 / 世界事件
```

## 快速開始

### 1. 安裝依賴
```bash
pip install -r requirements.txt
```

### 2. 設定 API Key
```bash
cp .env.example .env
# 編輯 .env，填入你的 OPENAI_API_KEY
```

### 3. 執行
```bash
python main.py
```

## 互動模式

| 模式 | 說明 |
|------|------|
| 純模擬模式 | GM 全自動推進故事，你只閱讀 |
| 玩家模式 | 你扮演桐人，輸入對話/行動 |
| GM 模式 | 你擔任 GM，設定場景和事件 |
| 混合模式 | 以上皆可切換 |

## 目錄結構

```
├── main.py              # 入口點
├── config.py            # 配置
├── world/               # 世界狀態 + 規則 + 知識庫
├── characters/          # 8個角色 Persona + 記憶管理
├── agents/              # GM / 角色 / 旁白 Agent
├── graph/               # LangGraph 主圖
├── memory/              # Store 初始化
└── ui/                  # Rich CLI 界面
```

## 角色

- 🗡️ **桐人**：外來者，不受禁忌目錄約束
- 🌿 **尤吉歐**：砍樹少年，善良靈魂的象徵
- ✨ **愛麗絲**：神聖術天才，命運的中心
- 👑 **管理者**：Underworld 的絕對統治者
- ⚔️ **貝爾庫利**：第一整合騎士，豪爽大叔
- 📚 **卡迪娜爾**：大圖書室的守護者，等待兩百年
- 🕊️ **夏達夏**：暗黑界的理性派，渴望和平
- 💀 **貝庫達**：靈魂獵人，最終死敵
