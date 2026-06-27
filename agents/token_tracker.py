"""
agents/token_tracker.py - Token 花費追蹤器
記錄每個 LangChain 回應的 Token 消耗，供中止條件判斷使用

擷取邏輯相容：OpenAI / Anthropic / Google Gemini
包含快取 Token 追蹤（cache_read / cache_creation）
"""

from dataclasses import dataclass, field
from typing import Any


# ─────────────────────────────────────────────
# Token 用量資料結構
# ─────────────────────────────────────────────

@dataclass
class TokenUsage:
    """單次 LLM 呼叫的 Token 用量（含快取細節）"""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0       # 讀取快取省下的 tokens（OpenAI cached_tokens / Anthropic cache_read）
    cache_creation_tokens: int = 0   # 建立快取消耗的 tokens（Anthropic cache_creation）

    @property
    def prompt_tokens(self) -> int:
        """相容舊欄位名稱"""
        return self.input_tokens

    @property
    def completion_tokens(self) -> int:
        """相容舊欄位名稱"""
        return self.output_tokens

    @property
    def total_tokens(self) -> int:
        """prompt + completion（快取讀取不計入，因為已包含在 input_tokens 裡）"""
        return self.input_tokens + self.output_tokens


# ─────────────────────────────────────────────
# 多 Provider 擷取邏輯
# （相容 OpenAI / Anthropic / Gemini）
# ─────────────────────────────────────────────

def _extract_token_counts(response_metadata: dict) -> dict:
    """
    從 LangChain response_metadata 或 llm_output 字典中擷取 Token 數量。
    支援 OpenAI、Anthropic、Google Gemini 三種格式。
    回傳 {"input": int, "output": int, "cache_read": int, "cache_creation": int}
    """
    counts = {"input": 0, "output": 0, "cache_read": 0, "cache_creation": 0}

    if not response_metadata:
        return counts

    # ── Anthropic ──────────────────────────────
    usage = response_metadata.get("usage", {})
    if usage:
        counts["input"]          = usage.get("input_tokens", 0)
        counts["output"]         = usage.get("output_tokens", 0)
        counts["cache_read"]     = usage.get("cache_read_input_tokens", 0)
        counts["cache_creation"] = usage.get("cache_creation_input_tokens", 0)
        if any(counts.values()):
            return counts

    # ── OpenAI ─────────────────────────────────
    token_usage = response_metadata.get("token_usage", {})
    if token_usage:
        counts["input"]  = token_usage.get("prompt_tokens", 0)
        counts["output"] = token_usage.get("completion_tokens", 0)
        # OpenAI prompt_tokens_details 含快取細節
        details = token_usage.get("prompt_tokens_details") or {}
        counts["cache_read"] = details.get("cached_tokens", 0)
        if any(counts.values()):
            return counts

    # ── Google Gemini ───────────────────────────
    counts["input"]      = response_metadata.get("prompt_token_count", 0)
    counts["output"]     = response_metadata.get("candidates_token_count", 0)
    counts["cache_read"] = response_metadata.get("cached_content_token_count", 0)

    return counts


def extract_usage(response: Any) -> TokenUsage:
    """
    從 LangChain ChatModel 回應物件中擷取 Token 用量。

    嘗試順序：
    1. response.usage_metadata（新版 LangChain 統一格式）
       → 同時取 input_token_details 中的快取資訊
    2. response.response_metadata（舊版，走 _extract_token_counts 多 Provider 邏輯）
    3. 全部回傳 0（避免崩潰）
    """
    usage = TokenUsage()

    try:
        # 方法 1：新版 usage_metadata（LangChain >= 0.3）
        meta = getattr(response, "usage_metadata", None)
        if meta:
            usage.input_tokens  = meta.get("input_tokens", 0)
            usage.output_tokens = meta.get("output_tokens", 0)
            # 從 input_token_details 取快取（Anthropic / OpenAI 快取）
            details = meta.get("input_token_details", {}) or {}
            usage.cache_read_tokens     = details.get("cache_read", 0)
            usage.cache_creation_tokens = details.get("cache_creation", 0)

            # 如果 input_token_details 沒有，再嘗試 OpenAI 的 cached_tokens
            if usage.cache_read_tokens == 0:
                usage.cache_read_tokens = details.get("cached_tokens", 0)

            if usage.total_tokens > 0:
                return usage

        # 方法 2：舊版 response_metadata（走多 Provider 路徑）
        resp_meta = getattr(response, "response_metadata", None) or {}
        counts = _extract_token_counts(resp_meta)
        usage.input_tokens          = counts["input"]
        usage.output_tokens         = counts["output"]
        usage.cache_read_tokens     = counts["cache_read"]
        usage.cache_creation_tokens = counts["cache_creation"]

    except Exception:
        pass  # 永遠不因 token 擷取失敗而中斷主流程

    return usage


# ─────────────────────────────────────────────
# LangGraph 狀態累計工具
# ─────────────────────────────────────────────

def accumulate_tokens(state: dict, usage: TokenUsage) -> dict:
    """
    將 TokenUsage 累加到 WorldState 的 Token 統計欄位。
    返回要更新到 state 的 dict（供 LangGraph 節點 return 使用）。

    注意：快取讀取（cache_read）表示「使用快取省下的輸入 token」，
    在計費上通常較便宜但仍消耗 token 額度，故計入 session_tokens_used。
    """
    return {
        "session_tokens_used": (
            state.get("session_tokens_used", 0) + usage.total_tokens
        ),
        "session_prompt_tokens": (
            state.get("session_prompt_tokens", 0) + usage.input_tokens
        ),
        "session_completion_tokens": (
            state.get("session_completion_tokens", 0) + usage.output_tokens
        ),
    }


# ─────────────────────────────────────────────
# CLI 格式化工具
# ─────────────────────────────────────────────

def format_token_summary(
    tokens_used: int,
    prompt_tokens: int,
    completion_tokens: int,
    limit: int,
    warn_threshold: int,
) -> str:
    """
    格式化 Token 用量摘要（含 Rich markup），供 CLI 顯示。
    """
    percent = (tokens_used / limit * 100) if limit > 0 else 0
    bar_filled = min(20, int(percent / 5))
    bar_empty = 20 - bar_filled

    if tokens_used >= limit:
        color = "bold red"
        status = "已達上限"
    elif tokens_used >= warn_threshold:
        color = "bold yellow"
        status = "接近上限"
    else:
        color = "green"
        status = "正常"

    bar = f"[{color}]{'█' * bar_filled}[/{color}]{'░' * bar_empty}"
    return (
        f"{bar} [{color}]{tokens_used:,}[/{color}] / {limit:,} tokens  "
        f"({percent:.1f}%)  {status}\n"
        f"[dim]  ↳ Input: {prompt_tokens:,}  |  Output: {completion_tokens:,}[/dim]"
    )
