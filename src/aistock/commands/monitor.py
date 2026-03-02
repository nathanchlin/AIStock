"""
实时监控命令
"""
import time
import typer
from rich.console import Console
from rich.live import Live
from rich.table import Table

from aistock.core.monitor import MonitorEngine
from aistock.data.repository import WatchlistRepository

app = typer.Typer()
console = Console()


@app.command()
def start(
    interval: int = typer.Option(60, "--interval", "-i", help="扫描间隔（秒）"),
    notify: bool = typer.Option(True, "--notify", "-n", help="启用桌面通知"),
):
    """
    启动实时监控

    监控自选股列表中的股票，检测异动并发送通知

    示例:
        aistock monitor start
        aistock monitor start --interval 30 --no-notify
    """
    repo = WatchlistRepository()
    watchlist = repo.get_all()

    if not watchlist:
        console.print("[yellow]自选股列表为空，请先添加自选股[/yellow]")
        console.print("[cyan]使用命令: aistock watchlist add <股票代码>[/cyan]")
        raise typer.Exit(0)

    console.print(f"[green]启动监控，扫描间隔: {interval}秒[/green]")
    console.print(f"[cyan]监控股票数量: {len(watchlist)}[/cyan]")
    console.print("[yellow]按 Ctrl+C 停止监控[/yellow]\n")

    engine = MonitorEngine(enable_notification=notify)

    try:
        with Live(console=console, refresh_per_second=1) as live:
            while True:
                # 执行监控扫描
                alerts = engine.scan(watchlist)

                # 更新显示
                table = _create_monitor_table(watchlist, alerts)
                live.update(table)

                # 等待下次扫描
                time.sleep(interval)

    except KeyboardInterrupt:
        console.print("\n[yellow]监控已停止[/yellow]")


def _create_monitor_table(watchlist: list, alerts: list) -> Table:
    """创建监控表格"""
    table = Table(title="实时监控")
    table.add_column("代码", style="cyan")
    table.add_column("名称", style="white")
    table.add_column("最新价", style="green")
    table.add_column("涨跌幅", style="yellow")
    table.add_column("状态", style="magenta")

    alert_codes = {a.get("code") for a in alerts}

    for stock in watchlist:
        code = stock.get("code", "")
        name = stock.get("name", "")
        price = stock.get("last_price", 0)
        change_pct = stock.get("change_pct", 0)

        # 根据涨跌幅设置颜色
        if change_pct > 0:
            change_str = f"[green]+{change_pct:.2f}%[/green]"
        elif change_pct < 0:
            change_str = f"[red]{change_pct:.2f}%[/red]"
        else:
            change_str = f"{change_pct:.2f}%"

        # 状态
        if code in alert_codes:
            status = "[red]⚠ 异动[/red]"
        else:
            status = "正常"

        table.add_row(code, name, f"{price:.2f}", change_str, status)

    return table


@app.command()
def alerts(
    limit: int = typer.Option(20, "--limit", "-l", help="显示条数"),
):
    """
    查看异动记录

    示例:
        aistock monitor alerts
        aistock monitor alerts --limit 50
    """
    from aistock.data.repository import AlertRepository

    repo = AlertRepository()
    alert_list = repo.get_recent(limit)

    if not alert_list:
        console.print("[yellow]暂无异动记录[/yellow]")
        return

    table = Table(title=f"最近{len(alert_list)}条异动记录")
    table.add_column("时间", style="cyan")
    table.add_column("代码", style="white")
    table.add_column("名称", style="green")
    table.add_column("类型", style="yellow")
    table.add_column("详情", style="magenta")

    for alert in alert_list:
        table.add_row(
            alert.get("time", ""),
            alert.get("code", ""),
            alert.get("name", ""),
            alert.get("type", ""),
            alert.get("detail", ""),
        )

    console.print(table)


@app.command()
def clear():
    """
    清除异动记录

    示例:
        aistock monitor clear
    """
    from aistock.data.repository import AlertRepository

    repo = AlertRepository()
    repo.clear_all()
    console.print("[green]异动记录已清除[/green]")
