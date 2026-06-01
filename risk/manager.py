"""
风险管理模块
- 仓位控制
- 止损/止盈
- 最大回撤监控
"""

from dataclasses import dataclass
from config.settings import MAX_POSITION_PCT, STOP_LOSS_PCT, MAX_DRAWDOWN_PCT


@dataclass
class PositionInfo:
    symbol: str
    size: int
    avg_cost: float
    current_price: float = 0.0


class RiskManager:
    """
    风控管理器
    在所有下单前做风控校验，不通过的订单直接拦截
    """

    def __init__(self, max_position_pct: float = MAX_POSITION_PCT,
                 stop_loss_pct: float = STOP_LOSS_PCT,
                 max_drawdown_pct: float = MAX_DRAWDOWN_PCT):
        self.max_position_pct = max_position_pct
        self.stop_loss_pct = stop_loss_pct
        self.max_drawdown_pct = max_drawdown_pct
        self.positions: dict[str, PositionInfo] = {}
        self.peak_capital: float | None = None

    def can_open(self, symbol: str, capital: float, price: float, size: int) -> tuple[bool, str]:
        """
        检查是否可以开仓
        返回 (通过, 原因)
        """
        # 单票仓位限制
        max_amount = capital * self.max_position_pct
        if size * price > max_amount:
            return False, f"仓位超限: {size * price:.0f} > {max_amount:.0f}"
        return True, ""

    def can_close(self, symbol: str, price: float) -> tuple[bool, str]:
        """检查是否可以平仓 (当前为简化实现)"""
        return True, ""

    def check_stop_loss(self, symbol: str, current_price: float) -> bool:
        """检查是否触发止损"""
        pos = self.positions.get(symbol)
        if pos is None or pos.size <= 0:
            return False
        loss_pct = (current_price - pos.avg_cost) / pos.avg_cost
        return loss_pct <= -self.stop_loss_pct

    def update_drawdown(self, current_capital: float) -> bool:
        """
        更新最大回撤监控
        返回 True 表示回撤在安全范围内
        """
        if self.peak_capital is None or current_capital > self.peak_capital:
            self.peak_capital = current_capital
        dd = (current_capital - self.peak_capital) / self.peak_capital
        return dd > -self.max_drawdown_pct
