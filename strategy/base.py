"""
策略基类 —— 所有策略继承此基类
"""

from abc import ABC, abstractmethod
import pandas as pd


class Signal:
    """交易信号"""
    BUY = 1
    SELL = -1
    HOLD = 0

    def __init__(self, action: int, symbol: str, price: float, size: int = 0, reason: str = ""):
        self.action = action
        self.symbol = symbol
        self.price = price
        self.size = size
        self.reason = reason

    def __repr__(self):
        action_name = {self.BUY: "BUY", self.SELL: "SELL", self.HOLD: "HOLD"}
        return f"Signal({action_name[self.action]}, {self.symbol}, price={self.price}, size={self.size})"


class BaseStrategy(ABC):
    """
    策略基类
    子类需要实现 on_bar() 方法
    """

    def __init__(self, name: str = "BaseStrategy"):
        self.name = name
        self.data: dict[str, pd.DataFrame] = {}  # symbol -> DataFrame

    def load_data(self, symbol: str, df: pd.DataFrame):
        """加载一只股票的K线数据"""
        self.data[symbol] = df

    @abstractmethod
    def on_bar(self, symbol: str, idx: int) -> Signal:
        """
        K线回调 —— 每根K线调用一次
        idx: 当前K线在 DataFrame 中的位置索引
        返回交易信号
        """
        ...

    def calc_position_size(self, capital: float, price: float, max_pct: float) -> int:
        """计算买入股数 (100股整数倍)"""
        amount = capital * max_pct
        lots = int(amount / (price * 100)) * 100
        return max(lots, 100)
