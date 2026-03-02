"""
自选股管理命令
"""
import typer
from rich.console import Console
from rich.table import Table

from aistock.data.repository import WatchlistRepository
from aistock.data.akshare_source import AKShareDataSource

app = typer.Typer()
console = Console()


@app.command()
def add(
    code: str = typer.Argument(..., help="股票代码"),
):
    """
    添加自选股

    示例:
        aistock watchlist add 000001
        aistock watchlist add 00700
    """
    repo = WatchlistRepository()
    data_source = AKShareDataSource()

    # 检查是否已存在
    if repo.get_by_code(code):
        console.print(f"[yellow]股票 {code} 已在自选股列表中[/yellow]")
        return

    # 获取股票信息
    is_hk = code.startswith("0") and len(code) == 5

    try:
        if is_hk:
            stock_info = data_source.get_hk_realtime(code)
        else:
            stock_info = data_source.get_a_realtime(code)

        # 如果获取股票信息失败，仍然添加到自选股（使用代码作为名称）
        if stock_info is None:
            console.print(f"[yellow]警告: 无法获取股票信息，将使用代码作为名称[/yellow]")
            stock_info = {"name": code}

        # 添加到自选股
        repo.add({
            "code": code,
            "name": stock_info.get("name", code),
            "is_hk": is_hk,
        })

        name = stock_info.get("name", code)
        console.print(f"[green]已添加 {name} ({code}) 到自选股[/green]")

    except Exception as e:
        console.print(f"[red]添加失败: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def remove(
    code: str = typer.Argument(..., help="股票代码"),
):
    """
    移除自选股

    示例:
        aistock watchlist remove 000001
    """
    repo = WatchlistRepository()

    stock = repo.get_by_code(code)
    if not stock:
        console.print(f"[yellow]股票 {code} 不在自选股列表中[/yellow]")
        return

    repo.remove(code)
    console.print(f"[green]已从自选股移除 {stock.get('name', '')} ({code})[/green]")


@app.command("list")
def list_all():
    """
    显示自选股列表

    示例:
        aistock watchlist list
    """
    repo = WatchlistRepository()
    watchlist = repo.get_all()

    if not watchlist:
        console.print("[yellow]自选股列表为空[/yellow]")
        return

    table = Table(title="自选股列表")
    table.add_column("序号", style="cyan")
    table.add_column("代码", style="white")
    table.add_column("名称", style="green")
    table.add_column("市场", style="yellow")
    table.add_column("添加时间", style="magenta")

    for i, stock in enumerate(watchlist, 1):
        market = "港股" if stock.get("is_hk") else "A股"
        table.add_row(
            str(i),
            stock.get("code", ""),
            stock.get("name", ""),
            market,
            stock.get("added_at", ""),
        )

    console.print(table)


@app.command()
def clear():
    """
    清空自选股

    示例:
        aistock watchlist clear
    """
    repo = WatchlistRepository()

    count = len(repo.get_all())
    if count == 0:
        console.print("[yellow]自选股列表已为空[/yellow]")
        return

    if typer.confirm(f"确定要清空所有 {count} 只自选股吗？"):
        repo.clear_all()
        console.print("[green]自选股已清空[/green]")
    else:
        console.print("[yellow]已取消[/yellow]")


@app.command()
def refresh():
    """
    刷新自选股价格

    示例:
        aistock watchlist refresh
    """
    repo = WatchlistRepository()
    data_source = AKShareDataSource()

    watchlist = repo.get_all()

    if not watchlist:
        console.print("[yellow]自选股列表为空[/yellow]")
        return

    console.print("[cyan]正在刷新自选股价格...[/cyan]")

    table = Table(title="自选股行情")
    table.add_column("代码", style="cyan")
    table.add_column("名称", style="white")
    table.add_column("最新价", style="green")
    table.add_column("涨跌幅", style="yellow")
    table.add_column("成交量", style="magenta")

    for stock in watchlist:
        code = stock.get("code", "")
        is_hk = stock.get("is_hk", False)

        try:
            if is_hk:
                realtime = data_source.get_hk_realtime(code)
            else:
                realtime = data_source.get_a_realtime(code)

            if realtime:
                change_pct = realtime.get("change_pct", 0)
                if change_pct > 0:
                    change_str = f"[green]+{change_pct:.2f}%[/green]"
                elif change_pct < 0:
                    change_str = f"[red]{change_pct:.2f}%[/red]"
                else:
                    change_str = f"{change_pct:.2f}%"

                table.add_row(
                    code,
                    realtime.get("name", ""),
                    f"{realtime.get('price', 0):.2f}",
                    change_str,
                    f"{realtime.get('volume', 0):,.0f}",
                )

                # 更新存储
                repo.update_price(code, realtime.get("price", 0), change_pct)

        except Exception as e:
            table.add_row(code, stock.get("name", ""), "获取失败", "-", "-")

    console.print(table)
