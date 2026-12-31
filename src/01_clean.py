"""Step 1：读入原始数据并执行规范化清洗。

清洗流程（每一步均输出影响行数，便于报告如实说明）：
1. 读取 UTF-8-SIG CSV，校验 7 列与字段类型；
2. 全字段去重；
3. 过滤异常用户：纯浏览且浏览量 > 300（爬虫式高频浏览）；
4. 规范港澳台省份表述；
5. 输出清洗后数据与清洗摘要表。
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (
    BEHAVIOR_NAME,
    CLEAN_CSV,
    PROVINCE_STD,
    PURE_VIEW_PV_THRESHOLD,
    RAW_CSV,
    TABLE_DIR,
    ensure_dirs,
)

EXPECTED_COLS = [
    "user_id", "item_id", "behavior_type", "item_category",
    "date", "hour", "user_geohash",
]


def main() -> pd.DataFrame:
    ensure_dirs()
    print("=" * 60)
    print("Step 1  数据读入与清洗")
    print("=" * 60)

    df = pd.read_csv(
        RAW_CSV,
        encoding="utf-8-sig",
        dtype={
            "user_id": "int64",
            "item_id": "int64",
            "behavior_type": "int8",
            "item_category": "int64",
            "date": "str",
            "hour": "int8",
            "user_geohash": "str",
        },
    )
    assert list(df.columns) == EXPECTED_COLS, f"列名与预期不符：{list(df.columns)}"
    raw_rows = len(df)
    print(f"[原始] {raw_rows:,} 行 × {df.shape[1]} 列")
    print(f"[原始] 日期范围 {df['date'].min()} ~ {df['date'].max()}（{df['date'].nunique()} 天）")
    print(f"[原始] 各列缺失数：{df.isna().sum().to_dict()}")
    assert df.isna().sum().sum() == 0, "本数据集应无缺失值，请重新核对源文件"

    summary = [{"步骤": "原始数据", "删除行数": 0, "剩余行数": raw_rows, "说明": "天池美妆脱敏数据集"}]

    # 1) 全字段去重
    before = len(df)
    df = df.drop_duplicates()
    dup_removed = before - len(df)
    summary.append({"步骤": "全字段去重", "删除行数": dup_removed, "剩余行数": len(df),
                    "说明": "七个字段完全一致的重复记录"})
    print(f"[去重] 删除 {dup_removed:,} 行（{dup_removed / raw_rows:.2%}），剩余 {len(df):,} 行")

    # 2) 过滤异常用户：纯浏览 + 浏览量超阈值
    user_stat = df.groupby("user_id")["behavior_type"].agg(
        pv=lambda s: (s == 1).sum(),
        non_pv=lambda s: (s != 1).sum(),
    )
    abnormal_users = user_stat[
        (user_stat["pv"] > PURE_VIEW_PV_THRESHOLD) & (user_stat["non_pv"] == 0)
    ].index
    before = len(df)
    df = df[~df["user_id"].isin(abnormal_users)].copy()
    ab_removed = before - len(df)
    summary.append({"步骤": "异常用户过滤", "删除行数": ab_removed, "剩余行数": len(df),
                    "说明": f"纯浏览且 PV > {PURE_VIEW_PV_THRESHOLD}，涉及 {len(abnormal_users)} 名用户"})
    print(f"[异常用户] 判定 {len(abnormal_users)} 人，删除 {ab_removed:,} 行，剩余 {len(df):,} 行")

    # 3) 省份规范表述（仅改标签，不改数据行）
    df["province"] = df["user_geohash"].replace(PROVINCE_STD)
    df = df.drop(columns=["user_geohash"]).rename(columns={"province": "user_geohash"})
    df["behavior_name"] = df["behavior_type"].map(BEHAVIOR_NAME)

    # 省份字段可靠性证据：同一 user_id 出现在多个省份的比例
    user_prov_n = df.groupby("user_id")["user_geohash"].nunique()
    multi_ratio = (user_prov_n > 1).mean()
    prov_stat = (
        df.groupby("user_geohash")
        .agg(行为数=("behavior_type", "size"), 用户数=("user_id", "nunique"))
        .sort_values("行为数", ascending=False)
    )
    prov_stat.to_csv(TABLE_DIR / "province_summary.csv", encoding="utf-8-sig")
    print(f"[省份] {df['user_geohash'].nunique()} 个省级行政区；"
          f"{multi_ratio:.2%} 的用户出现在多个省份（脱敏字段可靠性证据）")

    df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    pd.DataFrame(summary).to_csv(TABLE_DIR / "clean_summary.csv", index=False, encoding="utf-8-sig")

    print(f"[输出] {CLEAN_CSV}")
    print(f"[清洗后] {len(df):,} 行｜{df['user_id'].nunique():,} 用户｜"
          f"{df['item_id'].nunique():,} 商品｜{df['item_category'].nunique():,} 类目")
    print("[清洗后] 四类行为：", df["behavior_name"].value_counts().to_dict())
    return df


if __name__ == "__main__":
    main()
