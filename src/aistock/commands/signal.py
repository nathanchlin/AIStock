"""
买卖信号命令
"""
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from aistock.core.signal_gen import SignalGenerator
from aistock.data.akshare_source import AKShareDataSource

app = typer.Typer()
console = Console()


@app.command()
def stock(
    code: str = typer.Argument(..., help="股票代码"),
    position: float = typer.Option(0, "--position", "-p", help="当前持仓比例(0-100)"),
):
    """
    生成买卖信号

    根据综合分析生成具体的买卖建议和仓位管理策略

    示例:
        aistock signal stock 000001
        aistock signal stock 000001 --position 30
    """
    data_source = AKShareDataSource()
    signal_gen = SignalGenerator(data_source)

    try:
        # 判断是港股还是A股
        is_hk = code.startswith("0") and len(code) == 5

        # 生成信号
        signal = signal_gen.generate(code, is_hk=is_hk, current_position=position)

        if signal is None:
            console.print(f"[red]无法生成信号: {code}[/red]")
            raise typer.Exit(1)

        # 显示信号
        _display_signal(signal)

    except Exception as e:
        console.print(f"[red]信号生成失败: {e}[/red]")
        raise typer.Exit(1)


def _display_signal(signal: dict):
    """显示信号"""
    stock_info = signal.get("stock_info", {})

    # 信号面板
    action = signal.get("action", "持有")
    action_color = _get_action_color(action)
    confidence = signal.get("confidence", 0)

    console.print(Panel(
        f"[bold]{stock_info.get('name', '')}[/bold] ({stock_info.get('code', '')})\n\n"
        f"操作建议: [{action_color}]{action}[/{action_color}]\n"
        f"信心指数: {confidence:.0f}%",
        title="交易信号",
        border_style=action_color,
    ))

    # 具体建议
    table = Table(title="操作建议")
    table.add_column("项目", style="cyan")
    table.add_column("建议", style="green")

    suggestions = signal.get("suggestions", {})
    for key, value in suggestions.items():
        table.add_row(key, str(value))

    console.print(table)

    # 风险提示
    risk = signal.get("risk_warning", "")
    if risk:
        console.print(f"\n[yellow]风险提示: {risk}[/yellow]")

    # 止盈止损
    stop_levels = signal.get("stop_levels", {})
    if stop_levels:
        console.print("\n[bold]止盈止损位[/bold]")
        stop_table = Table()
        stop_table.add_column("类型", style="cyan")
        stop_table.add_column("价格", style="yellow")
        stop_table.add_column("幅度", style="magenta")

        for key, value in stop_levels.items():
            stop_table.add_row(
                key,
                f"{value.get('price', 0):.2f}",
                f"{value.get('pct', 0):.2f}%",
            )

        console.print(stop_table)


def _get_action_color(action: str) -> str:
    """根据操作返回颜色"""
    if "买入" in action:
        return "green"
    elif "卖出" in action or "减仓" in action:
        return "red"
    else:
        return "yellow"


@app.command()
def batch(
    codes: str = typer.Argument(..., help="股票代码列表，逗号分隔"),
):
    """
    批量生成信号

    示例:
        aistock signal batch "000001,000002,600000"
    """
    code_list = [c.strip() for c in codes.split(",")]
    data_source = AKShareDataSource()
    signal_gen = SignalGenerator(data_source)

    table = Table(title="批量信号")
    table.add_column("代码", style="cyan")
    table.add_column("名称", style="white")
    table.add_column("信号", style="green")
    table.add_column("综合得分", style="yellow")
    table.add_column("建议仓位", style="magenta")

    try:
        for code in code_list:
            is_hk = code.startswith("0") and len(code) == 5
            signal = signal_gen.generate(code, is_hk=is_hk)

            if signal:
                stock_info = signal.get("stock_info", {})
                action = signal.get("action", "持有")
                score = signal.get("score", 0)
                position = signal.get("suggestions", {}).get("建议仓位", "-")

                action_color = _get_action_color(action)

                table.add_row(
                    code,
                    stock_info.get("name", ""),
                    f"[{action_color}]{action}[/{action_color}]",
                    f"{score:.1f}",
                    str(position),
                )
            else:
                table.add_row(code, "-", "获取失败", "-", "-")

        console.print(table)

    except Exception as e:
        console.print(f"[red]批量信号生成失败: {e}[/red]")
        raise typer.Exit(1)
