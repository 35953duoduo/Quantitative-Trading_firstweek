"""
数据获取层 —— 从免费数据源拉取行情、财报、资金流向等数据
支持多数据源降级方案：先尝试在线接口，失败后自动降级到本地数据
"""
import os
os.environ['HTTP_PROXY'] = ''
os.environ['HTTPS_PROXY'] = ''
os.environ['NO_PROXY'] = '*'
import akshare as ak
import pandas as pd
from pathlib import Path
from config.settings import DATA_DIR, FREQUENCY
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time
import warnings
from mootdx.quotes import Quotes

# 将周期转换为 akshare 参数
_FREQ_MAP = {"1d": "daily", "1m": "1", "5m": "5", "15m": "15", "30m": "30", "60m": "60"}

# 全局会话（初始化一次）
_REQUESTS_SESSION = None


def _get_session() -> requests.Session:
    """获取或初始化带有重试策略的全局请求会话"""
    global _REQUESTS_SESSION
    
    if _REQUESTS_SESSION is not None:
        return _REQUESTS_SESSION
    
    # 构造带默认头部与重试策略的 Session
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "max-age=0",
        "Referer": "https://quote.eastmoney.com/",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
    })
    
    # 重试策略：5次重试，指数退避（0.5秒起）
    retries = Retry(
        total=5,
        backoff_factor=0.5,
        status_forcelist=(500, 502, 503, 504),
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(max_retries=retries)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    
    # 覆盖 requests.api.request，使 akshare 的 requests.get/request 使用此 session
    def _session_request(method, url, **kwargs):
        if "timeout" not in kwargs:
            kwargs["timeout"] = 30  # 增加超时到30秒
        return session.request(method, url, **kwargs)
    
    requests.api.request = _session_request
    _REQUESTS_SESSION = session
    return session


def _fetch_from_eastmoney(symbol: str, period: str, adjust: str) -> pd.DataFrame:
    """尝试使用通达信 (mootdx) 获取K线数据，作为东方财富替代实现

    :param symbol: 股票代码
    :param period: 与旧实现兼容的 period 字符串 (例如 'daily' 或 '1')
    :param adjust: 'qfq'/'hfq'/''
    :return: pd.DataFrame(date, open, high, low, close, volume, amount)
    """
    _ = _get_session()

    # 反推原始 freq（如 '1d','1m'）以便映射到通达信频率
    inv_map = {v: k for k, v in _FREQ_MAP.items()}
    freq_key = inv_map.get(period, period)

    # 通达信频率映射（按要求）
    tdx_map = {
        "1m": 8,
        "5m": 0,
        "15m": 1,
        "30m": 2,
        "60m": 3,
        "1d": 9,
        "1w": 5,
        "1M": 6,
    }

    # 兼容小写月计数
    if freq_key == "1m":
        tdx_freq = tdx_map["1m"]
    else:
        # 尝试直接匹配, 若失败默认使用日线
        tdx_freq = tdx_map.get(freq_key, 9)

    # 自动区分市场（仅用于打印/日志目的，这里 mootdx 不要求市场前缀）
    market = "sh" if symbol.startswith("6") else "sz"

    try:
        # 创建通达信客户端，启用心跳、自动重连与多线程，超时15秒
        client = Quotes.factory(timeout=15, heartbeat=True, auto_retry=True, multithread=True, bestip=True)

        # 传递复权参数给 mootdx (若 mootdx 支持则会被使用)
        kwargs = {}
        if adjust == "qfq":
            kwargs["fq"] = "qfq"
        elif adjust == "hfq":
            kwargs["fq"] = "hfq"

        # 获取最近 2000 条 K 线
        df = client.bars(symbol=symbol, frequency=tdx_freq, start=0, offset=2000, **kwargs)

        if df is None or df.empty:
            print(f"  [通达信] ✗ 返回空数据")
            raise ValueError(f"通达信返回空数据: {symbol}")

        # 通用列规范化：确保包含 date, open, high, low, close, volume, amount
        # mootdx 返回 DataFrame 可能包含 'datetime' 列或以 datetime index
        if "datetime" in df.columns:
            df["date"] = pd.to_datetime(df["datetime"])
        else:
            # 若索引为时间索引，重置索引以得到日期列
            if df.index.dtype.kind == "M":
                df = df.reset_index()
                df.rename(columns={df.columns[0]: "date"}, inplace=True)
            elif "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"])
            else:
                # 尝试使用年/月/日/h/m 列拼接
                if {"year", "month", "day"}.issubset(set(df.columns)):
                    df["date"] = pd.to_datetime(df["year"].astype(str) + "-" + df["month"].astype(str) + "-" + df["day"].astype(str))
                else:
                    raise ValueError("无法识别通达信返回的日期格式")

        out = pd.DataFrame()
        out["date"] = pd.to_datetime(df["date"])
        # 数值列可能命名为 open/close/high/low 或 Open/Close 等
        for src, dst in (("open", "open"), ("high", "high"), ("low", "low"), ("close", "close")):
            if src in df.columns:
                out[dst] = df[src].astype(float)
            else:
                # 大写首字母尝试
                if src.capitalize() in df.columns:
                    out[dst] = df[src.capitalize()].astype(float)
                else:
                    out[dst] = pd.Series([float("nan")] * len(df))

        # volume 字段在 mootdx 中可能为 'volume' 或 'vol'
        if "volume" in df.columns:
            out["volume"] = df["volume"].astype(int)
        elif "vol" in df.columns:
            out["volume"] = df["vol"].astype(int)
        else:
            out["volume"] = pd.Series([0] * len(df))

        # amount 成交额
        if "amount" in df.columns:
            out["amount"] = df["amount"].astype(float)
        elif "money" in df.columns:
            out["amount"] = df["money"].astype(float)
        else:
            out["amount"] = pd.Series([0.0] * len(df))

        # 设置索引为 date
        out.set_index("date", inplace=True)

        # 最终验证列完整性
        required = ["open", "high", "low", "close", "volume", "amount"]
        for c in required:
            if c not in out.columns:
                raise ValueError(f"通达信返回的数据缺少列: {c}")

        print(f"  [通达信] ✓ 获取成功")
        return out
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        print(f"  [通达信] ✗ {msg}")
        raise


def _fetch_from_sina(symbol: str) -> pd.DataFrame:
    """尝试从新浪获取数据"""
    _ = _get_session()
    try:
        # 尝试使用 akshare 的新浪接口
        if hasattr(ak, 'stock_zh_a_sina'):
            df = ak.stock_zh_a_sina(symbol=symbol)
        else:
            # 如果没有这个接口，尝试直接调用
            raise AttributeError("stock_zh_a_sina not available")
        
        # 标准化列名
        if "日期" in df.columns:
            df.rename(columns={
                "日期": "date", "开盘": "open", "收盘": "close",
                "最高": "high", "最低": "low", "成交量": "volume",
            }, inplace=True)
        
        print(f"  [新浪] ✓ 获取 {symbol} 成功 ({len(df)} 条K线)")
        return df
    except Exception as e:
        print(f"  [新浪] ✗ {type(e).__name__}: {str(e)[:80]}")
        raise


def _fetch_from_tencent(symbol: str) -> pd.DataFrame:
    """尝试从腾讯获取数据"""
    _ = _get_session()
    try:
        if hasattr(ak, 'stock_zh_a_tencent'):
            df = ak.stock_zh_a_tencent(symbol=symbol)
        else:
            raise AttributeError("stock_zh_a_tencent not available")
        
        print(f"  [腾讯] ✓ 获取 {symbol} 成功 ({len(df)} 条K线)")
        return df
    except Exception as e:
        print(f"  [腾讯] ✗ {type(e).__name__}: {str(e)[:80]}")
        raise


def _fetch_from_local_csv(symbol: str) -> pd.DataFrame:
    """从本地CSV加载备用数据（自动生成示例数据）"""
    try:
        from data.sample_data_generator import load_sample_data
        df = load_sample_data(symbol)
        print(f"  [本地CSV] ✓ 加载 {symbol} 备用数据 ({len(df)} 条K线)")
        print(f"  ⚠️  警告：使用本地生成的模拟数据，不是真实行情！")
        return df
    except Exception as e:
        print(f"  [本地CSV] ✗ {type(e).__name__}: {str(e)[:80]}")
        raise


def fetch_kline(symbol: str, freq: str = FREQUENCY, adjust: str = "qfq") -> pd.DataFrame:
    """
    获取单只股票的历史K线数据 —— 多数据源降级方案
    
    优先级：
    1. 东方财富（akshare stock_zh_a_hist）
    2. 新浪
    3. 腾讯
    4. 本地CSV备用数据（自动生成）
    
    :param symbol: 股票代码 ('000001' 或 '600519')
    :param freq: 周期 ('1d' / '1m' / '5m' 等)
    :param adjust: 复权 ('qfq' 前复权 | 'hfq' 后复权 | '' 不复权)
    :return: DataFrame with columns [date, open, high, low, close, volume, symbol]
    """
    period = _FREQ_MAP.get(freq, "daily")
    
    print(f"  正在获取 {symbol} 的K线数据 (周期: {freq})...")
    
    # 尝试多个在线数据源
    sources = [
        lambda: _fetch_from_eastmoney(symbol, period, adjust),
        lambda: _fetch_from_sina(symbol),
        lambda: _fetch_from_tencent(symbol),
        lambda: _fetch_from_local_csv(symbol),  # 最后的降级方案
    ]
    
    last_exc = None
    for source_func in sources:
        try:
            df = source_func()
            break
        except Exception as e:
            last_exc = e
            continue
    else:
        # 所有源都失败
        raise ConnectionError(
            f"无法获取 {symbol} 的数据。所有在线数据源均失败，本地备用数据也生成失败。\n"
            f"最后错误: {last_exc}"
        )
    
    # 标准化 DataFrame 格式
    if "date" not in df.columns and df.index.name == "date":
        df = df.reset_index()
    
    required_cols = ["date", "open", "high", "low", "close", "volume"]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"返回的DataFrame缺少必需的列: {col}")
    
    # 确保列类型正确
    df["date"] = pd.to_datetime(df["date"])
    df.set_index("date", inplace=True)
    df["symbol"] = symbol
    
    # 确保数值列是浮点型
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].astype(float)
    df["volume"] = df["volume"].astype(int)
    
    return df


def fetch_index_kline(index_code: str = "000001", freq: str = FREQUENCY) -> pd.DataFrame:
    """
    获取指数K线 (上证/深证/创业板等)
    index_code: '000001' 上证指数 | '399001' 深证成指
    """
    df = ak.stock_zh_index_daily(symbol=f"sh{index_code}")
    df.rename(columns={"date": "date"}, inplace=True)
    df["date"] = pd.to_datetime(df["date"])
    df.set_index("date", inplace=True)
    return df


def save_to_parquet(df: pd.DataFrame, name: str):
    """保存数据到本地 parquet 文件"""
    path = DATA_DIR / f"{name}.parquet"
    df.to_parquet(path)
    return path


def load_from_parquet(name: str) -> pd.DataFrame:
    """从本地读取 parquet"""
    path = DATA_DIR / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"数据文件不存在: {path}")
    return pd.read_parquet(path)
