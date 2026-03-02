"""
信号数据模型
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class SignalType(Enum):
    """信号类型"""
    STRONG_BUY = "强烈买入"
    BUY = "买入"
    HOLD = "持有"
    REDUCE = "减仓"
    SELL = "卖出"


@dataclass
class Signal:
    """交易信号"""
    code: str
    name: str
    signal_type: SignalType
    score: float
    confidence: float  # 0-100

    # 建议操作
    action: str = ""
    suggested_position: float = 0.0  # 建议仓位比例

    # 止盈止损
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

    # 详细信息
    tech_score: float = 0.0
    fundamental_score: float = 0.0
    flow_score: float = 0.0

    # 原因说明
    reasons: list = field(default_factory=list)

    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "signal_type": self.signal_type.value,
            "score": self.score,
            "confidence": self.confidence,
            "action": self.action,
            "suggested_position": self.suggested_position,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "tech_score": self.tech_score,
            "fundamental_score": self.fundamental_score,
            "flow_score": self.flow_score,
            "reasons": self.reasons,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
