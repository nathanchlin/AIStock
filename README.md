# AIStock - A股/港股股票分析CLI工具

A股/港股股票分析命令行工具，提供行情查询、技术分析、买卖信号和实时监控功能。

## 功能特性

- **行情查询** - A股/港股实时行情、历史K线、股票搜索
- **综合分析** - 技术面、基本面、资金面多维度评分
- **买卖信号** - 根据综合评分生成买卖建议和仓位管理策略
- **自选股管理** - SQLite本地存储自选股列表
- **实时监控** - 定时扫描、异动检测、桌面通知

## 安装

```bash
pip install -e .
```

或者

```bash
pip install akshare pandas pandas-ta typer rich schedule plyer pyyaml
```

## 使用方法

### 查看帮助

```bash
aistock --help
```

### 行情查询

```bash
# A股实时行情
aistock quote stock 000001

# 港股实时行情
aistock quote stock 00700

# 搜索股票
aistock quote search 平安
```

### 综合分析

```bash
# 分析A股
aistock analyze stock 000001

# 分析港股
aistock analyze stock 00700

# 显示详细分析
aistock analyze stock 000001 --detail
```

### 买卖信号

```bash
# 生成买卖信号
aistock signal stock 000001

# 批量信号
aistock signal batch "000001,000002,600000"
```

### 自选股管理

```bash
# 添加自选股
aistock watchlist add 000001

# 查看自选股列表
aistock watchlist list

# 刷新自选股价格
aistock watchlist refresh

# 移除自选股
aistock watchlist remove 000001

# 清空自选股
aistock watchlist clear
```

### 实时监控

```bash
# 启动监控（默认60秒间隔）
aistock monitor start

# 自定义扫描间隔
aistock monitor start --interval 30

# 禁用桌面通知
aistock monitor start --no-notify

# 查看异动记录
aistock monitor alerts

# 清除异动记录
aistock monitor clear
```

## 综合评分模型

工具从三个维度对股票进行综合评分：

| 维度 | 权重 | 指标 |
|------|------|------|
| 技术面 | 40% | MACD、RSI、KDJ、均线、布林带 |
| 基本面 | 30% | ROE、毛利率、净利率、负债率 |
| 资金面 | 30% | 主力净流入、散户流向、成交量 |

## 买卖信号规则

| 综合得分 | 信号 | 建议操作 |
|---------|------|---------|
| >80 | 强烈买入 | 可建仓30% |
| 70-80 | 买入 | 可建仓20% |
| 50-70 | 持有 | 观望 |
| 30-50 | 减仓 | 减少30%仓位 |
| <30 | 卖出 | 清仓 |

## 项目结构

```
AIStock/
├── pyproject.toml           # 项目配置
├── requirements.txt         # 依赖列表
├── config.yaml              # 用户配置
└── src/
    └── aistock/
        ├── cli.py           # CLI入口
        ├── commands/        # 子命令
        │   ├── quote.py     # 行情查询
        │   ├── analyze.py   # 综合分析
        │   ├── signal.py    # 买卖信号
        │   ├── monitor.py   # 实时监控
        │   └── watchlist.py # 自选股管理
        ├── core/            # 核心逻辑
        │   ├── analyzer.py  # 综合分析器
        │   ├── signal_gen.py# 信号生成器
        │   └── monitor.py   # 监控引擎
        ├── data/            # 数据层
        │   ├── akshare_source.py  # 数据源
        │   └── repository.py      # 数据存储
        └── models/          # 数据模型
            ├── stock.py
            └── signal.py
```

## 技术栈

| 模块 | 库 | 用途 |
|------|-----|------|
| 数据获取 | akshare | A股/港股免费数据源 |
| 技术分析 | pandas-ta | MACD/RSI/KDJ/布林带等指标 |
| CLI框架 | typer + rich | 命令行交互和美化输出 |
| 定时任务 | schedule | 监控调度 |
| 桌面通知 | plyer | 跨平台通知 |
| 数据存储 | sqlite3 | 本地缓存和自选股 |

## 配置

编辑 `config.yaml` 文件可以自定义以下配置：

```yaml
# 数据源配置
data:
  cache_expire: 300  # 缓存过期时间（秒）

# 监控配置
monitor:
  interval: 60  # 扫描间隔（秒）
  price_change_threshold: 3.0  # 涨跌幅异动阈值（%）
  volume_threshold: 2.0  # 成交量异动阈值（倍）
  enable_notification: true  # 是否启用桌面通知

# 分析配置
analysis:
  tech_weight: 0.4  # 技术面权重
  fund_weight: 0.3  # 基本面权重
  flow_weight: 0.3  # 资金面权重
```

## 注意事项

1. 本工具仅供学习和参考，不构成投资建议
2. 数据来源为东方财富等公开API，可能存在延迟或错误
3. 网络不稳定时会自动使用模拟数据进行演示
4. Windows控制台可能存在中文乱码问题，不影响功能使用

## License

MIT
