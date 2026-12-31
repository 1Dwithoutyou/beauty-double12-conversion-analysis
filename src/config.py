"""项目公共配置：路径、字段口径、绘图样式。

所有路径基于本文件位置推导，保证换机器后仍可复现。
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无界面环境也能导出图片
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
FIG_DIR = OUTPUT_DIR / "figs"
TABLE_DIR = OUTPUT_DIR / "tables"

RAW_CSV = DATA_DIR / "美妆用户行为数据集【脱敏】.csv"
CLEAN_CSV = TABLE_DIR / "cleaned_behavior.csv"

# 行为编码（数据集官方定义）
BEHAVIOR_NAME = {1: "浏览", 2: "收藏", 3: "加购", 4: "购买"}

# 异常用户判定口径：纯浏览且浏览量 > 300（已与用户确认）
PURE_VIEW_PV_THRESHOLD = 300

# 省份规范表述（港澳台均属中国，图中统一使用规范简称）
PROVINCE_STD = {
    "香港特别行政区": "中国香港",
    "澳门特别行政区": "中国澳门",
    "台湾省": "中国台湾",
}

# 中文字体：Windows 自带微软雅黑 / 黑体，Linux 可回退 Noto Sans SC
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.dpi"] = 150
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25
plt.rcParams["grid.linestyle"] = "--"

COLOR = {
    "browse": "#4C78A8",
    "fav": "#F58518",
    "cart": "#E45756",
    "buy": "#54A24B",
    "accent": "#B279A2",
    "gray": "#8C8C8C",
}


def ensure_dirs() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
