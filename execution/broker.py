"""
券商接口抽象层
统一不同券商的API，对外暴露一致的交易接口
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Order:
    symbol: str
    side: str          # "buy" / "sell"
    price: float
    size: int
    order_type: str = "limit"  # "limit" / "market"


@dataclass
class OrderResult:
    order_id: str
    symbol: str
    side: str
    price: float
    size: int
    filled_size: int = 0
    status: str = "pending"  # pending / filled / cancelled / rejected


class BrokerInterface(ABC):
    """
    券商接口基类
    初期用 Simulator 实现，后期可替换为 QMT / VNPY / IB 等真实接口
    """

    @abstractmethod
    def connect(self):
        """连接券商服务"""
        ...

    @abstractmethod
    def disconnect(self):
        """断开连接"""
        ...

    @abstractmethod
    def submit_order(self, order: Order) -> OrderResult:
        """提交订单"""
        ...

    @abstractmethod
    def cancel_order(self, order_id: str) -> OrderResult:
        """撤单"""
        ...

    @abstractmethod
    def get_position(self, symbol: str) -> int:
        """查询持仓"""
        ...

    @abstractmethod
    def get_account(self) -> dict:
        """查询账户信息"""
        ...

    @abstractmethod
    def get_orders(self) -> list[OrderResult]:
        """查询当日订单"""
        ...
