"""
全局配置 —— 所有模块共用的参数集中管理
"""

import os
from pathlib import Path

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent

# 数据目录
DATA_DIR = ROOT_DIR / "data" / "local"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ===== 市场配置 =====
# 交易标的池 (初期用小票池降低复杂度)
STOCK_POOL = [
    "000001",  # 平安银行
    "600519",  # 贵州茅台
    "000858",  # 五粮液
]

# K线周期: 1m / 5m / 15m / 30m / 60m / 1d
FREQUENCY = "1d"

# ===== 资金与风控 =====
INITIAL_CAPITAL = 100_000   # 初始资金 (模拟)
MAX_POSITION_PCT = 0.3     # 单只股票最大仓位 30%
MAX_DRAWDOWN_PCT = 0.2     # 最大回撤 20%, 触发即暂停交易
STOP_LOSS_PCT = 0.05       # 单笔止损 5%

# ===== 交易成本 =====
COMMISSION_RATE = 0.0003   # 佣金 万三
STAMP_TAX_RATE = 0.001     # 印花税 千一 (仅卖出)
SLIPPAGE = 0.001           # 滑点 千一

# ===== 实盘 vs 模拟 =====
TRADE_MODE = "paper"       # "paper" 模拟交易 | "live" 实盘(慎用!)

# ===== 日志 =====
LOG_DIR = ROOT_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
