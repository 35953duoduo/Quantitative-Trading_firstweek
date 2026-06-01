"""
收益报告 —— 定期生成交易统计和绩效报告
"""

import pandas as pd
from datetime import datetime, timedelta


def daily_report(trades: list, capital: float, positions: dict):
    """生成每日简要报告"""
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"\n{'='*40}")
    print(f"  日报 - {today}")
    print(f"{'='*40}")
    print(f"  现金:     {capital:>12,.2f}")
    print(f"  持仓数:   {len(positions):>8}")
    print(f"  今日成交: {len(trades):>8}")
    print(f"{'='*40}\n")


def monthly_summary(trades: list, equity_curve: list):
    """生成月度绩效摘要"""
    if not equity_curve or len(equity_curve) < 2:
        print("数据不足，无法生成月度报告")
        return

    total_return = (equity_curve[-1] / equity_curve[0]) - 1

    # 月度收益
    s = pd.Series(equity_curve)
    monthly = s.resample("M").last() if hasattr(s.index, "month") else None

    print(f"\n{'='*40}")
    print(f"  月度绩效")
    print(f"{'='*40}")
    print(f"  累计收益: {total_return:+.2%}")
    print(f"  总交易数: {len(trades)}")
    print(f"{'='*40}\n")
