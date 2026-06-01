"""
回测引擎 —— 用历史数据模拟真实交易
"""

import pandas as pd
from dataclasses import dataclass, field
from strategy.base import BaseStrategy, Signal

from config.settings import (
    INITIAL_CAPITAL, COMMISSION_RATE, STAMP_TAX_RATE, SLIPPAGE,
    MAX_POSITION_PCT, STOP_LOSS_PCT,
)


@dataclass
class Trade:
    """单笔交易记录"""
    symbol: str
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp | None = None
    entry_price: float = 0.0
    exit_price: float = 0.0
    size: int = 0
    pnl: float = 0.0
    reason: str = ""


@dataclass
class BacktestResult:
    """回测结果"""
    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)
    dates: list[pd.Timestamp] = field(default_factory=list)
    total_return: float = 0.0
    sharpe_ratio: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0


class BacktestEngine:
    """
    向量化事件驱动的回测引擎
    按K线逐根遍历，模拟撮合
    """

    def __init__(self, initial_capital: float = INITIAL_CAPITAL):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.position: dict[str, int] = {}  # symbol -> 持仓股数
        self.trades: list[Trade] = []
        self.equity_curve: list[float] = []
        self.dates: list[pd.Timestamp] = []

    def run(self, strategy: BaseStrategy) -> BacktestResult:
        """执行回测"""
        self._reset()

        symbols = list(strategy.data.keys())
        if not symbols:
            return BacktestResult()

        # 取所有股票的公共日期范围
        common_idx = strategy.data[symbols[0]].index
        for idx in range(len(common_idx)):
            date = common_idx[idx]
            self.dates.append(date)

            for sym in symbols:
                signal = strategy.on_bar(sym, idx)
                if signal.action == Signal.BUY:
                    self._buy(signal)
                elif signal.action == Signal.SELL:
                    self._sell(signal)

            # 计算当前总权益
            equity = self._calc_equity(idx, symbols, strategy.data)
            self.equity_curve.append(equity)

        return self._gen_result()

    def _buy(self, signal: Signal):
        if self.position.get(signal.symbol, 0) > 0:
            return  # 已有持仓,不重复买入 (简化处理)
        price = signal.price * (1 + SLIPPAGE)
        cost = price * signal.size + price * signal.size * COMMISSION_RATE
        if cost <= self.capital:
            self.capital -= cost
            self.position[signal.symbol] = signal.size
            self.trades.append(Trade(
                symbol=signal.symbol, entry_time=pd.Timestamp.now(),
                entry_price=price, size=signal.size, reason=signal.reason,
            ))

    def _sell(self, signal: Signal):
        size = self.position.get(signal.symbol, 0)
        if size <= 0:
            return
        price = signal.price * (1 - SLIPPAGE)
        revenue = price * size - price * size * (COMMISSION_RATE + STAMP_TAX_RATE)
        self.capital += revenue
        self.position[signal.symbol] = 0

        # 撮合最近的未平仓交易
        for t in reversed(self.trades):
            if t.symbol == signal.symbol and t.exit_time is None:
                t.exit_time = pd.Timestamp.now()
                t.exit_price = price
                t.pnl = (price - t.entry_price) * size - price * size * (COMMISSION_RATE + STAMP_TAX_RATE)
                break

    def _calc_equity(self, idx: int, symbols: list[str], data: dict[str, pd.DataFrame]) -> float:
        equity = self.capital
        for sym, size in self.position.items():
            if size > 0 and idx < len(data[sym]):
                equity += size * data[sym].iloc[idx]["close"]
        return equity

    def _gen_result(self) -> BacktestResult:
        result = BacktestResult()
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.dates = self.dates

        if len(self.equity_curve) > 1:
            returns = pd.Series(self.equity_curve).pct_change().dropna()
            result.total_return = (self.equity_curve[-1] / self.initial_capital) - 1

            # 年化夏普 (假设日线)
            if returns.std() > 0:
                result.sharpe_ratio = (returns.mean() / returns.std()) * (252 ** 0.5)

            # 最大回撤
            peak = pd.Series(self.equity_curve).expanding().max()
            dd = (pd.Series(self.equity_curve) - peak) / peak
            result.max_drawdown = dd.min()

        closes = [t for t in self.trades if t.exit_time is not None]
        if closes:
            wins = sum(1 for t in closes if t.pnl > 0)
            result.win_rate = wins / len(closes)

        return result

    def _reset(self):
        self.capital = self.initial_capital
        self.position = {}
        self.trades = []
        self.equity_curve = []
        self.dates = []
