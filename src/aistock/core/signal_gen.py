"""
信号生成器
"""
import logging
from typing import Optional, Dict, Any

from aistock.core.analyzer import Analyzer
from aistock.data.akshare_source import AKShareDataSource

logger = logging.getLogger(__name__)


class SignalGenerator:
    """信号生成器"""

    # 仓位建议阈值
    STRONG_BUY_POSITION = 0.30  # 强烈买入建议仓位
    BUY_POSITION = 0.20  # 买入建议仓位
    REDUCE_POSITION = 0.30  # 减仓建议减少的仓位

    # 止损止盈比例
    STOP_LOSS_RATIO = 0.08  # 止损比例 8%
    TAKE_PROFIT_RATIO = 0.15  # 止盈比例 15%

    def __init__(self, data_source: AKShareDataSource):
        self.data_source = data_source
        self.analyzer = Analyzer(data_source)

    def generate(
        self,
        code: str,
        is_hk: bool = False,
        current_position: float = 0,
    ) -> Optional[Dict[str, Any]]:
        """
        生成交易信号

        Args:
            code: 股票代码
            is_hk: 是否港股
            current_position: 当前持仓比例 (0-100)

        Returns:
            信号字典
        """
        try:
            # 获取分析结果
            analysis = self.analyzer.analyze(code, is_hk)

            if not analysis:
                return None

            scores = analysis.get("scores", {})
            stock_info = analysis.get("stock_info", {})
            total_score = scores.get("total", 0)

            # 生成操作建议
            action, confidence = self._generate_action(total_score, current_position)

            # 生成仓位建议
            suggestions = self._generate_suggestions(
                total_score, current_position, stock_info.get("price", 0)
            )

            # 计算止盈止损位
            stop_levels = self._calculate_stop_levels(stock_info.get("price", 0))

            # 生成风险提示
            risk_warning = self._generate_risk_warning(scores)

            return {
                "code": code,
                "stock_info": stock_info,
                "score": total_score,
                "action": action,
                "confidence": confidence,
                "suggestions": suggestions,
                "stop_levels": stop_levels,
                "risk_warning": risk_warning,
                "analysis": analysis,
            }

        except Exception as e:
            logger.error(f"生成信号失败: {e}")
            return None

    def _generate_action(self, score: float, current_position: float) -> tuple:
        """生成操作建议"""
        if score >= 80:
            if current_position < 30:
                return "强烈买入", 90
            else:
                return "持有观望", 70
        elif score >= 70:
            if current_position < 50:
                return "买入", 75
            else:
                return "持有观望", 65
        elif score >= 50:
            return "持有", 50
        elif score >= 30:
            if current_position > 30:
                return "减仓", 70
            else:
                return "持有观望", 55
        else:
            if current_position > 0:
                return "卖出", 85
            else:
                return "观望", 60

    def _generate_suggestions(
        self,
        score: float,
        current_position: float,
        price: float,
    ) -> Dict[str, Any]:
        """生成具体建议"""
        suggestions = {}

        if score >= 80:
            # 强烈买入
            add_position = min(self.STRONG_BUY_POSITION, 1 - current_position / 100)
            suggestions["操作"] = "可考虑建仓或加仓"
            suggestions["建议仓位"] = f"{(current_position + add_position * 100):.0f}%"
            suggestions["建仓策略"] = "分批买入，首次建仓30%"

        elif score >= 70:
            # 买入
            add_position = min(self.BUY_POSITION, 1 - current_position / 100)
            suggestions["操作"] = "可适度建仓"
            suggestions["建议仓位"] = f"{(current_position + add_position * 100):.0f}%"
            suggestions["建仓策略"] = "逢低分批买入"

        elif score >= 50:
            # 持有
            suggestions["操作"] = "持有观望"
            suggestions["建议仓位"] = f"{current_position:.0f}%"
            suggestions["建仓策略"] = "暂不建议加仓"

        elif score >= 30:
            # 减仓
            reduce_position = min(self.REDUCE_POSITION, current_position / 100)
            suggestions["操作"] = "建议减仓"
            suggestions["建议仓位"] = f"{max(0, current_position - reduce_position * 100):.0f}%"
            suggestions["建仓策略"] = "逢高减磅，控制风险"

        else:
            # 卖出
            suggestions["操作"] = "建议清仓"
            suggestions["建议仓位"] = "0%"
            suggestions["建仓策略"] = "及时止损，规避风险"

        if price > 0:
            suggestions["参考价格"] = f"{price:.2f}"

        return suggestions

    def _calculate_stop_levels(self, price: float) -> Dict[str, Any]:
        """计算止盈止损位"""
        if price <= 0:
            return {}

        return {
            "止损位": {
                "price": price * (1 - self.STOP_LOSS_RATIO),
                "pct": -self.STOP_LOSS_RATIO * 100,
            },
            "止盈位": {
                "price": price * (1 + self.TAKE_PROFIT_RATIO),
                "pct": self.TAKE_PROFIT_RATIO * 100,
            },
            "第一止盈": {
                "price": price * 1.08,
                "pct": 8.0,
            },
            "第二止盈": {
                "price": price * 1.15,
                "pct": 15.0,
            },
        }

    def _generate_risk_warning(self, scores: Dict) -> str:
        """生成风险提示"""
        warnings = []

        tech_score = scores.get("tech", {}).get("score", 50)
        flow_score = scores.get("flow", {}).get("score", 50)

        if tech_score < 40:
            warnings.append("技术面走弱")

        if flow_score < 40:
            warnings.append("资金持续流出")

        if not warnings:
            return "暂无明显风险信号"

        return "，".join(warnings) + "，请注意风险控制"
