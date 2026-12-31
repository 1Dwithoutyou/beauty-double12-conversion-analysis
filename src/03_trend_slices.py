"""Step 3：日级趋势、双12蓄水/爆发对比、24小时切片与省份描述性统计。"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import CLEAN_CSV, TABLE_DIR, ensure_dirs


def behavior_pivot(df: pd.DataFrame, key: str) -> pd.DataFrame:
    """按指定维度汇总四类行为次数、总 UV 与关键转化率。"""
    cnt = (
        df.pivot_table(index=key, columns="behavior_type", values="user_id",
                       aggfunc="size", fill_value=0)
        .reindex(columns=[1, 2, 3, 4], fill_value=0)
        .rename(columns={1: "浏览", 2: "收藏", 3: "加购", 4: "购买"})
    )
    uv = df.groupby(key)["user_id"].nunique().rename("总UV")
    out = cnt.join(uv)
    out["总行为数"] = out[["浏览", "收藏", "加购", "购买"]].sum(axis=1)
    out["PV转购买率%"] = (out["购买"] / out["浏览"] * 100).round(3)
    out["加购转购买率%"] = (out["购买"] / out["加购"] * 100).round(2)
    return out.reset_index()


def main() -> None:
    ensure_dirs()
    print("=" * 60)
    print("Step 3  日级趋势 / 双12对比 / 时段 / 省份")
    print("=" * 60)
    df = pd.read_csv(CLEAN_CSV, encoding="utf-8-sig")

    # ---- 日级 ----
    daily = behavior_pivot(df, "date")
    daily.to_csv(TABLE_DIR / "daily_trend.csv", index=False, encoding="utf-8-sig")
    print("[日级] 行为量最高 5 天：")
    print(daily.sort_values("总行为数", ascending=False).head(5).to_string(index=False))

    # ---- 双12阶段对比 ----
    def phase(d: str) -> str:
        if d == "2023-12-11":
            return "蓄水日(12/11)"
        if d == "2023-12-12":
            return "爆发日(12/12)"
        if d <= "2023-12-10":
            return "平日(11/18-12/10)"
        return "节后(12/13-12/18)"

    df["phase"] = df["date"].map(phase)
    phase_stat = behavior_pivot(df, "phase").set_index("phase")
    phase_uv = df.groupby("phase")["user_id"].nunique().rename("阶段独立UV")
    phase_stat = phase_stat.join(phase_uv)
    order = ["平日(11/18-12/10)", "蓄水日(12/11)", "爆发日(12/12)", "节后(12/13-12/18)"]
    phase_stat = phase_stat.loc[order].reset_index()
    phase_days = pd.Series({
        "平日(11/18-12/10)": 23, "蓄水日(12/11)": 1,
        "爆发日(12/12)": 1, "节后(12/13-12/18)": 6,
    }, name="天数")
    cols = ["phase", "天数", "总UV", "阶段独立UV", "浏览", "收藏", "加购", "购买",
            "总行为数", "PV转购买率%", "加购转购买率%"]
    phase_out = phase_stat.join(phase_days, on="phase")[cols].rename(columns={"phase": "阶段"})
    phase_out["日均行为数"] = (phase_out["总行为数"] / phase_out["天数"]).round(0)
    phase_out.to_csv(TABLE_DIR / "phase_compare.csv", index=False, encoding="utf-8-sig")
    print("\n[双12阶段对比]")
    print(phase_out[["阶段", "天数", "总UV", "浏览", "加购", "购买", "PV转购买率%", "加购转购买率%", "日均行为数"]].to_string(index=False))

    # 蓄水日加购 -> 爆发日购买（同用户同商品）的承接情况
    pre_cart = set(map(tuple, df.loc[(df["date"] == "2023-12-11") & (df["behavior_type"] == 3),
                                    ["user_id", "item_id"]].to_numpy()))
    day_buy = set(map(tuple, df.loc[(df["date"] == "2023-12-12") & (df["behavior_type"] == 4),
                                   ["user_id", "item_id"]].to_numpy()))
    print(f"[蓄水承接] 12/11 加购 {len(pre_cart):,} 对用户-商品，12/12 购买 {len(day_buy):,} 对，重合 {len(pre_cart & day_buy)} 对")

    # ---- 24 小时 ----
    hourly = behavior_pivot(df, "hour")
    hour_group = pd.cut(
        hourly["hour"], bins=[-1, 5, 11, 14, 18, 23],
        labels=["凌晨 00-05", "上午 06-11", "午间 12-14", "下午 15-18", "晚间 19-23"],
    )
    hourly["时段"] = hour_group.astype(str)
    hourly.to_csv(TABLE_DIR / "hourly_trend.csv", index=False, encoding="utf-8-sig")
    hour_summary = hourly.groupby("时段")[["浏览", "收藏", "加购", "购买", "总行为数"]].sum()
    hour_summary["PV转购买率%"] = (hour_summary["购买"] / hour_summary["浏览"] * 100).round(3)
    hour_summary["加购转购买率%"] = (hour_summary["购买"] / hour_summary["加购"] * 100).round(2)
    hour_summary["流量占比%"] = (hour_summary["总行为数"] / hour_summary["总行为数"].sum() * 100).round(2)
    hour_summary.to_csv(TABLE_DIR / "hour_group_summary.csv", encoding="utf-8-sig")
    print("\n[时段分组]")
    print(hour_summary.to_string())

    # ---- 省份（描述性展示，不下强归因结论） ----
    prov = behavior_pivot(df, "user_geohash").sort_values("总行为数", ascending=False)
    prov.to_csv(TABLE_DIR / "province_behavior.csv", index=False, encoding="utf-8-sig")
    print("\n[省份 Top5 / Bottom3 加购转购买率，描述性]")
    print(prov.sort_values("加购转购买率%")[["user_geohash", "总行为数", "加购", "购买", "加购转购买率%"]].head(3).to_string(index=False))
    print(prov.sort_values("加购转购买率%", ascending=False)[["user_geohash", "总行为数", "加购", "购买", "加购转购买率%"]].head(3).to_string(index=False))


if __name__ == "__main__":
    main()
