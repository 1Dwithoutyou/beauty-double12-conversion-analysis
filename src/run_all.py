"""一键复现入口：依次执行清洗、漏斗、趋势切片、人群品类归因与绘图。

运行方式（在项目根目录）：
    .venv\\Scripts\\python.exe src\\run_all.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import importlib

STEPS = [
    "01_clean",
    "02_funnel",
    "03_trend_slices",
    "04_cart_abandon",
    "05_visualize",
]


def main():
    for name in STEPS:
        print("\n" + "#" * 64)
        print(f"# 执行 {name}.py")
        print("#" * 64)
        mod = importlib.import_module(name)
        mod.main()
    print("\n全部步骤执行完毕。结果见 output/figs 与 output/tables。")


if __name__ == "__main__":
    main()
