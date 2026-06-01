"""
模拟交易器 —— 在无真实券商账户时模拟订单撮合
"""

import uuid
from dataclasses import dataclass, field
from execution.broker import BrokerInterface, Order, OrderResult
from config.settings import INITIAL_CAPITAL, COMMISSION_RATE, STAMP_TAX_RATE, SLIPPAGE


class Simulator(BrokerInterface):
    """
    模拟交易器
    - 以最新市价撮合 (含滑点)
    - 扣减手续费和印花税
    - 维护模拟账户的现金和持仓
    """

    def __init__(self, initial_capital: float = INITIAL_CAPITAL):
        self.capital = initial_capital
        self.initial_capital = initial_capital
        self.positions: dict[str, int] = {}
        self.orders: list[OrderResult] = []
        self._last_prices: dict[str, float] = {}
        self._connected = False

    def connect(self):
        self._connected = True
        print("[Simulator] 模拟交易器已连接")

    def disconnect(self):
        self._connected = False
        print("[Simulator] 模拟交易器已断开")

    def update_price(self, symbol: str, price: float):
        """更新最新市价 (由行情模块调用)"""
        self._last_prices[symbol] = price

    def submit_order(self, order: Order) -> OrderResult:
        if not self._connected:
            return OrderResult("", order.symbol, order.side, order.price, order.size, status="rejected")

        last_price = self._last_prices.get(order.symbol, order.price)
        fill_price = last_price * (1 + SLIPPAGE) if order.side == "buy" else last_price * (1 - SLIPPAGE)

        result = OrderResult(
            order_id=str(uuid.uuid4())[:8],
            symbol=order.symbol,
            side=order.side,
            price=fill_price,
            size=order.size,
            filled_size=0,
            status="pending",
        )

        if order.side == "buy":
            cost = fill_price * order.size * (1 + COMMISSION_RATE)
            if cost <= self.capital:
                self.capital -= cost
                self.positions[order.symbol] = self.positions.get(order.symbol, 0) + order.size
                result.filled_size = order.size
                result.status = "filled"
            else:
                result.status = "rejected"
        else:
            if self.positions.get(order.symbol, 0) >= order.size:
                revenue = fill_price * order.size * (1 - COMMISSION_RATE - STAMP_TAX_RATE)
                self.capital += revenue
                self.positions[order.symbol] -= order.size
                result.filled_size = order.size
                result.status = "filled"
            else:
                result.status = "rejected"

        self.orders.append(result)
        return result

    def cancel_order(self, order_id: str) -> OrderResult:
        return OrderResult(order_id, "", "", 0, 0, status="cancelled")

    def get_position(self, symbol: str) -> int:
        return self.positions.get(symbol, 0)

    def get_account(self) -> dict:
        return {
            "capital": self.capital,
            "initial_capital": self.initial_capital,
            "positions": self.positions.copy(),
        }

    def get_orders(self) -> list[OrderResult]:
        return self.orders
