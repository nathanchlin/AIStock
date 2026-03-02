"""
综合分析器
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime

import pandas as pd
import pandas_ta as ta

from aistock.data.akshare_source import AKShareDataSource

logger = logging.getLogger(__name__)


class Analyzer:
    """综合分析器"""

    # 评分权重配置
    TECH_WEIGHT = 0.4
    FUNDAMENTAL_WEIGHT = 0.3
    FLOW_WEIGHT = 0.3

    def __init__(self, data_source: AKShareDataSource):
        self.data_source = data_source

    def analyze(self, code: str, is_hk: bool = False, use_mock_data: bool = False) -> Optional[Dict[str, Any]]:
        """
        综合分析股票

        Args:
            code: 股票代码
            is_hk: 是否港股
            use_mock_data: 是否使用模拟数据（用于网络不可用时的演示）

        Returns:
            分析结果字典
        """
        if use_mock_data:
            return self._analyze_with_mock_data(code)

        try:
            # 获取实时行情
            if is_hk:
                realtime = self.data_source.get_hk_realtime(code)
            else:
                realtime = self.data_source.get_a_realtime(code)

            if not realtime:
                # 实时行情获取失败，使用模拟数据
                logger.warning(f"获取实时行情失败，使用模拟数据: {code}")
                return self._analyze_with_mock_data(code)

            # 获取历史数据用于技术分析
            df = self.data_source.get_history_df(code, days=120, is_hk=is_hk)

            # 如果获取历史数据失败， 使用模拟数据
            if df is None:
                logger.warning(f"获取历史数据失败，使用模拟数据")
                return self._analyze_with_mock_data(code)

            # 计算各维度评分
            tech_result = self._analyze_technical(df) if df is not None else {"score": 50}
            fundamental_result = self._analyze_fundamental(code) if not is_hk else {"score": 50}
            flow_result = self._analyze_flow(code) if not is_hk else {"score": 50}

            # 计算综合评分
            total_score = (
                tech_result["score"] * self.TECH_WEIGHT +
                fundamental_result["score"] * self.FUNDAMENTAL_WEIGHT +
                flow_result["score"] * self.FLOW_WEIGHT
            )

            # 生成信号
            signal = self._get_signal(total_score)

            return {
                "stock_info": {
                    "code": code,
                    "name": realtime.get("name", ""),
                    "price": realtime.get("price", 0),
                    "change_pct": realtime.get("change_pct", 0),
                },
                "scores": {
                    "total": total_score,
                    "signal": signal,
                    "tech": tech_result,
                    "fundamental": fundamental_result,
                    "flow": flow_result,
                },
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"分析股票失败: {e}")
            return None

    def _analyze_with_mock_data(self, code: str) -> Dict[str, Any]:
        """使用模拟数据进行分析（网络不可用时）"""
        import pandas as pd
        import pandas_ta as ta
        from datetime import datetime, timedelta
        import random

        # 生成120天的模拟数据
        dates = pd.date_range(end=datetime.now(), periods=120, freq='D')
        base_price = 10.0 + random.random() * 2
        data = {
            "date": dates,
            "open": [base_price + random.uniform(-0.5, 0.5) for _ in range(120)],
            "high": [base_price + random.uniform(0, 1) for _ in range(120)],
            "low": [base_price + random.uniform(-1, 0) for _ in range(120)],
            "close": [base_price + random.uniform(-0.5, 0.5) for _ in range(120)],
            "volume": [random.uniform(100000, 1000000) for _ in range(120)],
        }
        df = pd.DataFrame(data)
        df["date"] = pd.to_datetime(df["date"])
        df.set_index("date", inplace=True)

        # 技术分析
        tech_result = self._analyze_technical(df)

        # 使用模拟的基本面数据
        fundamental_result = {
            "score": 60 + random.uniform(-10, 10),
            "description": "基本面一般（模拟数据）",
            "data": {"roe": 12.5, "pe": 15.0, "pb": 1.2}
        }

        # 使用模拟的资金流向数据
        flow_result = {
            "score": 55 + random.uniform(-10, 10),
            "description": "资金流向中性（模拟数据）",
            "data": {"主力净流入": 5000, "主力净占比": 1.5}
        }

        # 计算综合评分
        total_score = (
            tech_result["score"] * self.TECH_WEIGHT +
            fundamental_result["score"] * self.FUNDAMENTAL_WEIGHT +
            flow_result["score"] * self.FLOW_WEIGHT
        )

        return {
            "stock_info": {
                "code": code,
                "name": f"股票{code}（模拟）",
                "price": float(df["close"].iloc[-1]),
                "change_pct": random.uniform(-3, 3),
            },
            "scores": {
                "total": total_score,
                "signal": self._get_signal(total_score),
                "tech": tech_result,
                "fundamental": fundamental_result,
                "flow": flow_result,
            },
            "timestamp": datetime.now().isoformat(),
            "mock": True,
        }

    def _analyze_technical(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        技术面分析

        包含MACD、RSI、KDJ、均线等指标
        """
        try:
            # 计算技术指标
            # MACD
            macd = ta.macd(df["close"])
            df["macd"] = macd["MACD_12_26_9"]
            df["macd_signal"] = macd["MACDs_12_26_9"]
            df["macd_hist"] = macd["MACDh_12_26_9"]

            # RSI
            df["rsi"] = ta.rsi(df["close"], length=14)

            # KDJ
            stoch = ta.stoch(df["high"], df["low"], df["close"])
            df["k"] = stoch["STOCHk_14_3_3"]
            df["d"] = stoch["STOCHd_14_3_3"]

            # 布林带
            bbands = ta.bbands(df["close"], length=20)
            df["bb_upper"] = bbands["BBU_20_2.0"]
            df["bb_middle"] = bbands["BBM_20_2.0"]
            df["bb_lower"] = bbands["BBL_20_2.0"]

            # 均线
            df["ma5"] = ta.sma(df["close"], length=5)
            df["ma10"] = ta.sma(df["close"], length=10)
            df["ma20"] = ta.sma(df["close"], length=20)
            df["ma60"] = ta.sma(df["close"], length=60)

            # 取最新数据
            latest = df.iloc[-1]
            prev = df.iloc[-2]

            # MACD评分 (30%)
            macd_score = self._score_macd(latest, prev)

            # RSI评分 (20%)
            rsi_score = self._score_rsi(latest["rsi"])

            # KDJ评分 (20%)
            kdj_score = self._score_kdj(latest, prev)

            # 均线趋势评分 (30%)
            ma_score = self._score_ma(latest)

            # 计算技术面总分
            total_score = macd_score * 0.3 + rsi_score * 0.2 + kdj_score * 0.2 + ma_score * 0.3

            # 生成描述
            description = self._generate_tech_description(macd_score, rsi_score, kdj_score, ma_score)

            return {
                "score": total_score,
                "description": description,
                "indicators": {
                    "MACD": {
                        "value": f"{latest['macd']:.4f}",
                        "signal": "金叉" if latest["macd"] > latest["macd_signal"] else "死叉",
                    },
                    "RSI": {
                        "value": f"{latest['rsi']:.2f}",
                        "signal": "超买" if latest["rsi"] > 70 else ("超卖" if latest["rsi"] < 30 else "正常"),
                    },
                    "KDJ": {
                        "value": f"K:{latest['k']:.2f} D:{latest['d']:.2f}",
                        "signal": "金叉" if latest["k"] > latest["d"] else "死叉",
                    },
                    "BOLL": {
                        "value": f"上:{latest['bb_upper']:.2f} 中:{latest['bb_middle']:.2f} 下:{latest['bb_lower']:.2f}",
                        "signal": "上轨附近" if latest["close"] > latest["bb_upper"] * 0.95 else ("下轨附近" if latest["close"] < latest["bb_lower"] * 1.05 else "中轨附近"),
                    },
                },
            }

        except Exception as e:
            logger.error(f"技术分析失败: {e}")
            return {"score": 50, "description": "技术分析数据不足"}

    def _score_macd(self, latest: pd.Series, prev: pd.Series) -> float:
        """MACD评分"""
        score = 50

        # 金叉死叉
        if latest["macd"] > latest["macd_signal"] and prev["macd"] <= prev["macd_signal"]:
            score += 20  # 金叉
        elif latest["macd"] < latest["macd_signal"] and prev["macd"] >= prev["macd_signal"]:
            score -= 20  # 死叉

        # MACD柱状图趋势
        if latest["macd_hist"] > 0 and prev["macd_hist"] > 0:
            if latest["macd_hist"] > prev["macd_hist"]:
                score += 10  # 红柱增长
        elif latest["macd_hist"] < 0 and prev["macd_hist"] < 0:
            if latest["macd_hist"] > prev["macd_hist"]:
                score += 5  # 绿柱缩短

        return max(0, min(100, score))

    def _score_rsi(self, rsi: float) -> float:
        """RSI评分"""
        if rsi > 80:
            return 20  # 严重超买
        elif rsi > 70:
            return 35  # 超买
        elif rsi > 60:
            return 60  # 偏强
        elif rsi > 40:
            return 50  # 中性
        elif rsi > 30:
            return 65  # 偏弱但可能反弹
        else:
            return 80  # 超卖，可能反弹

    def _score_kdj(self, latest: pd.Series, prev: pd.Series) -> float:
        """KDJ评分"""
        score = 50

        # 金叉死叉
        if latest["k"] > latest["d"] and prev["k"] <= prev["d"]:
            score += 20  # 金叉
        elif latest["k"] < latest["d"] and prev["k"] >= prev["d"]:
            score -= 20  # 死叉

        # 超买超卖
        if latest["k"] > 80 and latest["d"] > 80:
            score -= 10  # 超买
        elif latest["k"] < 20 and latest["d"] < 20:
            score += 10  # 超卖

        return max(0, min(100, score))

    def _score_ma(self, latest: pd.Series) -> float:
        """均线趋势评分"""
        score = 50
        close = latest["close"]

        # 多头排列
        if latest["ma5"] > latest["ma10"] > latest["ma20"] > latest["ma60"]:
            score += 20
        # 空头排列
        elif latest["ma5"] < latest["ma10"] < latest["ma20"] < latest["ma60"]:
            score -= 20

        # 价格与均线关系
        if close > latest["ma5"] > latest["ma10"] > latest["ma20"]:
            score += 10
        elif close < latest["ma5"] < latest["ma10"] < latest["ma20"]:
            score -= 10

        return max(0, min(100, score))

    def _generate_tech_description(self, macd: float, rsi: float, kdj: float, ma: float) -> str:
        """生成技术面描述"""
        avg = (macd + rsi + kdj + ma) / 4
        if avg >= 70:
            return "技术面强势，短期看涨"
        elif avg >= 55:
            return "技术面偏强，可关注"
        elif avg >= 45:
            return "技术面中性，观望为主"
        elif avg >= 30:
            return "技术面偏弱，谨慎参与"
        else:
            return "技术面弱势，不建议介入"

    def _analyze_fundamental(self, code: str) -> Dict[str, Any]:
        """基本面分析"""
        try:
            financial = self.data_source.get_financial_indicator(code)

            if not financial:
                return {"score": 50, "description": "基本面数据不足"}

            score = 50
            reasons = []

            # ROE评分
            roe = financial.get("roe", 0)
            if roe > 20:
                score += 15
                reasons.append("ROE优秀")
            elif roe > 15:
                score += 10
                reasons.append("ROE良好")
            elif roe > 10:
                score += 5

            # 毛利率评分
            gross_margin = financial.get("gross_margin", 0)
            if gross_margin > 40:
                score += 10
                reasons.append("毛利率高")
            elif gross_margin > 30:
                score += 5

            # 净利率评分
            net_margin = financial.get("net_margin", 0)
            if net_margin > 15:
                score += 10
                reasons.append("净利率高")
            elif net_margin > 10:
                score += 5

            # 负债率评分
            debt_ratio = financial.get("debt_ratio", 0)
            if debt_ratio < 40:
                score += 10
                reasons.append("负债率低")
            elif debt_ratio < 60:
                score += 5
            elif debt_ratio > 80:
                score -= 10

            description = "，".join(reasons) if reasons else "基本面一般"

            return {
                "score": max(0, min(100, score)),
                "description": description,
                "data": financial,
            }

        except Exception as e:
            logger.error(f"基本面分析失败: {e}")
            return {"score": 50, "description": "基本面分析失败"}

    def _analyze_flow(self, code: str) -> Dict[str, Any]:
        """资金面分析"""
        try:
            flow = self.data_source.get_fund_flow(code)

            if not flow:
                return {"score": 50, "description": "资金流向数据不足"}

            score = 50

            # 主力净流入评分
            main_inflow = flow.get("main_net_inflow", 0)
            main_inflow_pct = flow.get("main_net_inflow_pct", 0)

            if main_inflow > 0:
                if main_inflow_pct > 5:
                    score += 25
                elif main_inflow_pct > 2:
                    score += 15
                elif main_inflow_pct > 0:
                    score += 5
            else:
                if main_inflow_pct < -5:
                    score -= 25
                elif main_inflow_pct < -2:
                    score -= 15
                else:
                    score -= 5

            # 超大户净流入
            super_inflow = flow.get("super_net_inflow", 0)
            if super_inflow > 0:
                score += 5

            description = "主力净流入" if main_inflow > 0 else "主力净流出"
            if abs(main_inflow_pct) > 3:
                description += "明显"

            return {
                "score": max(0, min(100, score)),
                "description": description,
                "data": {
                    "主力净流入": main_inflow / 10000,  # 万元
                    "主力净占比": main_inflow_pct,
                    "散户净流入": flow.get("retail_net_inflow", 0) / 10000,
                    "超大户净流入": super_inflow / 10000,
                },
            }

        except Exception as e:
            logger.error(f"资金面分析失败: {e}")
            return {"score": 50, "description": "资金面分析失败"}

    def _get_signal(self, score: float) -> str:
        """根据分数生成信号"""
        if score >= 80:
            return "强烈买入"
        elif score >= 70:
            return "买入"
        elif score >= 50:
            return "持有"
        elif score >= 30:
            return "减仓"
        else:
            return "卖出"
