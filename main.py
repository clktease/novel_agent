"""
main.py - SAO Underworld Multi-Agent Simulation
主入口點，啟動模擬系統

中止條件：
  1. 章節結束：GM 宣告 chapter_ended = True
  2. Token 超限：本局累計花費超過 MAX_TOKENS_PER_SESSION
  3. 用戶手動輸入 /quit 或按 Ctrl+C
"""

import os
import sys
import uuid
from dotenv import load_dotenv

load_dotenv()

from rich.console import Console
from rich.prompt import Confirm

from world.state import create_initial_world_state
from world.lore import get_arc_config
from memory.store import create_memory_store, create_checkpointer, initialize_character_memories
from graph.simulation_graph import build_simulation_graph
from ui.cli import (
    console, clear_screen, print_title, print_arc_intro,
    print_scene_update, print_narrator, print_character_action,
    print_gm_narrative, print_thinking_spinner, print_mode_info,
    print_turn_separator, get_player_input, get_mode_selection,
    print_help, print_character_roster, print_world_status,
    print_token_status, print_chapter_end_notice, print_token_limit_notice,
)
from config import (
    DEFAULT_ARC, InteractionMode,
    MAX_TOKENS_PER_SESSION, TOKEN_WARN_THRESHOLD,
    MAX_AUTO_TURNS_BEFORE_CONFIRM,
)


def check_api_key():
    """檢查 OpenAI API Key 是否設定"""
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or key == "sk-your-openai-api-key-here":
        console.print("[bold red]❌ 錯誤：[/bold red] 請設定 OPENAI_API_KEY")
        console.print("1. 複製 .env.example 為 .env")
        console.print("2. 填入你的 OpenAI API Key")
        console.print("3. 重新執行程式")
        sys.exit(1)


def _print_new_messages(state: dict, last_count: int) -> int:
    """
    只列印自上次之後新增的訊息，避免重複輸出。
    返回更新後的 message 計數。
    """
    messages = state.get("messages", [])
    new_msgs = messages[last_count:]
    for msg in new_msgs:
        if isinstance(msg, dict) and "character" in msg:
            print_character_action(msg)
    return len(messages)


def run_simulation():
    """主模擬循環"""
    # ── 初始化 ────────────────────────────────
    clear_screen()
    print_title()

    check_api_key()

    # 選擇互動模式
    mode, player_character = get_mode_selection()

    console.print()
    console.print("[dim]正在初始化世界...[/dim]")

    # 建立記憶和狀態
    store = create_memory_store()
    checkpointer = create_checkpointer()

    console.print("[dim]載入角色 Persona...[/dim]")
    initialize_character_memories(store)

    # 建立圖
    console.print("[dim]編譯模擬圖...[/dim]")
    graph = build_simulation_graph(checkpointer, store)

    # 建立初始世界狀態
    initial_state = create_initial_world_state(arc=DEFAULT_ARC, mode=mode)
    if player_character:
        initial_state["player_character"] = player_character

    # 設定 Arc 配置
    arc_config = get_arc_config(DEFAULT_ARC)

    # 產生唯一 thread_id（每次模擬一個 session）
    thread_id = str(uuid.uuid4())
    run_config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # 顯示故事弧介紹
    clear_screen()
    print_title()
    print_arc_intro(arc_config)
    print_mode_info(mode, player_character)

    # 顯示角色名單
    print_character_roster(initial_state["active_characters"])

    console.print()
    if not Confirm.ask("[bold cyan]準備好開始模擬了嗎？[/bold cyan]", default=True):
        console.print("[dim]已取消。[/dim]")
        return

    console.print()
    console.print("[bold green]▶ 模擬開始！[/bold green]")
    console.print()

    # 設定初始場景描述
    initial_state["scene_description"] = arc_config.get("foreshadowing", "")

    # ── 主模擬循環 ────────────────────────────
    current_state = initial_state
    last_printed_message_count = 0   # 追蹤已列印的訊息數，避免重複輸出
    token_warned = False              # 是否已顯示過 Token 警告

    stop_reason = None  # "chapter_end" | "token_limit" | "user_quit" | "keyboard"

    try:
        while current_state.get("simulation_running", True):
            turn = current_state.get("turn_count", 0)

            # 準備本次 invoke 的 input state，避免具有 reducer 的欄位（如 messages, recent_events）重複累加與無限膨脹
            if turn == 0:
                graph_input = current_state
            else:
                graph_input = dict(current_state)
                graph_input.pop("messages", None)
                graph_input.pop("recent_events", None)

            # 準備本次 invoke 的 config
            run_cfg = dict(run_config)

            # 顯示思考動畫（單步執行，每次只跑一個節點）
            with print_thinking_spinner("世界運轉中..."):
                result = graph.invoke(graph_input, run_cfg)

            # 更新當前狀態
            current_state = result

            # ── Token 統計 ──────────────────────
            tokens_used = current_state.get("session_tokens_used", 0)
            prompt_tokens = current_state.get("session_prompt_tokens", 0)
            completion_tokens = current_state.get("session_completion_tokens", 0)

            # ── 顯示輸出 ─────────────────────────
            # 顯示回合分隔線
            new_turn = current_state.get("turn_count", 0)
            if new_turn > 0 and new_turn != turn and new_turn % 3 == 0:
                print_turn_separator(new_turn)

            # 顯示場景更新（只在有新場景描述時）
            if current_state.get("scene_description"):
                print_scene_update(
                    current_state.get("current_scene", ""),
                    current_state.get("timeline", ""),
                    current_state.get("world_tension", 0),
                )
                current_state["scene_description"] = ""   # 列印後清空，避免重複

            # 顯示 GM 旁白（只在有新旁白時）
            if current_state.get("narrative_output"):
                print_gm_narrative(current_state["narrative_output"])
                current_state["narrative_output"] = ""   # 列印後清空

            # 顯示旁白 Agent 整合的文學描述
            if current_state.get("narrator_output"):
                print_narrator(current_state["narrator_output"])
                current_state["narrator_output"] = ""    # 列印後清空

            # 顯示新增的角色訊息（增量列印）
            last_printed_message_count = _print_new_messages(
                current_state, last_printed_message_count
            )

            # ── Token 狀態顯示 ────────────────────
            # 80% 警告（只顯示一次）
            if not token_warned and tokens_used >= TOKEN_WARN_THRESHOLD:
                token_warned = True
                console.print()
                print_token_status(
                    tokens_used, MAX_TOKENS_PER_SESSION,
                    prompt_tokens, completion_tokens,
                    TOKEN_WARN_THRESHOLD,
                )
                console.print()

            # ── 中止條件 1：章節結束 ──────────────
            if current_state.get("chapter_ended", False):
                stop_reason = "chapter_end"
                break

            # ── 中止條件 2：Token 超限 ────────────
            if tokens_used >= MAX_TOKENS_PER_SESSION:
                stop_reason = "token_limit"
                break

            # ── 玩家輸入處理 ──────────────────────
            if current_state.get("waiting_for_player"):
                console.print()
                raw_input = get_player_input("你的行動（輸入 /help 查看指令）")

                if raw_input.startswith("/"):
                    cmd = raw_input.lower().strip()

                    if cmd == "/quit":
                        stop_reason = "user_quit"
                        break
                    elif cmd == "/help":
                        print_help()
                        continue
                    elif cmd == "/status":
                        print_world_status(current_state)
                        print_token_status(
                            tokens_used, MAX_TOKENS_PER_SESSION,
                            prompt_tokens, completion_tokens,
                            TOKEN_WARN_THRESHOLD,
                        )
                        continue
                    elif cmd == "/chars":
                        print_character_roster(current_state.get("active_characters", []))
                        continue
                    elif cmd == "/skip":
                        # 跳過玩家回合：清空 waiting_for_player，讓 AI 控制
                        current_state["waiting_for_player"] = False
                        current_state["player_input"] = None
                        continue
                    elif cmd == "/tokens":
                        print_token_status(
                            tokens_used, MAX_TOKENS_PER_SESSION,
                            prompt_tokens, completion_tokens,
                            TOKEN_WARN_THRESHOLD,
                        )
                        continue
                    else:
                        console.print(f"[red]未知指令：{raw_input}[/red]")
                        continue
                else:
                    # 將玩家輸入存入 state，entry_router 會偵測並分流到 character 節點
                    current_state["player_input"] = raw_input
                    current_state["waiting_for_player"] = False

            # ── 純模擬模式下的暫停 ────────────────
            elif mode == InteractionMode.SIMULATION:
                current_turn = current_state.get("turn_count", 0)
                if current_turn > 0 and current_turn % MAX_AUTO_TURNS_BEFORE_CONFIRM == 0:
                    console.print()
                    # 顯示目前 Token 花費
                    print_token_status(
                        tokens_used, MAX_TOKENS_PER_SESSION,
                        prompt_tokens, completion_tokens,
                        TOKEN_WARN_THRESHOLD,
                    )
                    console.print()
                    if not Confirm.ask(
                        f"[dim cyan]已完成 {current_turn} 回合，繼續模擬？[/dim cyan]",
                        default=True,
                    ):
                        stop_reason = "user_quit"
                        break

    except KeyboardInterrupt:
        stop_reason = "keyboard"
        console.print()
        console.print("[dim]模擬已中斷（Ctrl+C）。[/dim]")

    finally:
        # ── 模擬結束摘要 ─────────────────────────
        tokens_used = current_state.get("session_tokens_used", 0)
        prompt_tokens = current_state.get("session_prompt_tokens", 0)
        completion_tokens = current_state.get("session_completion_tokens", 0)
        final_turn = current_state.get("turn_count", 0)

        console.print()

        # 顯示中止原因
        if stop_reason == "chapter_end":
            print_chapter_end_notice(
                arc_config.get("name", "未知章節"),
                current_state.get("chapter_end_narrative", ""),
            )
        elif stop_reason == "token_limit":
            print_token_limit_notice(tokens_used, MAX_TOKENS_PER_SESSION)

        # 顯示最終摘要
        console.print("[bold cyan]══ 模擬結束 ══[/bold cyan]")
        console.print(f"[dim]共 {final_turn} 回合 ｜ Thread ID: {thread_id}[/dim]")
        console.print()

        # 最終 Token 花費報告
        console.print("[bold]📊 本局 Token 花費摘要[/bold]")
        print_token_status(
            tokens_used, MAX_TOKENS_PER_SESSION,
            prompt_tokens, completion_tokens,
            TOKEN_WARN_THRESHOLD,
        )
        console.print()


if __name__ == "__main__":
    run_simulation()
