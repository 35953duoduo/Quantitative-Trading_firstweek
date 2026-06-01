"""
示例策略: 双均线交叉 (金叉买入 / 死叉卖出)
最简单的趋势跟踪策略，用于验证框架是否跑通
"""

import pandas as pd
from strategy.base import BaseStrategy, Signal


class MACrossStrategy(BaseStrategy):
    """
    金叉: 短周期均线上穿长周期均线 → 买入
    死叉: 短周期均线下穿长周期均线 → 卖出
    """

    def __init__(self, fast: int = 5, slow: int = 20):
        super().__init__(name=f"MA_Cross({fast},{slow})")
        self.fast = fast
        self.slow = slow

    def on_bar(self, symbol: str, idx: int) -> Signal:
        df = self.data[symbol]

        if idx < self.slow + 1:
            return Signal(Signal.HOLD, symbol, df.iloc[idx]["close"])

        close = df.iloc[idx]["close"]
        ma_fast = df["close"].iloc[idx - self.fast + 1 : idx + 1].mean()
        ma_slow = df["close"].iloc[idx - self.slow + 1 : idx + 1].mean()

        prev_ma_fast = df["close"].iloc[idx - self.fast : idx].mean()
        prev_ma_slow = df["close"].iloc[idx - self.slow : idx].mean()

        # 金叉: 快线上穿慢线
        if prev_ma_fast <= prev_ma_slow and ma_fast > ma_slow:
            return Signal(Signal.BUY, symbol, close, reason="金叉买入")

        # 死叉: 快线下穿慢线
        if prev_ma_fast >= prev_ma_slow and ma_fast < ma_slow:
            return Signal(Signal.SELL, symbol, close, reason="死叉卖出")

        return Signal(Signal.HOLD, symbol, close)
