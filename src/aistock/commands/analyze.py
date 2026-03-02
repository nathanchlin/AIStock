"""
综合分析命令
"""
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from aistock.core.analyzer import Analyzer
from aistock.data.akshare_source import AKShareDataSource

app = typer.Typer()
console = Console()


@app.command()
def stock(
    code: str = typer.Argument(..., help="股票代码"),
    detail: bool = typer.Option(False, "--detail", "-d", help="显示详细分析"),
):
    """
    综合分析股票

    包含技术面、基本面、资金面的综合评分

    示例:
        aistock analyze stock 000001
        aistock analyze stock 00700 --detail
    """
    data_source = AKShareDataSource()
    analyzer = Analyzer(data_source)

    try:
        # 判断是港股还是A股
        is_hk = code.startswith("0") and len(code) == 5

        # 获取分析结果
        result = analyzer.analyze(code, is_hk=is_hk)

        if result is None:
            console.print(f"[red]无法分析股票: {code}[/red]")
            raise typer.Exit(1)

        # 显示分析结果
        _display_analysis(result, detail)

    except Exception as e:
        console.print(f"[red]分析失败: {e}[/red]")
        raise typer.Exit(1)


def _display_analysis(result: dict, detail: bool = False):
    """显示分析结果"""
    stock_info = result.get("stock_info", {})
    scores = result.get("scores", {})

    # 总评分面板
    total_score = scores.get("total", 0)
    signal = scores.get("signal", "持有")
    color = _get_score_color(total_score)

    console.print(Panel(
        f"[bold]{stock_info.get('name', '')}[/bold] ({stock_info.get('code', '')})\n\n"
        f"综合评分: [{color}]{total_score:.1f}[/{color}]\n"
        f"建议操作: [bold]{signal}[/bold]",
        title="股票分析报告",
        border_style=color,
    ))

    # 评分详情表
    table = Table(title="评分详情")
    table.add_column("维度", style="cyan")
    table.add_column("得分", style="green")
    table.add_column("权重", style="yellow")
    table.add_column("说明", style="white")

    # 技术面
    tech_score = scores.get("tech", {}).get("score", 0)
    tech_desc = scores.get("tech", {}).get("description", "")
    table.add_row("技术面", f"{tech_score:.1f}", "40%", tech_desc)

    # 基本面
    fund_score = scores.get("fundamental", {}).get("score", 0)
    fund_desc = scores.get("fundamental", {}).get("description", "")
    table.add_row("基本面", f"{fund_score:.1f}", "30%", fund_desc)

    # 资金面
    flow_score = scores.get("flow", {}).get("score", 0)
    flow_desc = scores.get("flow", {}).get("description", "")
    table.add_row("资金面", f"{flow_score:.1f}", "30%", flow_desc)

    console.print(table)

    # 详细分析
    if detail:
        _display_detail_analysis(result)


def _display_detail_analysis(result: dict):
    """显示详细分析"""
    scores = result.get("scores", {})

    # 技术指标详情
    tech = scores.get("tech", {})
    if tech:
        console.print("\n[bold]技术指标详情[/bold]")

        tech_table = Table()
        tech_table.add_column("指标", style="cyan")
        tech_table.add_column("数值", style="green")
        tech_table.add_column("信号", style="yellow")

        indicators = tech.get("indicators", {})
        for name, value in indicators.items():
            signal = value.get("signal", "中性")
            tech_table.add_row(
                name,
                str(value.get("value", "")),
                signal,
            )

        console.print(tech_table)

    # 资金流向详情
    flow = scores.get("flow", {})
    if flow:
        console.print("\n[bold]资金流向详情[/bold]")

        flow_table = Table()
        flow_table.add_column("类型", style="cyan")
        flow_table.add_column("金额（万元）", style="green")

        flow_data = flow.get("data", {})
        for name, value in flow_data.items():
            flow_table.add_row(name, f"{value:,.2f}")

        console.print(flow_table)


def _get_score_color(score: float) -> str:
    """根据分数返回颜色"""
    if score >= 70:
        return "green"
    elif score >= 50:
        return "yellow"
    else:
        return "red"
