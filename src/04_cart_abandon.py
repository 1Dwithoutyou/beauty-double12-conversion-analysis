"""Step 4：加购未支付人群刻画 + 高加购低成交品类定位。

人群口径（用户粒度，避免同商品 ID 脱敏导致的匹配偏差）：
- 加购未购人群：至少发生过加购、且全程从未购买任何商品的用户
- 已购人群：至少发生过一次购买的用户

品类口径（item_category 只有 ID，不编造类目名称）：
- 仅保留加购次数 >= 50 的类目（全量类目加购量 P95≈37，保证样本量）
- 以「购买次数 / 加购次数」衡量加购成交率，定位高加购低成交 Top10
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import CLEAN_CSV, TABLE_DIR, ensure_dirs

MIN_CART = 50


def main() -> None:
    ensure_dirs()
    print("=" * 60)
    print("Step 4  加购未支付人群与高加购低成交品类")
    print("=" * 60)
    df = pd.read_csv(CLEAN_CSV, encoding="utf-8-sig")

    # ---- 用户标签 ----
    user_beh = df.groupby("user_id")["behavior_type"].agg(
        总行为数="size",
        浏览数=lambda s: (s == 1).sum(),
        收藏数=lambda s: (s == 2).sum(),
        加购数=lambda s: (s == 3).sum(),
        购买数=lambda s: (s == 4).sum(),
    )
    user_beh["活跃天数"] = df.groupby("user_id")["date"].nunique()
    user_beh["涉及商品数"] = df.groupby("user_id")["item_id"].nunique()
    user_beh["涉及类目数"] = df.groupby("user_id")["item_category"].nunique()
    night = df[df["hour"].between(19, 23)].groupby("user_id").size().rename("晚间行为数")
    user_beh = user_beh.join(night).fillna({"晚间行为数": 0})
    user_beh["晚间行为占比%"] = (user_beh["晚间行为数"] / user_beh["总行为数"] * 100).round(2)
    user_beh["有收藏行为"] = user_beh["收藏数"] > 0
    user_beh["人群"] = "其他（纯浏览/仅收藏）"
    user_beh.loc[user_beh["加购数"] > 0, "人群"] = "加购未购"
    user_beh.loc[user_beh["购买数"] > 0, "人群"] = "已购"

    compare = (
        user_beh[user_beh["人群"].isin(["加购未购", "已购"])]
        .groupby("人群")
        .agg(
            用户数=("总行为数", "size"),
            人均总行为=("总行为数", "mean"),
            人均浏览=("浏览数", "mean"),
            人均收藏=("收藏数", "mean"),
            人均加购=("加购数", "mean"),
            人均活跃天数=("活跃天数", "mean"),
            人均涉及商品=("涉及商品数", "mean"),
            人均涉及类目=("涉及类目数", "mean"),
            晚间行为占比=("晚间行为占比%", "mean"),
            收藏行为渗透率=("有收藏行为", "mean"),
        )
        .round(2)
        .T
    )
    compare["差异(已购-加购未购)"] = (compare["已购"] - compare["加购未购"]).round(2)
    compare.to_csv(TABLE_DIR / "cart_abandon_user_compare.csv", encoding="utf-8-sig")
    print("[人群对比]")
    print(compare.to_string())

    # 商品粒度加购流失规模（补充说明）
    pairs = df[["user_id", "item_id", "behavior_type"]].drop_duplicates()
    flags = pairs.assign(
        carted=pairs["behavior_type"] == 3, bought=pairs["behavior_type"] == 4
    ).groupby(["user_id", "item_id"], as_index=False)[["carted", "bought"]].any()
    cart_pairs = int(flags["carted"].sum())
    both = int((flags["carted"] & flags["bought"]).sum())
    print(f"\n[商品粒度] 加购 {cart_pairs:,} 对，其中同款购买 {both:,} 对，"
          f"同款未购 {cart_pairs - both:,} 对（{(cart_pairs - both) / cart_pairs * 100:.2f}%）")

    # ---- 品类聚合 ----
    cat = (
        df.pivot_table(index="item_category", columns="behavior_type", values="user_id",
                       aggfunc="size", fill_value=0)
        .reindex(columns=[1, 2, 3, 4], fill_value=0)
        .rename(columns={1: "浏览数", 2: "收藏数", 3: "加购数", 4: "购买数"})
    )
    cat["加购UV"] = df[df["behavior_type"] == 3].groupby("item_category")["user_id"].nunique()
    cat["购买UV"] = df[df["behavior_type"] == 4].groupby("item_category")["user_id"].nunique()
    cat["涉及商品数"] = df.groupby("item_category")["item_id"].nunique()
    cat = cat.fillna(0)
    cat["加购成交率%"] = (cat["购买数"] / cat["加购数"] * 100).round(2)
    cat["PV转购买率%"] = (cat["购买数"] / cat["浏览数"] * 100).round(3)
    cat.index.name = "类目ID"
    cat.to_csv(TABLE_DIR / "category_all.csv", encoding="utf-8-sig")

    filtered = cat[cat["加购数"] >= MIN_CART].copy()
    filtered = filtered.sort_values("加购成交率%")
    filtered.insert(0, "描述性代号", [f"类目{i + 1:03d}" for i in range(len(filtered))])
    filtered.insert(1, "类目ID", [int(x) for x in filtered.index])
    low10 = filtered.head(10)[["描述性代号", "类目ID", "浏览数", "加购数", "购买数", "加购成交率%", "PV转购买率%", "涉及商品数"]]
    high5 = filtered.tail(5)[["描述性代号", "类目ID", "浏览数", "加购数", "购买数", "加购成交率%", "PV转购买率%", "涉及商品数"]]
    low10.to_csv(TABLE_DIR / "category_high_cart_low_buy_top10.csv", index=False, encoding="utf-8-sig")
    print(f"\n[品类阈值] 有加购记录的类目 {int((cat['加购数'] > 0).sum())} 个，"
          f"加购数 >= {MIN_CART} 的类目 {len(filtered)} 个")
    print("[高加购低成交 Top10]")
    print(low10.to_string(index=False))
    print("\n[对照：加购成交率最高 Top5]")
    print(high5.to_string(index=False))


if __name__ == "__main__":
    main()
