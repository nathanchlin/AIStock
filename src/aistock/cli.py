"""
CLI入口模块
"""
import sys
import os

# 设置Windows控制台编码为UTF-8
if sys.platform == 'win32':
    import locale
    try:
        # 尝试设置控制台为UTF-8模式
        os.system('chcp 65001 >nul 2>&1')
        # 设置Python输出编码
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
        if hasattr(sys.stderr, 'reconfigure'):
            sys.stderr.reconfigure(encoding='utf-8')
        locale.setlocale(locale.LC_ALL, 'zh_CN.UTF-8')
    except Exception:
        pass

import typer
from rich.console import Console

from aistock.commands import quote, analyze, signal, monitor, watchlist

from rich.console import Console

# 强制设置rich控制台为UTF-8编码
console = Console(force_terminal=True)

app = typer.Typer(
    name="aistock",
    help="A股/港股股票分析CLI工具 - 提供行情查询、技术分析、买卖信号和实时监控功能",
    add_completion=False,
)

# 注册子命令
app.add_typer(quote.app, name="quote", help="查询股票行情")
app.add_typer(analyze.app, name="analyze", help="综合分析股票")
app.add_typer(signal.app, name="signal", help="生成买卖信号")
app.add_typer(monitor.app, name="monitor", help="实时监控")
app.add_typer(watchlist.app, name="watchlist", help="管理自选股")


@app.command()
def version():
    """显示版本信息"""
    from aistock import __version__
    console.print(f"[bold green]AIStock[/bold green] 版本: {__version__}")


if __name__ == "__main__":
    app()
