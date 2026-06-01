"""
本地测试数据生成器 —— 用于备用方案，当所有在线接口均失败时使用
生成符合格式的示例K线数据
"""
import pandas as pd
from pathlib import Path
import numpy as np
from datetime import datetime, timedelta


def generate_sample_kline(symbol: str, days: int = 500, start_price: float = 100.0) -> pd.DataFrame:
    """
    生成模拟K线数据
    :param symbol: 股票代码
    :param days: 天数
    :param start_price: 起始价格
    :return: DataFrame with columns [date, open, high, low, close, volume]
    """
    np.random.seed(hash(symbol) % 2**32)  # 确保同一个symbol每次生成相同数据
    
    # 生成日期（仅工作日）
    dates = []
    current = datetime.now() - timedelta(days=days)
    while len(dates) < days:
        if current.weekday() < 5:  # 0-4 是周一到周五
            dates.append(current.date())
        current += timedelta(days=1)
    
    # 生成价格数据（随机游走）
    prices = [start_price]
    for i in range(len(dates) - 1):
        # 日收益率 -2% 到 +2%
        daily_return = np.random.uniform(-0.02, 0.02)
        next_price = prices[-1] * (1 + daily_return)
        prices.append(next_price)
    
    # 生成 OHLCV
    data = []
    for i, date in enumerate(dates):
        close = prices[i]
        # open 随机在 close 附近 ±0.5%
        open_price = close * np.random.uniform(0.995, 1.005)
        # high 和 low
        intraday_volatility = np.random.uniform(0.01, 0.03)
        high = max(open_price, close) * (1 + intraday_volatility)
        low = min(open_price, close) * (1 - intraday_volatility)
        # volume 随机 1000-10000 万手
        volume = int(np.random.uniform(1000, 10000) * 10000)
        
        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': volume,
        })
    
    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    df['symbol'] = symbol
    return df


def save_sample_data(symbol: str, output_dir: Path = None) -> Path:
    """保存示例数据到CSV"""
    if output_dir is None:
        output_dir = Path(__file__).parent / "local"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    df = generate_sample_kline(symbol)
    csv_path = output_dir / f"{symbol}_sample.csv"
    df.to_csv(csv_path)
    print(f"✓ 示例数据已保存: {csv_path}")
    return csv_path


def load_sample_data(symbol: str, data_dir: Path = None) -> pd.DataFrame:
    """加载本地示例数据"""
    if data_dir is None:
        data_dir = Path(__file__).parent / "local"
    
    csv_path = data_dir / f"{symbol}_sample.csv"
    
    if not csv_path.exists():
        # 动态生成
        df = generate_sample_kline(symbol)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(csv_path)
    else:
        df = pd.read_csv(csv_path, index_col=0, parse_dates=True)
    
    return df


if __name__ == "__main__":
    # 为三只股票生成示例数据
    for sym in ["000001", "600519", "000858"]:
        save_sample_data(sym)
