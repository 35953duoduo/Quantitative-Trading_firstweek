"""
回测报告 & 可视化
"""

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("TkAgg")  # 兼容 Windows
matplotlib.rcParams["font.sans-serif"] = ["SimHei"]  # 中文显示
matplotlib.rcParams["axes.unicode_minus"] = False

from backtest.engine import BacktestResult


def print_report(result: BacktestResult):
    """打印回测摘要"""
    print("=" * 50)
    print(f"  回测报告")
    print("=" * 50)
    print(f"  总收益率:     {result.total_return:.2%}")
    print(f"  年化夏普:     {result.sharpe_ratio:.2f}")
    print(f"  最大回撤:     {result.max_drawdown:.2%}")
    print(f"  胜率:         {result.win_rate:.2%}")
    print(f"  交易次数:     {len(result.trades)}")
    print("=" * 50)


def plot_equity_curve(result: BacktestResult, title: str = "Equity Curve"):
    """绘制权益曲线"""
    if not result.equity_curve:
        print("无回测数据可绘图")
        return

    fig, axes = plt.subplots(2, 1, figsize=(12, 6))

    # 权益曲线
    axes[0].plot(result.dates, result.equity_curve, color="steelblue", linewidth=1)
    axes[0].axhline(y=result.equity_curve[0], color="gray", linestyle="--", alpha=0.7)
    axes[0].set_title(title)
    axes[0].set_ylabel("权益")
    axes[0].grid(True, alpha=0.3)

    # 回撤曲线
    equity_s = type("Series", (), {})  # placeholder
    import pandas as pd
    s = pd.Series(result.equity_curve, index=result.dates)
    peak = s.expanding().max()
    drawdown = (s - peak) / peak
    axes[1].fill_between(result.dates, drawdown, 0, color="red", alpha=0.3)
    axes[1].set_title("回撤")
    axes[1].set_ylabel("Drawdown")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()
