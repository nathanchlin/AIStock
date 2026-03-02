"""
行情查询命令
"""
import typer
from rich.console import Console
from rich.table import Table

from aistock.data.akshare_source import AKShareDataSource

app = typer.Typer()
console = Console()


@app.command()
def stock(
    code: str = typer.Argument(..., help="股票代码，如 000001 或 000001.SZ"),
    history: bool = typer.Option(False, "--history", "-h", help="显示历史数据"),
    days: int = typer.Option(30, "--days", "-d", help="历史数据天数"),
):
    """
    查询股票实时行情

    示例:
        aistock quote stock 000001
        aistock quote stock 00700  # 港股
        aistock quote stock 000001 --history --days 60
    """
    data_source = AKShareDataSource()

    # 判断是港股还是A股
    is_hk = code.startswith("0") and len(code) == 5

    try:
        if is_hk:
            realtime_data = data_source.get_hk_realtime(code)
        else:
            realtime_data = data_source.get_a_realtime(code)

        if realtime_data is None:
            console.print(f"[red]未找到股票代码: {code}[/red]")
            raise typer.Exit(1)

        # 显示实时行情
        _display_realtime(realtime_data, is_hk)

        if history:
            if is_hk:
                hist_data = data_source.get_hk_history(code, days)
            else:
                hist_data = data_source.get_a_history(code, days)

            if hist_data is not None:
                _display_history(hist_data[-10:])  # 显示最近10天

    except Exception as e:
        console.print(f"[red]查询失败: {e}[/red]")
        raise typer.Exit(1)


def _display_realtime(data: dict, is_hk: bool = False):
    """显示实时行情"""
    table = Table(title="实时行情")
    table.add_column("项目", style="cyan")
    table.add_column("数值", style="green")

    if is_hk:
        rows = [
            ("股票代码", data.get("code", "")),
            ("股票名称", data.get("name", "")),
            ("最新价", f"{data.get('price', 0):.3f}"),
            ("涨跌额", f"{data.get('change', 0):.3f}"),
            ("涨跌幅", f"{data.get('change_pct', 0):.2f}%"),
            ("今开", f"{data.get('open', 0):.3f}"),
            ("最高", f"{data.get('high', 0):.3f}"),
            ("最低", f"{data.get('low', 0):.3f}"),
            ("成交量", f"{data.get('volume', 0):,.0f}"),
            ("成交额", f"{data.get('amount', 0):,.0f}"),
        ]
    else:
        rows = [
            ("股票代码", data.get("code", "")),
            ("股票名称", data.get("name", "")),
            ("最新价", f"{data.get('price', 0):.2f}"),
            ("涨跌额", f"{data.get('change', 0):.2f}"),
            ("涨跌幅", f"{data.get('change_pct', 0):.2f}%"),
            ("今开", f"{data.get('open', 0):.2f}"),
            ("最高", f"{data.get('high', 0):.2f}"),
            ("最低", f"{data.get('low', 0):.2f}"),
            ("成交量", f"{data.get('volume', 0):,.0f}"),
            ("成交额", f"{data.get('amount', 0):,.0f}"),
        ]

    for row in rows:
        table.add_row(*row)

    console.print(table)


def _display_history(data: list):
    """显示历史数据"""
    table = Table(title="历史行情（最近10个交易日）")
    table.add_column("日期", style="cyan")
    table.add_column("开盘", style="yellow")
    table.add_column("最高", style="green")
    table.add_column("最低", style="red")
    table.add_column("收盘", style="blue")
    table.add_column("成交量", style="magenta")

    for item in data:
        table.add_row(
            str(item.get("date", "")),
            f"{item.get('open', 0):.2f}",
            f"{item.get('high', 0):.2f}",
            f"{item.get('low', 0):.2f}",
            f"{item.get('close', 0):.2f}",
            f"{item.get('volume', 0):,.0f}",
        )

    console.print(table)


@app.command()
def search(
    keyword: str = typer.Argument(..., help="股票名称或代码关键词"),
):
    """
    搜索股票

    示例:
        aistock quote search 平安
        aistock quote search 000001
    """
    data_source = AKShareDataSource()

    try:
        results = data_source.search_stock(keyword)

        if not results:
            console.print(f"[yellow]未找到包含 '{keyword}' 的股票[/yellow]")
            return

        table = Table(title=f"搜索结果: {keyword}")
        table.add_column("代码", style="cyan")
        table.add_column("名称", style="green")
        table.add_column("最新价", style="yellow")
        table.add_column("涨跌幅", style="magenta")

        for item in results[:20]:  # 最多显示20条
            change_pct = item.get("change_pct", 0)
            color = "red" if change_pct < 0 else "green"
            table.add_row(
                item.get("code", ""),
                item.get("name", ""),
                f"{item.get('price', 0):.2f}",
                f"[{color}]{change_pct:.2f}%[/{color}]",
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]搜索失败: {e}[/red]")
        raise typer.Exit(1)
