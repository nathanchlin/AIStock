"""
股票数据模型
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class StockPrice:
    """股票价格数据"""
    code: str
    name: str
    price: float
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float
    change: float = 0.0
    change_pct: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "price": self.price,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "amount": self.amount,
            "change": self.change,
            "change_pct": self.change_pct,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


@dataclass
class Stock:
    """股票基本信息"""
    code: str
    name: str
    market: str  # "A" 或 "HK"
    industry: Optional[str] = None
    sector: Optional[str] = None

    # 基本面数据
    pe: Optional[float] = None
    pb: Optional[float] = None
    roe: Optional[float] = None
    total_market_value: Optional[float] = None
    circulating_market_value: Optional[float] = None

    # 最新价格
    last_price: Optional[StockPrice] = None

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "market": self.market,
            "industry": self.industry,
            "sector": self.sector,
            "pe": self.pe,
            "pb": self.pb,
            "roe": self.roe,
            "total_market_value": self.total_market_value,
            "circulating_market_value": self.circulating_market_value,
            "last_price": self.last_price.to_dict() if self.last_price else None,
        }
