"""
监控引擎
"""
import logging
from datetime import datetime
from typing import List, Dict, Any

from aistock.data.akshare_source import AKShareDataSource
from aistock.data.repository import AlertRepository

logger = logging.getLogger(__name__)


class MonitorEngine:
    """监控引擎"""

    # 异动阈值
    PRICE_CHANGE_THRESHOLD = 3.0  # 涨跌幅阈值 %
    VOLUME_THRESHOLD = 2.0  # 成交量放大倍数

    def __init__(self, enable_notification: bool = True):
        self.data_source = AKShareDataSource()
        self.alert_repo = AlertRepository()
        self.enable_notification = enable_notification
        self._prev_data = {}  # 存储上一次数据用于比较

    def scan(self, watchlist: List[Dict]) -> List[Dict]:
        """
        扫描自选股列表，检测异动

        Args:
            watchlist: 自选股列表

        Returns:
            异动列表
        """
        alerts = []

        for stock in watchlist:
            code = stock.get("code", "")
            is_hk = stock.get("is_hk", False)

            try:
                # 获取实时行情
                if is_hk:
                    realtime = self.data_source.get_hk_realtime(code)
                else:
                    realtime = self.data_source.get_a_realtime(code)

                if not realtime:
                    continue

                # 更新股票信息
                stock["last_price"] = realtime.get("price", 0)
                stock["change_pct"] = realtime.get("change_pct", 0)
                stock["volume"] = realtime.get("volume", 0)

                # 检测异动
                stock_alerts = self._check_alerts(stock, realtime)

                if stock_alerts:
                    alerts.extend(stock_alerts)

                    # 保存异动记录
                    for alert in stock_alerts:
                        self.alert_repo.add(alert)

                    # 发送通知
                    if self.enable_notification:
                        self._send_notification(stock, stock_alerts)

                # 更新历史数据
                self._prev_data[code] = realtime

            except Exception as e:
                logger.error(f"扫描股票 {code} 失败: {e}")
                continue

        return alerts

    def _check_alerts(self, stock: Dict, realtime: Dict) -> List[Dict]:
        """检测异动"""
        alerts = []
        code = stock.get("code", "")
        name = realtime.get("name", stock.get("name", ""))
        now = datetime.now().isoformat()

        # 1. 涨跌幅异动
        change_pct = realtime.get("change_pct", 0)
        if abs(change_pct) >= self.PRICE_CHANGE_THRESHOLD:
            alert_type = "大幅上涨" if change_pct > 0 else "大幅下跌"
            alerts.append({
                "code": code,
                "name": name,
                "type": alert_type,
                "detail": f"涨跌幅: {change_pct:.2f}%",
                "time": now,
            })

        # 2. 成交量异动
        prev_data = self._prev_data.get(code, {})
        if prev_data:
            prev_volume = prev_data.get("volume", 0)
            current_volume = realtime.get("volume", 0)

            if prev_volume > 0 and current_volume / prev_volume >= self.VOLUME_THRESHOLD:
                alerts.append({
                    "code": code,
                    "name": name,
                    "type": "放量",
                    "detail": f"成交量放大 {current_volume / prev_volume:.1f} 倍",
                    "time": now,
                })

        # 3. 新高/新低检测
        # 这里可以添加更多异动检测逻辑

        return alerts

    def _send_notification(self, stock: Dict, alerts: List[Dict]):
        """发送桌面通知"""
        try:
            from plyer import notification

            code = stock.get("code", "")
            name = alerts[0].get("name", "") if alerts else ""

            # 合并异动信息
            message = "\n".join([
                f"{a.get('type')}: {a.get('detail')}"
                for a in alerts[:3]  # 最多显示3条
            ])

            notification.notify(
                title=f"AIStock提醒 - {name}({code})",
                message=message,
                app_name="AIStock",
                timeout=10,
            )

        except Exception as e:
            logger.error(f"发送通知失败: {e}")
