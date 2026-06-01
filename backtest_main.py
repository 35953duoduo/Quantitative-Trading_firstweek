"""
回测入口 —— 用历史数据验证策略有效性
在实盘前必须经过充分回测!
"""

import pandas as pd

from config.settings import STOCK_POOL, FREQUENCY, INITIAL_CAPITAL
from data.fetcher import fetch_kline
from strategy.examples.ma_cross import MACrossStrategy
from backtest.engine import BacktestEngine
from backtest.analyzer import print_report, plot_equity_curve


def run_backtest(symbols: list[str] = None):
    if symbols is None:
        symbols = STOCK_POOL

    print("=" * 50)
    print("  量化回测系统")
    print("=" * 50)
    print(f"  标的池: {symbols}")
    print(f"  周期: {FREQUENCY}")
    print(f"  初始资金: {INITIAL_CAPITAL:,}")
    print("=" * 50)

    # 初始化策略
    strategy = MACrossStrategy(fast=5, slow=20)
    print(f"\n策略: {strategy.name}")

    for sym in symbols:
        print(f"  拉取 {sym} 数据...")
        df = fetch_kline(sym, FREQUENCY)
        strategy.load_data(sym, df)
        print(f"    {sym}: {len(df)} 条K线, {df.index[0].date()} ~ {df.index[-1].date()}")

    # 执行回测
    print("\n回测中...")
    engine = BacktestEngine(initial_capital=INITIAL_CAPITAL)
    result = engine.run(strategy)

    # 输出报告
    print_report(result)

    # 交易明细
    if result.trades:
        print("\n交易明细:")
        for t in result.trades:
            exit_info = f"卖出价 {t.exit_price:.2f}" if t.exit_price else "持仓中"
            print(f"  {t.symbol:8s}  买入 {t.entry_price:8.2f}  {exit_info}  PnL: {t.pnl:+.2f}  [{t.reason}]")

    # 绘图
    plot_equity_curve(result, title=f"回测: {strategy.name}")

    return result


if __name__ == "__main__":
    result = run_backtest()
