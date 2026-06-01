"""
交易日志 —— 所有信号、订单、成交记录写入日志文件
"""

from loguru import logger
from pathlib import Path
from config.settings import LOG_DIR


# 移除默认 handler，添加文件 + 控制台输出
logger.remove()
logger.add(
    LOG_DIR / "trade_{time:YYYY-MM-DD}.log",
    rotation="00:00",       # 每天午夜轮转
    retention="90 days",    # 保留90天
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {message}",
    encoding="utf-8",
)
logger.add(
    lambda msg: print(msg, end=""),
    level="INFO",
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    colorize=True,
)


def log_signal(symbol: str, action: str, price: float, reason: str = ""):
    logger.info(f"[SIGNAL] {action:4s} {symbol:8s} @ {price:10.2f}  {reason}")


def log_order(order_id: str, symbol: str, side: str, price: float, size: int, status: str):
    logger.info(f"[ORDER]  {order_id}  {side:4s} {symbol:8s}  {size:5d}股 @ {price:8.2f}  [{status}]")


def log_position(symbol: str, size: int, avg_cost: float, pnl: float):
    logger.info(f"[POS]   {symbol:8s}  持仓:{size:5d}股  成本:{avg_cost:8.2f}  盈亏:{pnl:+.2%}")


def log_account(capital: float, total_value: float, pnl_pct: float):
    logger.info(f"[ACCT]  现金:{capital:12.2f}  总权益:{total_value:12.2f}  累计收益:{pnl_pct:+.2%}")
