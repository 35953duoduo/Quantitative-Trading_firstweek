"""
本地数据缓存管理
避免重复请求网络数据，降低对免费API的压力
"""

import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from config.settings import DATA_DIR


class LocalCache:
    """简单的本地数据缓存"""

    def __init__(self, cache_dir: Path = DATA_DIR):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, symbol: str, freq: str) -> Path:
        return self.cache_dir / f"{symbol}_{freq}.parquet"

    def get(self, symbol: str, freq: str) -> pd.DataFrame | None:
        path = self._path(symbol, freq)
        if path.exists():
            return pd.read_parquet(path)
        return None

    def save(self, symbol: str, freq: str, df: pd.DataFrame):
        path = self._path(symbol, freq)
        df.to_parquet(path)

    def is_fresh(self, symbol: str, freq: str, max_age_hours: int = 4) -> bool:
        """检查缓存是否仍然有效"""
        path = self._path(symbol, freq)
        if not path.exists():
            return False
        mtime = datetime.fromtimestamp(path.stat().st_mtime)
        return (datetime.now() - mtime) < timedelta(hours=max_age_hours)

    def update(self, symbol: str, freq: str, new_df: pd.DataFrame):
        """增量更新缓存: 合并新数据并按日期去重"""
        old = self.get(symbol, freq)
        if old is not None:
            combined = pd.concat([old, new_df])
            combined = combined[~combined.index.duplicated(keep="last")]
            combined.sort_index(inplace=True)
        else:
            combined = new_df
        self.save(symbol, freq, combined)
