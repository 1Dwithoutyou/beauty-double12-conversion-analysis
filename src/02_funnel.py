"""Step 2：四层漏斗 UV 与转化率。

主口径（用户粒度·累计曾发生）：分别统计至少发生过浏览/收藏/加购/购买的 user_id 去重数。
说明：行为日志不保证严格逐层嵌套（可直接购买），故补充「用户-商品粒度严格嵌套漏斗」作对照。
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import CLEAN_CSV, TABLE_DIR, ensure_dirs

STAGES = [(1, "浏览"), (2, "收藏"), (3, "加购"), (4, "购买")]


def main() -> None:
    ensure_dirs()
    print("=" * 60)
    print("Step 2  四层漏斗 UV 与转化率")
    print("=" * 60)
    df = pd.read_csv(CLEAN_CSV, encoding="utf-8-sig")

    # ---- 主口径：用户粒度累计 UV ----
    uv_list = []
    for code, name in STAGES:
        uv = df.loc[df["behavior_type"] == code, "user_id"].nunique()
        uv_list.append({"层级": name, "行为编码": code, "UV": uv,
                        "行为次数": int((df["behavior_type"] == code).sum())})
    funnel = pd.DataFrame(uv_list)
    funnel["层间转化率%"] = [None] + [
        round(funnel.loc[i, "UV"] / funnel.loc[i - 1, "UV"] * 100, 2)
        for i in range(1, len(funnel))
    ]
    funnel["相对浏览转化率%"] = (funnel["UV"] / funnel.loc[0, "UV"] * 100).round(2)
    funnel.to_csv(TABLE_DIR / "funnel_uv.csv", index=False, encoding="utf-8-sig")
    print(funnel.to_string(index=False))
    print(f"整体 浏览UV → 购买UV：{funnel.loc[3, 'UV'] / funnel.loc[0, 'UV'] * 100:.2f}%")

    # ---- 对照口径：用户-商品粒度严格嵌套漏斗 ----
    pairs = df[["user_id", "item_id", "behavior_type"]].drop_duplicates()
    flags = pairs.assign(
        viewed=pairs["behavior_type"] == 1,
        faved=pairs["behavior_type"] == 2,
        carted=pairs["behavior_type"] == 3,
        bought=pairs["behavior_type"] == 4,
    ).groupby(["user_id", "item_id"], as_index=False)[["viewed", "faved", "carted", "bought"]].any()

    n_total = len(flags)
    n_view = int(flags["viewed"].sum())
    n_view_fav = int((flags["viewed"] & flags["faved"]).sum())
    n_view_fav_cart = int((flags["viewed"] & flags["faved"] & flags["carted"]).sum())
    n_full = int((flags["viewed"] & flags["faved"] & flags["carted"] & flags["bought"]).sum())
    nested = pd.DataFrame([
        {"层级": "浏览", "用户-商品对数": n_view, "占全部交互对%": round(n_view / n_total * 100, 2), "层间转化率%": None},
        {"层级": "浏览→收藏", "用户-商品对数": n_view_fav, "占全部交互对%": round(n_view_fav / n_total * 100, 2),
         "层间转化率%": round(n_view_fav / n_view * 100, 2)},
        {"层级": "浏览→收藏→加购", "用户-商品对数": n_view_fav_cart, "占全部交互对%": round(n_view_fav_cart / n_total * 100, 2),
         "层间转化率%": round(n_view_fav_cart / n_view_fav * 100, 2)},
        {"层级": "浏览→收藏→加购→购买", "用户-商品对数": n_full, "占全部交互对%": round(n_full / n_total * 100, 2),
         "层间转化率%": round(n_full / n_view_fav_cart * 100, 2)},
    ])
    nested.to_csv(TABLE_DIR / "funnel_nested_item.csv", index=False, encoding="utf-8-sig")
    print("\n[对照] 用户-商品粒度严格嵌套漏斗：")
    print(nested.to_string(index=False))

    # ---- 加购流失规模（用户-商品对） ----
    cart_pairs = set(map(tuple, flags.loc[flags["carted"], ["user_id", "item_id"]].to_numpy()))
    buy_pairs = set(map(tuple, flags.loc[flags["bought"], ["user_id", "item_id"]].to_numpy()))
    cart_no_buy = cart_pairs - buy_pairs
    print(f"\n[加购流失] 加购过的用户-商品对 {len(cart_pairs):,}，其中未购买 {len(cart_no_buy):,}"
          f"（{len(cart_no_buy) / len(cart_pairs) * 100:.2f}%）")


if __name__ == "__main__":
    main()
