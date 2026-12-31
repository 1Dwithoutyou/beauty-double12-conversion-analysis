"""Step 5：生成 4 张正文图 + 1 张省份附录图。

所有图表直接读取 Step 2~4 产出的汇总表，保证报告数字与代码一致。
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import COLOR, FIG_DIR, TABLE_DIR, ensure_dirs

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def fig1_daily():
    daily = pd.read_csv(TABLE_DIR / "daily_trend.csv", encoding="utf-8-sig")
    x = np.arange(len(daily))
    labels = [d[5:] for d in daily["date"]]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7.2), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12})
    ax1.plot(x, daily["浏览"], color=COLOR["browse"], lw=2, label="浏览量")
    ax1.set_ylabel("浏览量（次/日）", color=COLOR["browse"])
    ax1.tick_params(axis="y", labelcolor=COLOR["browse"])
    i_pre = int(daily.index[daily["date"] == "2023-12-11"][0])
    i_day = int(daily.index[daily["date"] == "2023-12-12"][0])
    ax1.axvspan(i_day - 0.5, i_day + 0.5, color="#FFD166", alpha=0.18)

    ax1b = ax1.twinx()
    ax1b.plot(x, daily["加购"], color=COLOR["cart"], lw=1.8, marker="o", ms=3, label="加购量")
    ax1b.plot(x, daily["购买"], color=COLOR["buy"], lw=2, marker="s", ms=3.5, label="购买量")
    ax1b.set_ylabel("加购 / 购买量（次/日）", color=COLOR["cart"])
    ax1b.tick_params(axis="y", labelcolor=COLOR["cart"])
    ax1b.spines["top"].set_visible(False)
    style_ax(ax1)

    for idx, txt, dy in [(i_pre, "12/11 蓄水", 7500), (i_day, "12/12 爆发", 2500)]:
        ax1.annotate(txt, xy=(idx, daily.loc[idx, "浏览"]),
                     xytext=(idx - 5.5, daily.loc[idx, "浏览"] + dy),
                     arrowprops=dict(arrowstyle="->", color="#444", lw=1),
                     fontsize=10, fontweight="bold")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1b.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", ncol=3, frameon=False)
    ax1.set_title("图1  日级行为趋势与双12「蓄水→爆发」", fontsize=14, fontweight="bold", pad=12)

    ax2.bar(x, daily["PV转购买率%"], color=[COLOR["buy"] if d == "2023-12-12" else COLOR["browse"]
                                          for d in daily["date"]], width=0.65, alpha=0.9)
    ax2.set_ylabel("PV→购买率 (%)")
    ax2.set_xticks(x[::2])
    ax2.set_xticklabels(labels[::2], rotation=45, ha="right", fontsize=9)
    ax2.annotate(f"12/12: {daily.loc[i_day, 'PV转购买率%']:.2f}%",
                 xy=(i_day, daily.loc[i_day, "PV转购买率%"]),
                 xytext=(i_day - 5, daily.loc[i_day, "PV转购买率%"] + 0.2),
                 arrowprops=dict(arrowstyle="->", color="#444"), fontsize=10, fontweight="bold")
    style_ax(ax2)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_daily_trend.png", bbox_inches="tight")
    plt.close(fig)


def fig2_funnel():
    f = pd.read_csv(TABLE_DIR / "funnel_uv.csv", encoding="utf-8-sig")
    colors = [COLOR["browse"], COLOR["fav"], COLOR["cart"], COLOR["buy"]]
    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    y = np.arange(len(f))[::-1]
    ax.barh(y, f["UV"], color=colors, height=0.62)
    for yi, (_, r) in zip(y, f.iterrows()):
        ax.text(r["UV"] + 130, yi, f"{r['UV']:,} 人（占浏览 {r['相对浏览转化率%']:.1f}%）",
                va="center", fontsize=10.5)
    ax.set_yticks(y)
    ax.set_yticklabels(f["层级"], fontsize=11)
    ax.set_xlim(0, f["UV"].max() * 1.42)
    ax.set_xlabel("去重用户数 UV（人）")
    ax.set_title("图2  四层行为漏斗（用户粒度·累计曾发生）", fontsize=14, fontweight="bold", pad=12)
    ax.text(0.01, -0.28,
            "注：收藏与加购在数据中为并行意图分支（收藏→加购达 158.6%），不代表严格先后转化。",
            transform=ax.transAxes, fontsize=9, color="#666")
    style_ax(ax)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_funnel_uv.png", bbox_inches="tight")
    plt.close(fig)


def fig3_hourly():
    h = pd.read_csv(TABLE_DIR / "hourly_trend.csv", encoding="utf-8-sig")
    x = np.arange(24)
    fig, ax1 = plt.subplots(figsize=(12.5, 5.2))
    ax1.axvspan(11.5, 14.5, color=COLOR["buy"], alpha=0.10)
    ax1.axvspan(18.5, 23.5, color=COLOR["cart"], alpha=0.10)
    bars = ax1.bar(x, h["总行为数"], color=COLOR["browse"], alpha=0.55, label="总行为数")
    ax1.set_ylabel("总行为数（次/小时）", color=COLOR["browse"])
    ax1.set_xlabel("小时")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{i:02d}" for i in x], fontsize=9)
    ax1.tick_params(axis="y", labelcolor=COLOR["browse"])

    ax2 = ax1.twinx()
    ax2.plot(x, h["加购转购买率%"], color=COLOR["cart"], lw=2.4, marker="o", ms=4,
             label="加购→购买转化率")
    ax2.set_ylabel("加购→购买转化率 (%)", color=COLOR["cart"])
    ax2.tick_params(axis="y", labelcolor=COLOR["cart"])
    ax2.set_ylim(0, 60)
    ax2.annotate("午间 12-14：转化最高 43.6%", xy=(12, h.loc[12, "加购转购买率%"]),
                 xytext=(12, 53), ha="center", fontsize=9.5, fontweight="bold", color="#333",
                 arrowprops=dict(arrowstyle="->", color="#666", lw=0.9))
    ax2.annotate("晚间 19-23：流量占 38.3%，转化最低 29.0%",
                 xy=(22, h.loc[22, "加购转购买率%"]), xytext=(20.5, 56),
                 ha="center", fontsize=9.5, fontweight="bold", color="#333",
                 arrowprops=dict(arrowstyle="->", color="#666", lw=0.9))
    ax2.spines["top"].set_visible(False)
    style_ax(ax1)
    ax1.set_title("图3  24 小时流量与加购→购买转化率错配", fontsize=14, fontweight="bold", pad=12)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_hourly_conversion.png", bbox_inches="tight")
    plt.close(fig)


def fig4_category():
    c = pd.read_csv(TABLE_DIR / "category_high_cart_low_buy_top10.csv", encoding="utf-8-sig")
    label = c["描述性代号"] + " (ID:" + c["类目ID"].astype(str) + ")"
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    y = np.arange(len(c))[::-1]
    ax.barh(y, c["加购成交率%"], color=COLOR["cart"], alpha=0.85, height=0.62)
    for yi, (_, r) in zip(y, c.iterrows()):
        ax.text(r["加购成交率%"] + 0.6, yi,
                f"{r['加购成交率%']:.1f}%  (加购 {int(r['加购数'])} / 购买 {int(r['购买数'])})",
                va="center", fontsize=9.5)
    ax.set_yticks(y)
    ax.set_yticklabels(label, fontsize=10)
    ax.set_xlim(0, 28)
    ax.set_xlabel("加购成交率 = 购买次数 / 加购次数 (%)")
    ax.set_title("图4  高加购低成交品类 Top10（加购数 ≥ 50）", fontsize=14, fontweight="bold", pad=12)
    ax.text(0.01, -0.20, "注：类目仅有脱敏 ID、无名称，此处以序号代号呈现，不推测实际品类。",
            transform=ax.transAxes, fontsize=9, color="#666")
    style_ax(ax)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "04_category_high_cart_low_buy.png", bbox_inches="tight")
    plt.close(fig)


def appendix_province():
    p = pd.read_csv(TABLE_DIR / "province_behavior.csv", encoding="utf-8-sig").sort_values("总行为数", ascending=False).head(15)
    fig, ax1 = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(p))
    ax1.bar(x, p["总行为数"], color=COLOR["browse"], alpha=0.65)
    ax1.set_xticks(x)
    ax1.set_xticklabels(p["user_geohash"], rotation=40, ha="right", fontsize=9)
    ax1.set_ylabel("总行为数（次）")
    ax2 = ax1.twinx()
    ax2.plot(x, p["加购转购买率%"], color=COLOR["cart"], marker="o", lw=1.8, ms=4)
    ax2.set_ylabel("加购→购买率 (%)", color=COLOR["cart"])
    ax2.tick_params(axis="y", labelcolor=COLOR["cart"])
    ax2.set_ylim(20, 50)
    ax2.spines["top"].set_visible(False)
    style_ax(ax1)
    ax1.set_title("附录图  省份分布与加购→购买率（仅描述性展示）", fontsize=13, fontweight="bold", pad=12)
    ax1.text(0.01, -0.34,
             "数据限制：99.0% 的用户在同一数据集中出现在多个省份，且各省行为量近乎均匀，"
             "省份字段疑似脱敏随机化，不能据此做地域归因或投放建议。",
             transform=ax1.transAxes, fontsize=9, color="#666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "appendix_province.png", bbox_inches="tight")
    plt.close(fig)


def main():
    ensure_dirs()
    for fn in [fig1_daily, fig2_funnel, fig3_hourly, fig4_category, appendix_province]:
        fn()
        print(f"[图] {fn.__name__} 完成")
    print(f"[输出目录] {FIG_DIR}")


if __name__ == "__main__":
    main()
