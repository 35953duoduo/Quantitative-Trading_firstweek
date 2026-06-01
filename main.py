"""
实盘/模拟交易入口
启动后持续运行: 拉取行情 → 运行策略 → 产生信号 → 执行下单
"""

import time
import pandas as pd
from datetime import datetime

from config.settings import STOCK_POOL, FREQUENCY, TRADE_MODE
from data.fetcher import fetch_kline
from data.storage import LocalCache
from data.realtime import RealtimeQuote
from strategy.examples.ma_cross import MACrossStrategy
from execution.simulator import Simulator
from execution.broker import Order
from risk.manager import RiskManager
from monitor.logger import log_signal, log_order, log_account


class TradingEngine:
    """
    交易引擎 —— 串联行情、策略、风控、执行
    """

    def __init__(self, symbols: list[str] = None):
        self.symbols = symbols or STOCK_POOL
        self.strategies: dict = {}     # symbol -> strategy
        self.broker = Simulator()
        self.risk_mgr = RiskManager()
        self.cache = LocalCache()
        self._running = False

    def init_strategy(self):
        """初始化每个标的的策略实例"""
        for sym in self.symbols:
            strategy = MACrossStrategy(fast=5, slow=20)
            # 加载历史数据到策略
            df = self.cache.get(sym, FREQUENCY)
            if df is None:
                print(f"[Init] 拉取 {sym} 历史数据...")
                df = fetch_kline(sym, FREQUENCY)
                self.cache.save(sym, FREQUENCY, df)
            strategy.load_data(sym, df)
            self.strategies[sym] = strategy
        print(f"[Init] {len(self.strategies)} 个策略已就绪")

    def start(self):
        """启动交易引擎"""
        print(f"[Engine] 交易模式: {TRADE_MODE}")
        self.broker.connect()
        self._running = True

        # 初始化: 用最新数据跑一遍策略
        self.init_strategy()

        print("[Engine] 开始运行... (Ctrl+C 停止)")

        try:
            while self._running:
                self._tick()
                # 日线级别: 每天盘后跑一次即可
                # 分钟级别: 调整 sleep 间隔
                if FREQUENCY == "1d":
                    self._running = False  # 日线回测模式, 跑完就停
                    break
                time.sleep(60)  # 分钟级别每60秒刷新
        except KeyboardInterrupt:
            print("\n[Engine] 收到停止信号")
        finally:
            self.broker.disconnect()
            self._summary()

    def _tick(self):
        """每个 tick 执行一次"""
        for sym in self.symbols:
            # 刷新最新行情
            df = fetch_kline(sym, FREQUENCY)
            self.cache.update(sym, FREQUENCY, df)

            # 运行策略
            strategy = self.strategies[sym]
            strategy.load_data(sym, df)
            idx = len(df) - 1
            signal = strategy.on_bar(sym, idx)

            current_price = df.iloc[idx]["close"]
            self.broker.update_price(sym, current_price)

            if signal.action == signal.BUY:
                self._handle_buy(signal, strategy)
            elif signal.action == signal.SELL:
                self._handle_sell(signal)

    def _handle_buy(self, signal, strategy):
        """处理买入信号"""
        log_signal(signal.symbol, "BUY", signal.price, signal.reason)

        # 风控检查
        account = self.broker.get_account()
        ok, reason = self.risk_mgr.can_open(signal.symbol, account["capital"], signal.price, signal.size)
        if not ok:
            print(f"[Risk] 开仓被拦截: {reason}")
            return

        # 计算仓位
        size = strategy.calc_position_size(account["capital"], signal.price, 0.3)
        order = Order(symbol=signal.symbol, side="buy", price=signal.price, size=size)
        result = self.broker.submit_order(order)
        log_order(result.order_id, signal.symbol, "buy", result.price, result.size, result.status)

    def _handle_sell(self, signal):
        """处理卖出信号"""
        log_signal(signal.symbol, "SELL", signal.price, signal.reason)

        size = self.broker.get_position(signal.symbol)
        if size <= 0:
            return
        order = Order(symbol=signal.symbol, side="sell", price=signal.price, size=size)
        result = self.broker.submit_order(order)
        log_order(result.order_id, signal.symbol, "sell", result.price, result.size, result.status)

    def _summary(self):
        """打印交易摘要"""
        account = self.broker.get_account()
        total_value = account["capital"]
        for sym, size in account["positions"].items():
            price = self.broker._last_prices.get(sym, 0)
            total_value += size * price
        pnl_pct = (total_value - account["initial_capital"]) / account["initial_capital"]
        log_account(account["capital"], total_value, pnl_pct)


if __name__ == "__main__":
    engine = TradingEngine()
    engine.start()
