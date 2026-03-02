"""
AKShare数据源实现
"""
import logging
import time
from functools import wraps
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

import pandas as pd
import requests

logger = logging.getLogger(__name__)


def retry(max_retries: int = 3, delay: float = 2.0):
    """重试装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for i in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if i < max_retries - 1:
                        logger.warning(f"{func.__name__} 第{i+1}次重试: {e}")
                        time.sleep(delay * (i + 1))
            logger.error(f"{func.__name__} 重试{max_retries}次后仍失败: {last_exception}")
            raise last_exception
        return wrapper
    return decorator


class AKShareDataSource:
    """AKShare数据源"""

    def __init__(self):
        self._cache = {}
        self._cache_time = {}
        self._cache_expire = 300  # 5分钟缓存

    def _is_cache_valid(self, key: str) -> bool:
        """检查缓存是否有效"""
        if key not in self._cache_time:
            return False
        return (datetime.now() - self._cache_time[key]).total_seconds() < self._cache_expire

    def _get_cache(self, key: str) -> Optional[Any]:
        """获取缓存"""
        if self._is_cache_valid(key):
            return self._cache.get(key)
        return None

    def _set_cache(self, key: str, value: Any):
        """设置缓存"""
        self._cache[key] = value
        self._cache_time[key] = datetime.now()

    @retry(max_retries=3, delay=2.0)
    def get_a_realtime(self, code: str) -> Optional[Dict]:
        """
        获取A股实时行情

        Args:
            code: 股票代码，如 000001

        Returns:
            包含实时行情的字典
        """
        cache_key = f"a_realtime_{code}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        # 处理代码格式，支持 000001 或 000001.SZ 格式
        pure_code = code.split(".")[0]

        # 尝试使用东方财富个股API
        result = self._get_realtime_from_eastmoney(pure_code)
        if result:
            self._set_cache(cache_key, result)
            return result

        # 备用：使用akshare全市场数据
        try:
            import akshare as ak

            # 获取A股实时行情
            df = ak.stock_zh_a_spot_em()

            # 查找对应股票
            row = df[df["代码"] == pure_code]

            if row.empty:
                return None

            row = row.iloc[0]
            result = {
                "code": pure_code,
                "name": row.get("名称", ""),
                "price": float(row.get("最新价", 0)),
                "open": float(row.get("今开", 0)),
                "high": float(row.get("最高", 0)),
                "low": float(row.get("最低", 0)),
                "volume": float(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "change": float(row.get("涨跌额", 0)),
                "change_pct": float(row.get("涨跌幅", 0)),
                "prev_close": float(row.get("昨收", 0)),
            }

            self._set_cache(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"获取A股实时行情失败: {e}")
            return None

    def _get_realtime_from_eastmoney(self, code: str) -> Optional[Dict]:
        """从东方财富API获取单只股票实时行情"""
        import requests

        # 确定市场代码
        if code.startswith("6"):
            secid = f"1.{code}"  # 上海
        else:
            secid = f"0.{code}"  # 深圳

        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {
            "secid": secid,
            "fields": "f57,f58,f43,f169,f170,f46,f44,f51,f168,f47,f48,f60,f45,f52,f50",
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
        }

        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()

            if data.get("data") is None:
                return None

            d = data["data"]
            return {
                "code": str(d.get("f57", code)),
                "name": d.get("f58", ""),
                "price": float(d.get("f43", 0)) / 100 if d.get("f43") else 0,
                "open": float(d.get("f46", 0)) / 100 if d.get("f46") else 0,
                "high": float(d.get("f44", 0)) / 100 if d.get("f44") else 0,
                "low": float(d.get("f45", 0)) / 100 if d.get("f45") else 0,
                "volume": float(d.get("f47", 0)),
                "amount": float(d.get("f48", 0)),
                "change": float(d.get("f169", 0)) / 100 if d.get("f169") else 0,
                "change_pct": float(d.get("f170", 0)) / 100 if d.get("f170") else 0,
                "prev_close": float(d.get("f60", 0)) / 100 if d.get("f60") else 0,
            }

        except Exception as e:
            logger.error(f"东方财富API获取失败: {e}")
            return None

    @retry(max_retries=3, delay=2.0)
    def get_a_history(
        self, code: str, days: int = 60, adjust: str = "qfq"
    ) -> Optional[List[Dict]]:
        """
        获取A股历史K线

        Args:
            code: 股票代码
            days: 天数
            adjust: 复权类型，qfq-前复权, hfq-后复权, 空-不复权

        Returns:
            历史K线数据列表
        """
        cache_key = f"a_history_{code}_{days}_{adjust}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        # 处理代码格式
        pure_code = code.split(".")[0]

        # 优先使用东方财富API
        result = self._get_history_from_eastmoney(pure_code, days)
        if result:
            self._set_cache(cache_key, result)
            return result

        # 备用：使用akshare
        try:
            import akshare as ak

            end_date = datetime.now().strftime("%Y%m%d")
            start_date = (datetime.now() - timedelta(days=days * 2)).strftime("%Y%m%d")

            df = ak.stock_zh_a_hist(
                symbol=pure_code,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            )

            if df.empty:
                return None

            result = []
            for _, row in df.tail(days).iterrows():
                result.append({
                    "date": str(row.get("日期", "")),
                    "open": float(row.get("开盘", 0)),
                    "high": float(row.get("最高", 0)),
                    "low": float(row.get("最低", 0)),
                    "close": float(row.get("收盘", 0)),
                    "volume": float(row.get("成交量", 0)),
                    "amount": float(row.get("成交额", 0)),
                    "change_pct": float(row.get("涨跌幅", 0)),
                })

            self._set_cache(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"获取A股历史数据失败: {e}")
            return None

    def _get_history_from_eastmoney(self, code: str, days: int = 60) -> Optional[List[Dict]]:
        """从东方财富API获取历史K线数据"""
        # 确定市场代码
        if code.startswith("6"):
            secid = f"1.{code}"  # 上海
        else:
            secid = f"0.{code}"  # 深圳

        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "secid": secid,
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63",
            "klt": "101",  # 日K线
            "fqt": "1",    # 前复权
            "end": "20500000",
            "lmt": str(days),
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
        }

        for attempt in range(3):
            try:
                resp = requests.get(url, params=params, timeout=15)
                data = resp.json()

                if data.get("data") is None or data["data"].get("klines") is None:
                    continue

                klines = data["data"]["klines"]
                parts = kline.split(",")
                if len(parts) >= 6:
                    result.append({
                        "date": parts[0],
                        "open": float(parts[1]),
                        "close": float(parts[2]),
                        "high": float(parts[3]),
                        "low": float(parts[4]),
                        "volume": float(parts[5]),
                        "amount": float(parts[6]) if len(parts) > 6 else 0,
                        "change_pct": float(parts[7]) if len(parts) > 7 else 0,
                    })

                return result

            except Exception as e:
                if attempt < 2:
                    logger.warning(f"东方财富API第{attempt}次失败: {e}")
                    time.sleep(2)
                else:
                    logger.error(f"东方财富API获取历史数据失败: {e}")
                    return None

    @retry(max_retries=3, delay=2.0)
    def get_hk_realtime(self, code: str) -> Optional[Dict]:
        """
        获取港股实时行情

        Args:
            code: 股票代码，如 00700

        Returns:
            包含实时行情的字典
        """
        cache_key = f"hk_realtime_{code}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        # 尝试从东方财富API获取
        result = self._get_hk_realtime_from_eastmoney(code)
        if result:
            self._set_cache(cache_key, result)
            return result

        # 备用：尝试从腾讯股票API获取
        result = self._get_hk_realtime_from_tencent(code)
        if result:
            self._set_cache(cache_key, result)
            return result

        # 备用：使用akshare
        try:
            import akshare as ak

            # 获取港股实时行情
            df = ak.stock_hk_spot_em()

            # 查找对应股票
            row = df[df["代码"] == code]

            if row.empty:
                return None

            row = row.iloc[0]
            result = {
                "code": code,
                "name": row.get("名称", ""),
                "price": float(row.get("最新价", 0)),
                "open": float(row.get("今开", 0)),
                "high": float(row.get("最高", 0)),
                "low": float(row.get("最低", 0)),
                "volume": float(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "change": float(row.get("涨跌额", 0)),
                "change_pct": float(row.get("涨跌幅", 0)),
                "prev_close": float(row.get("昨收", 0)),
            }

            self._set_cache(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"获取港股实时行情失败: {e}")
            return None

    def _get_hk_realtime_from_eastmoney(self, code: str) -> Optional[Dict]:
        """从东方财富API获取港股实时行情"""
        # 港股市场代码是 116
        secid = f"116.{code}"
        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {
            "secid": secid,
            "fields": "f57,f58,f43,f169,f170,f46,f44,f51,f168,f47,f48,f60,f45,f52,f50",
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
        }

        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()

            if data.get("data") is None:
                return None

            d = data["data"]
            return {
                "code": str(d.get("f57", code)),
                "name": d.get("f58", ""),
                "price": float(d.get("f43", 0)) / 100 if d.get("f43") else 0,
                "open": float(d.get("f46", 0)) / 100 if d.get("f46") else 0,
                "high": float(d.get("f44", 0)) / 100 if d.get("f44") else 0,
                "low": float(d.get("f45", 0)) / 100 if d.get("f45") else 0,
                "volume": float(d.get("f47", 0)),
                "amount": float(d.get("f48", 0)),
                "change": float(d.get("f169", 0)) / 100 if d.get("f169") else 0,
                "change_pct": float(d.get("f170", 0)) / 100 if d.get("f170") else 0,
                "prev_close": float(d.get("f60", 0)) / 100 if d.get("f60") else 0,
            }

        except Exception as e:
            logger.error(f"东方财富港股API获取失败: {e}")
            return None

    def _get_hk_realtime_from_tencent(self, code: str) -> Optional[Dict]:
        """从腾讯股票API获取港股实时行情（备用）"""
        # 港股代码格式：hk00700（不带下划线）
        url = "https://web.sqt.gtimg.cn/q=r_hk{}".format(code)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://gu.qq.com/",
        }

        try:
            resp = requests.get(url, headers=headers, timeout=15)
            data = resp.text

            if not data or "pv_none_match" in data:
                logger.warning(f"腾讯API未找到股票: {code}")
                return None

            if "~" not in data:
                return None

            # 解析腾讯股票数据格式
            # 格式: v_r_hk00700="名称~代码~...~价格~..."
            # 提取等号后的数据
            if '=' in data:
                data = data.split('=', 1)[1].strip('"')

            parts = data.split("~")
            if len(parts) < 40:
                logger.warning(f"腾讯API数据格式不正确: {len(parts)}")
                return None

            # 腾讯数据字段位置:
            # 1:名称, 3:价格, 4:昨收, 5:今开, 6:成交量, 30:日期, 31:涨跌额, 32:涨跌幅, 33:最高, 34:最低
            return {
                "code": code,
                "name": parts[1] if len(parts) > 1 else "",
                "price": float(parts[3]) if parts[3] else 0,
                "prev_close": float(parts[4]) if parts[4] else 0,
                "open": float(parts[5]) if parts[5] else 0,
                "volume": float(parts[6]) if parts[6] else 0,
                "high": float(parts[33]) if len(parts) > 33 and parts[33] else 0,
                "low": float(parts[34]) if len(parts) > 34 and parts[34] else 0,
                "change": float(parts[31]) if len(parts) > 31 and parts[31] else 0,
                "change_pct": float(parts[32]) if len(parts) > 32 and parts[32] else 0,
                "amount": float(parts[37]) if len(parts) > 37 and parts[37] else 0,
            }

        except Exception as e:
            logger.error(f"腾讯股票API获取失败: {e}")
            return None

    @retry(max_retries=3, delay=2.0)
    def get_hk_history(
        self, code: str, days: int = 60, adjust: str = "qfq"
    ) -> Optional[List[Dict]]:
        """
        获取港股历史K线

        Args:
            code: 股票代码
            days: 天数
            adjust: 复权类型

        Returns:
            历史K线数据列表
        """
        cache_key = f"hk_history_{code}_{days}_{adjust}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        # 尝试从腾讯API获取历史数据
        result = self._get_hk_history_from_tencent(code, days)
        if result:
            self._set_cache(cache_key, result)
            return result

        # 备用：使用akshare
        try:
            import akshare as ak

            end_date = datetime.now().strftime("%Y%m%d")
            start_date = (datetime.now() - timedelta(days=days * 2)).strftime("%Y%m%d")

            df = ak.stock_hk_hist(
                symbol=code,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            )

            if df.empty:
                return None

            result = []
            for _, row in df.tail(days).iterrows():
                result.append({
                    "date": str(row.get("日期", "")),
                    "open": float(row.get("开盘", 0)),
                    "high": float(row.get("最高", 0)),
                    "low": float(row.get("最低", 0)),
                    "close": float(row.get("收盘", 0)),
                    "volume": float(row.get("成交量", 0)),
                    "amount": float(row.get("成交额", 0)),
                })

            self._set_cache(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"获取港股历史数据失败: {e}")
            return None

    def _get_hk_history_from_tencent(self, code: str, days: int = 60) -> Optional[List[Dict]]:
        """从腾讯股票API获取港股历史K线数据"""
        # 腾讯历史K线API
        url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
        params = {
            "_var": "v_hk_kline",
            "param": f"hk{code},day,,,320,qfq",
            "r": "0.1234567890",
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://gu.qq.com/",
        }

        try:
            resp = requests.get(url, params=params, headers=headers, timeout=15)
            data = resp.text

            if not data or "qfq" not in data:
                logger.warning(f"腾讯历史API未返回数据: {code}")
                return None

            # 解析JSON数据
            import json
            if '=' in data:
                json_str = data.split('=', 1)[1]
                data_dict = json.loads(json_str)

            if "data" not in data_dict:
                return None

            # 提取K线数据
            stock_data = data_dict["data"]
            if "hk" not in stock_data:
                return None

            kline_data = stock_data["hk"].get(code, {}).get("qfq", {}).get("day", [])
            if not kline_data:
                return None

            result = []
            for item in kline_data[-days:]:
                parts = item.split(" ")
                if len(parts) >= 2:
                    values = parts[1].split(",")
                    if len(values) >= 6:
                        result.append({
                            "date": parts[0],
                            "open": float(values[1]),
                            "close": float(values[2]),
                            "high": float(values[3]),
                            "low": float(values[4]),
                            "volume": float(values[5]),
                            "amount": float(values[6]) if len(values) > 6 else 0,
                        })

            return result

        except Exception as e:
            logger.error(f"腾讯历史数据API获取失败: {e}")
            return None

    def get_financial_indicator(self, code: str) -> Optional[Dict]:
        """
        获取财务指标

        Args:
            code: 股票代码

        Returns:
            财务指标字典
        """
        cache_key = f"financial_{code}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        try:
            import akshare as ak

            # 处理代码格式
            pure_code = code.split(".")[0]

            # 获取财务指标
            df = ak.stock_financial_analysis_indicator(symbol=pure_code)

            if df.empty:
                return None

            # 取最新一期数据
            row = df.iloc[0]
            result = {
                "roe": float(row.get("净资产收益率", 0)),
                "pe": float(row.get("市盈率", 0)) if "市盈率" in row else None,
                "pb": float(row.get("市净率", 0)) if "市净率" in row else None,
                "gross_margin": float(row.get("销售毛利率", 0)),
                "net_margin": float(row.get("销售净利率", 0)),
                "debt_ratio": float(row.get("资产负债率", 0)),
            }

            self._set_cache(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"获取财务指标失败: {e}")
            return None

    def get_fund_flow(self, code: str) -> Optional[Dict]:
        """
        获取资金流向

        Args:
            code: 股票代码

        Returns:
            资金流向字典
        """
        cache_key = f"fund_flow_{code}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached

        try:
            import akshare as ak

            # 处理代码格式
            pure_code = code.split(".")[0]

            # 获取个股资金流向
            df = ak.stock_individual_fund_flow(stock=pure_code, market="sh" if pure_code.startswith("6") else "sz")

            if df.empty:
                return None

            # 取最新数据
            row = df.iloc[-1]
            result = {
                "date": str(row.get("日期", "")),
                "main_net_inflow": float(row.get("主力净流入-净额", 0)),
                "main_net_inflow_pct": float(row.get("主力净流入-净占比", 0)),
                "retail_net_inflow": float(row.get("小单净流入-净额", 0)),
                "retail_net_inflow_pct": float(row.get("小单净流入-净占比", 0)),
                "super_net_inflow": float(row.get("超大户净流入-净额", 0)),
                "big_net_inflow": float(row.get("大户净流入-净额", 0)),
            }

            self._set_cache(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"获取资金流向失败: {e}")
            return None

    def search_stock(self, keyword: str) -> List[Dict]:
        """
        搜索股票

        Args:
            keyword: 搜索关键词

        Returns:
            匹配的股票列表
        """
        try:
            import akshare as ak

            results = []

            # 搜索A股
            df_a = ak.stock_zh_a_spot_em()
            mask = df_a["代码"].str.contains(keyword, na=False) | df_a["名称"].str.contains(keyword, na=False)
            matched = df_a[mask].head(20)

            for _, row in matched.iterrows():
                results.append({
                    "code": row.get("代码", ""),
                    "name": row.get("名称", ""),
                    "price": float(row.get("最新价", 0)),
                    "change_pct": float(row.get("涨跌幅", 0)),
                    "market": "A",
                })

            return results

        except Exception as e:
            logger.error(f"搜索股票失败: {e}")
            return []

    def get_history_df(self, code: str, days: int = 60, is_hk: bool = False) -> Optional[pd.DataFrame]:
        """
        获取历史数据DataFrame格式（用于技术分析）

        Args:
            code: 股票代码
            days: 天数
            is_hk: 是否港股

        Returns:
            包含OHLCV的DataFrame
        """
        if is_hk:
            history = self.get_hk_history(code, days)
        else:
            history = self.get_a_history(code, days)

        if not history:
            return None

        df = pd.DataFrame(history)
        df["date"] = pd.to_datetime(df["date"])
        df.set_index("date", inplace=True)

        return df
