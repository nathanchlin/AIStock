"""
数据存储仓库
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging
import os

logger = logging.getLogger(__name__)


def get_db_path() -> Path:
    """获取数据库路径"""
    db_path = Path.home() / ".aistock" / "data.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


class BaseRepository:
    """基础仓库类"""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or get_db_path()
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """初始化数据库表"""
        pass


class WatchlistRepository(BaseRepository):
    """自选股仓库"""

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS watchlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT,
                    is_hk INTEGER DEFAULT 0,
                    last_price REAL,
                    change_pct REAL,
                    added_at TEXT,
                    updated_at TEXT
                )
            """)

    def add(self, stock: Dict) -> bool:
        """添加自选股"""
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    INSERT INTO watchlist (code, name, is_hk, added_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    stock.get("code"),
                    stock.get("name"),
                    1 if stock.get("is_hk") else 0,
                    datetime.now().isoformat(),
                ))
                return True
        except sqlite3.IntegrityError:
            return False
        except Exception as e:
            logger.error(f"添加自选股失败: {e}")
            return False

    def remove(self, code: str) -> bool:
        """移除自选股"""
        try:
            with self._get_conn() as conn:
                conn.execute("DELETE FROM watchlist WHERE code = ?", (code,))
                return True
        except Exception as e:
            logger.error(f"移除自选股失败: {e}")
            return False

    def get_by_code(self, code: str) -> Optional[Dict]:
        """根据代码获取自选股"""
        try:
            with self._get_conn() as conn:
                row = conn.execute(
                    "SELECT * FROM watchlist WHERE code = ?", (code,)
                ).fetchone()
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error(f"获取自选股失败: {e}")
            return None

    def get_all(self) -> List[Dict]:
        """获取所有自选股"""
        try:
            with self._get_conn() as conn:
                rows = conn.execute(
                    "SELECT * FROM watchlist ORDER BY added_at DESC"
                ).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取自选股列表失败: {e}")
            return []

    def update_price(self, code: str, price: float, change_pct: float) -> bool:
        """更新价格"""
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    UPDATE watchlist
                    SET last_price = ?, change_pct = ?, updated_at = ?
                    WHERE code = ?
                """, (price, change_pct, datetime.now().isoformat(), code))
                return True
        except Exception as e:
            logger.error(f"更新价格失败: {e}")
            return False

    def clear_all(self) -> bool:
        """清空自选股"""
        try:
            with self._get_conn() as conn:
                conn.execute("DELETE FROM watchlist")
                return True
        except Exception as e:
            logger.error(f"清空自选股失败: {e}")
            return False


class AlertRepository(BaseRepository):
    """异动记录仓库"""

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL,
                    name TEXT,
                    type TEXT,
                    detail TEXT,
                    time TEXT
                )
            """)

    def add(self, alert: Dict) -> bool:
        """添加异动记录"""
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    INSERT INTO alerts (code, name, type, detail, time)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    alert.get("code"),
                    alert.get("name"),
                    alert.get("type"),
                    alert.get("detail"),
                    alert.get("time", datetime.now().isoformat()),
                ))
                return True
        except Exception as e:
            logger.error(f"添加异动记录失败: {e}")
            return False

    def get_recent(self, limit: int = 20) -> List[Dict]:
        """获取最近的异动记录"""
        try:
            with self._get_conn() as conn:
                rows = conn.execute(
                    "SELECT * FROM alerts ORDER BY time DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取异动记录失败: {e}")
            return []

    def clear_all(self) -> bool:
        """清空异动记录"""
        try:
            with self._get_conn() as conn:
                conn.execute("DELETE FROM alerts")
                return True
        except Exception as e:
            logger.error(f"清空异动记录失败: {e}")
            return False


class CacheRepository(BaseRepository):
    """缓存仓库"""

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    expire_at TEXT
                )
            """)

    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        try:
            with self._get_conn() as conn:
                row = conn.execute(
                    "SELECT * FROM cache WHERE key = ?", (key,)
                ).fetchone()
                if row:
                    # 检查是否过期
                    expire_at = datetime.fromisoformat(row["expire_at"])
                    if datetime.now() > expire_at:
                        self.delete(key)
                        return None
                    return json.loads(row["value"])
                return None
        except Exception as e:
            logger.error(f"获取缓存失败: {e}")
            return None

    def set(self, key: str, value: Any, expire_seconds: int = 300) -> bool:
        """设置缓存"""
        try:
            expire_at = datetime.now().timestamp() + expire_seconds
            with self._get_conn() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO cache (key, value, expire_at)
                    VALUES (?, ?, ?)
                """, (key, json.dumps(value), datetime.fromtimestamp(expire_at).isoformat()))
                return True
        except Exception as e:
            logger.error(f"设置缓存失败: {e}")
            return False

    def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            with self._get_conn() as conn:
                conn.execute("DELETE FROM cache WHERE key = ?", (key,))
                return True
        except Exception as e:
            logger.error(f"删除缓存失败: {e}")
            return False

    def clear_expired(self) -> int:
        """清除过期缓存"""
        try:
            with self._get_conn() as conn:
                result = conn.execute(
                    "DELETE FROM cache WHERE expire_at < ?",
                    (datetime.now().isoformat(),)
                )
                return result.rowcount
        except Exception as e:
            logger.error(f"清除过期缓存失败: {e}")
            return 0
