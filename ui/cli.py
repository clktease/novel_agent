"""
ui/cli.py - Rich 美化命令列介面
提供沉浸式的小說模擬體驗
"""

import os
import time
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.columns import Columns
from rich.rule import Rule
from rich import print as rprint
from rich.live import Live
from rich.spinner import Spinner
from rich.table import Table
from rich.style import Style


console = Console()

# ─────────────────────────────────────────────
# 顏色主題（仿照 SAO 的藍色/金色配色）
# ─────────────────────────────────────────────
COLORS = {
    "桐人": "bold cyan",
    "尤吉歐": "bold green",
    "愛麗絲": "bold yellow",
    "管理者": "bold magenta",
    "貝爾庫利": "bold white",
    "卡迪娜爾": "bold blue",
    "夏達夏": "bold red",
    "貝庫達": "bold dark_red",
    "旁白": "italic dim white",
    "GM": "bold gold1",
    "系統": "dim cyan",
}

FACTION_COLORS = {
    "人界": "bright_cyan",
    "暗黑界": "red",
    "公理教會": "gold1",
    "外來者": "bright_white",
    "中立": "grey70",
}


def clear_screen():
    """清除終端畫面"""
    os.system("cls" if os.name == "nt" else "clear")


def print_title():
    """顯示標題畫面"""
    title = Text()
    title.append("⚔  ", style="bold cyan")
    title.append("刀劍神域", style="bold white")
    title.append(" — ", style="dim")
    title.append("Underworld", style="bold yellow")
    title.append("  ⚔", style="bold cyan")

    subtitle = Text("多 Agent 虛擬世界模擬系統", style="dim white", justify="center")

    console.print()
    console.print(Panel(
        title + "\n" + subtitle,
        border_style="cyan",
        padding=(1, 4),
    ))
    console.print()


def print_arc_intro(arc_config: dict):
    """顯示故事弧介紹"""
    console.print(Rule(f"[bold yellow]{arc_config['name']}[/bold yellow]", style="yellow"))
    console.print()
    console.print(Panel(
        arc_config["description"],
        title="[bold]故事背景[/bold]",
        border_style="dim yellow",
        padding=(0, 2),
    ))
    if arc_config.get("foreshadowing"):
        console.print()
        console.print(f"[italic dim white]{arc_config['foreshadowing']}[/italic dim white]")
    console.print()


def print_scene_update(scene: str, timeline: str, tension: int):
    """顯示場景資訊"""
    tension_bar = "█" * (tension // 10) + "░" * (10 - tension // 10)
    tension_color = "green" if tension < 30 else "yellow" if tension < 60 else "red"

    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("📍 場景", f"[bold white]{scene}[/bold white]")
    table.add_row("🕐 時間", f"[cyan]{timeline}[/cyan]")
    table.add_row("⚡ 世界緊張度", f"[{tension_color}]{tension_bar}[/{tension_color}] {tension}/100")

    console.print(Panel(table, border_style="dim blue", padding=(0, 1)))


def print_narrator(text: str):
    """顯示旁白文字（文學風格）"""
    if not text:
        return
    console.print()
    console.print(Rule(style="dim white"))
    console.print(
        Panel(
            Text(text, style="italic white"),
            border_style="dim white",
            padding=(0, 2),
        )
    )
    console.print()


def print_character_action(action: dict):
    """顯示角色行動/對話"""
    char = action.get("character", "未知")
    action_type = action.get("action_type", "dialogue")
    content = action.get("content", "")
    emotion = action.get("emotion", "")
    inner_thought = action.get("inner_thought", "")

    color = COLORS.get(char, "white")

    if action_type == "dialogue":
        # 對話格式
        console.print()
        console.print(f"[{color}]【{char}】[/{color}] [dim]（{emotion}）[/dim]")
        console.print(f"[white]　「{content}」[/white]")

    elif action_type == "action":
        # 行動格式
        console.print()
        console.print(f"[{color}]【{char}】[/{color}] [dim]做出行動：[/dim]")
        console.print(f"[white]　{content}[/white]")

    elif action_type == "inner_thought":
        # 內心獨白格式（帶有特殊樣式）
        console.print()
        console.print(f"[{color} dim]〔{char} 的內心〕[/{color} dim]")
        console.print(f"[italic dim]{content}[/italic dim]")

    # 顯示內心獨白（如果有且非純內心格式）
    if inner_thought and action_type != "inner_thought":
        console.print(f"[italic dim]　（內心：{inner_thought}）[/italic dim]")


def print_gm_narrative(narrative: str):
    """顯示 GM 旁白（場景設定）"""
    if not narrative:
        return
    console.print()
    console.print(f"[bold gold1]✦ GM[/bold gold1] [dim white]{narrative}[/dim white]")


def print_thinking_spinner(message: str = "思考中..."):
    """顯示 AI 思考中的旋轉圖示"""
    return Live(
        Spinner("dots", text=Text(message, style="dim cyan")),
        console=console,
        refresh_per_second=10,
    )


def print_mode_info(mode: str, player_character: str | None):
    """顯示當前互動模式"""
    mode_names = {
        "simulation": "🎬 純模擬模式",
        "player": f"🎮 玩家模式（扮演 {player_character}）",
        "gm": "🎲 GM 模式",
        "mixed": "🔄 混合模式",
    }
    console.print(f"[dim cyan]模式：{mode_names.get(mode, mode)}[/dim cyan]")


def print_turn_separator(turn: int):
    """顯示回合分隔線"""
    console.print()
    console.print(Rule(f"[dim]回合 {turn}[/dim]", style="dim blue"))


def get_player_input(prompt_text: str = "你的行動/對話") -> str:
    """取得玩家輸入"""
    console.print()
    return Prompt.ask(f"[bold cyan]▶ {prompt_text}[/bold cyan]")


def get_mode_selection() -> tuple[str, str | None]:
    """選擇互動模式"""
    console.print("[bold]請選擇互動模式：[/bold]")
    console.print("  [cyan]1[/cyan] 純模擬模式（GM 全自動推進）")
    console.print("  [cyan]2[/cyan] 玩家模式（你扮演桐人）")
    console.print("  [cyan]3[/cyan] GM 模式（你擔任 GM）")
    console.print("  [cyan]4[/cyan] 混合模式（預設）")

    choice = Prompt.ask("[bold cyan]選擇[/bold cyan]", choices=["1", "2", "3", "4"], default="4")

    mode_map = {
        "1": ("simulation", None),
        "2": ("player", "桐人"),
        "3": ("gm", None),
        "4": ("mixed", None),
    }

    return mode_map[choice]


def print_help():
    """顯示幫助資訊"""
    help_text = Table(show_header=True, header_style="bold cyan")
    help_text.add_column("指令", style="cyan", width=15)
    help_text.add_column("功能")

    help_text.add_row("/help", "顯示此幫助")
    help_text.add_row("/status", "顯示世界狀態")
    help_text.add_row("/skip", "跳過玩家回合（讓 AI 控制）")
    help_text.add_row("/chars", "顯示活躍角色")
    help_text.add_row("/mode", "切換互動模式")
    help_text.add_row("/quit", "結束模擬")

    console.print(Panel(help_text, title="[bold]指令幫助[/bold]", border_style="cyan"))


def print_character_roster(active_characters: list[str]):
    """顯示角色名單"""
    from characters.personas import PERSONA_REGISTRY

    table = Table(show_header=True, header_style="bold")
    table.add_column("角色", style="bold")
    table.add_column("身份")
    table.add_column("陣營")

    for name in active_characters:
        persona = PERSONA_REGISTRY.get(name)
        if persona:
            color = COLORS.get(name, "white")
            faction_color = FACTION_COLORS.get(persona.faction, "white")
            table.add_row(
                f"[{color}]{name}[/{color}]",
                persona.role[:40] + "..." if len(persona.role) > 40 else persona.role,
                f"[{faction_color}]{persona.faction}[/{faction_color}]",
            )

    console.print(Panel(table, title="[bold]當前場景角色[/bold]", border_style="dim"))


def print_world_status(state: dict):
    """顯示完整世界狀態"""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="dim", width=15)
    table.add_column()

    table.add_row("故事弧", state.get("current_arc", "未知"))
    table.add_row("場景", state.get("current_scene", "未知"))
    table.add_row("時間", state.get("timeline", "未知"))
    table.add_row("回合", str(state.get("turn_count", 0)))
    table.add_row("緊張度", f"{state.get('world_tension', 0)}/100")
    table.add_row("活躍角色", ", ".join(state.get("active_characters", [])))
    table.add_row("衝突", ", ".join(state.get("active_conflicts", [])))

    console.print(Panel(table, title="[bold]世界狀態[/bold]", border_style="dim blue"))


def print_token_status(
    tokens_used: int,
    limit: int,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    warn_threshold: int = 80000,
):
    """
    顯示 Token 花費狀態列（用於每回合底部或 /status 指令）
    """
    if limit <= 0:
        return

    percent = tokens_used / limit * 100
    bar_filled = min(20, int(percent / 5))
    bar_empty = 20 - bar_filled

    if tokens_used >= limit:
        color = "bold red"
        status_label = "⛔ 已達上限"
    elif tokens_used >= warn_threshold:
        color = "bold yellow"
        status_label = "⚠️  接近上限"
    else:
        color = "green"
        status_label = "✅ 正常"

    bar = f"[{color}]{'█' * bar_filled}[/{color}][dim]{'░' * bar_empty}[/dim]"

    console.print(
        f"[dim]🔢 Token:[/dim] {bar} "
        f"[{color}]{tokens_used:,}[/{color}][dim]/{limit:,}[/dim] "
        f"({percent:.1f}%)  {status_label}"
    )
    if prompt_tokens or completion_tokens:
        console.print(
            f"[dim]   ↳ Prompt {prompt_tokens:,}  +  Completion {completion_tokens:,}[/dim]"
        )


def print_chapter_end_notice(arc_name: str, end_narrative: str = ""):
    """
    顯示章節結束通知畫面（中止條件 1 觸發時）
    """
    console.print()
    console.print(Rule(style="bold yellow"))
    console.print()
    console.print(Panel(
        f"[bold yellow]✦ {arc_name} — 章節完結 ✦[/bold yellow]",
        border_style="bold yellow",
        padding=(1, 4),
    ))
    if end_narrative:
        console.print()
        console.print(Panel(
            Text(end_narrative, style="italic white"),
            border_style="dim yellow",
            title="[dim]尾聲[/dim]",
            padding=(0, 2),
        ))
    console.print()
    console.print(Rule(style="bold yellow"))
    console.print()


def print_token_limit_notice(tokens_used: int, limit: int):
    """
    顯示 Token 上限達到通知（中止條件 2 觸發時）
    """
    console.print()
    console.print(Panel(
        f"[bold red]⛔ Token 花費已達上限[/bold red]\n\n"
        f"本局共消耗 [bold red]{tokens_used:,}[/bold red] / {limit:,} tokens。\n"
        f"[dim]模擬已自動停止，避免繼續消耗額度。[/dim]",
        border_style="bold red",
        padding=(1, 2),
    ))
    console.print()

