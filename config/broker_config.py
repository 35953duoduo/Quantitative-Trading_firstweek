"""
券商接口配置
初期使用模拟交易 (simulator), 后期接入真实券商API
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ===== 华泰 QMT / MiniQMT =====
QMT = {
    "userdata_dir": os.getenv("QMT_USERDATA_DIR", r"D:\QMT\userdata"),
    "account": os.getenv("QMT_ACCOUNT", ""),
    "password": os.getenv("QMT_PASSWORD", ""),
}

# ===== VNPY (CTP/CTPTEST) =====
VNPY = {
    "username": os.getenv("VNPY_USERNAME", ""),
    "password": os.getenv("VNPY_PASSWORD", ""),
    "brokerid": os.getenv("VNPY_BROKERID", ""),
    "td_address": os.getenv("VNPY_TD_ADDRESS", ""),
    "md_address": os.getenv("VNPY_MD_ADDRESS", ""),
}

# ===== 东方财富 (easytrader, 非官方, 仅供学习) =====
EAST_MONEY = {
    "username": os.getenv("EAST_MONEY_USERNAME", ""),
    "password": os.getenv("EAST_MONEY_PASSWORD", ""),
}
