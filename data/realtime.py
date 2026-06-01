"""
实时行情订阅 (初期用轮询方式, 后期可接入 WebSocket)
"""

import time
import pandas as pd
from collections import deque
from threading import Thread, Event


class RealtimeQuote:
    """
    实时行情基类
    初期用定时轮询 akshare 的实时接口
    后期可替换为 QMT / VNPY 的行情推送
    """

    def __init__(self, symbols: list[str], interval: float = 3.0):
        self.symbols = symbols
        self.interval = interval
        self._stop_event = Event()
        self._buffer = {s: deque(maxlen=500) for s in symbols}

    def start(self):
        """启动行情轮询线程"""
        self._thread = Thread(target=self._poll_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def _poll_loop(self):
        while not self._stop_event.is_set():
            try:
                self._poll_once()
            except Exception as e:
                print(f"[Realtime] 轮询异常: {e}")
            time.sleep(self.interval)

    def _poll_once(self):
        """子类重写此方法, 拉取一次实时行情"""
        raise NotImplementedError

    def get_quote(self, symbol: str) -> pd.DataFrame:
        """获取某个 symbol 缓存的最新行情"""
        quotes = list(self._buffer.get(symbol, []))
        return pd.DataFrame(quotes)
