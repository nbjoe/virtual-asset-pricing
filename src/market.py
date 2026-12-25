"""
全量数据分析 v3 - 批量统计：每个CSV只读一次，内存充裕直接算
"""
import pandas as pd
import numpy as np
import os, sys, gc, warnings
warnings.filterwarnings('ignore')  # 全局抑制numpy警告
sys.stdout.reconfigure(encoding='utf-8')

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data_dir = ROOT / "data"
output_dir = ROOT / "output"
output_dir.mkdir(exist_ok=True)



categories = ['刀具', '手套', '枪械皮肤', '贴纸']

# ============================================
# 事件定义
# ============================================
events = [
    {'name': '五红换一金', 'date': pd.Timestamp('2025-10-23')},
    {'name': '黄盾撤回', 'date': pd.Timestamp('2025-07-15')},
    {'name': '手套终端机', 'date': pd.Timestamp('2026-03-12')},
    {'name': '纪念品汰换', 'date': pd.Timestamp('2026-05-22')},
]
crash_date = pd.Timestamp('2025-10-23')

print("=" * 60)
print("全量数据分析 v3 (按品类)")
print("=" * 60)

# ============================================
# 核心优化：每个CSV只读一次，同时算描述统计+事件研究+崩盘
# ============================================
all_stats = []
all_event_results = []
all_crash_results = []

for cat in categories:
    filepath = os.path.join(data_dir, f'{cat}_周K线.csv.gz')
    if not os.path.exists(filepath):
        print(f"  {cat}: 文件不存在，跳过")
        continue

    print(f"\n加载 {cat}...")
    df = pd.read_csv(filepath)
    df['timestamp'] = pd.to_numeric(df['timestamp'], errors='coerce')
    df['date'] = pd.to_datetime(df['timestamp'], unit='s')
    df['close'] = pd.to_numeric(df['close'], errors='coerce')
    df = df.dropna(subset=['close'])
    # Match the archived v2 event calculation. The fourth observation
    # after an event is used when available, otherwise take the last one.
    for item_name, group in df.groupby('marketHashName', sort=False):
        ordered = group.sort_values('date')
        dates = ordered['date'].to_numpy()
        prices = ordered['close'].to_numpy()
        for event in events:
            boundary = dates.searchsorted(event['date'].to_datetime64())
            if boundary == 0 or boundary == len(prices):
                continue
            before = prices[boundary - 1]
            after = prices[min(boundary + 3, len(prices) - 1)]
            if before <= 0:
                continue
            change = (after / before - 1) * 100
            all_event_results.append({
                '事件': event['name'], '品类': cat, '价格变化率': change
            })
            if event['date'] == crash_date:
                all_crash_results.append({
                    '品类': cat, '饰品名': item_name,
                    '崩盘前价格': before, '崩盘后价格': after, '价格变化率': change
                })

    df = df[df['close'] > 0]

    items = df['marketHashName'].unique()
    print(f"  {cat}: {len(items)}个饰品, {len(df)}行有效数据")

    for i, (item_name, group) in enumerate(df.groupby('marketHashName', sort=False)):
        item_data = group.sort_values('date').reset_index(drop=True)
        close = item_data['close'].values
        dates = item_data['date'].values

        if len(close) < 10:
            continue

        # --- 描述统计 ---
        returns = np.diff(close) / close[:-1]
        returns = returns[np.isfinite(returns)]

        if len(returns) >= 5:
            peak = np.maximum.accumulate(close)
            with np.errstate(divide='ignore', invalid='ignore'):
                drawdown = np.where(peak > 0, (close - peak) / peak, 0)

            all_stats.append({
                '品类': cat,
                '饰品名': item_name,
                '数据点数': len(close),
                '价格均值': np.mean(close),
                '价格标准差': np.std(close),
                '价格最小值': np.min(close),
                '价格最大值': np.max(close),
                '年化波动率': np.std(returns) * np.sqrt(52),
                '最大回撤': np.min(drawdown) * 100,
                '周均收益率': np.mean(returns) * 100,
            })

        if (i + 1) % 1000 == 0:
            print(f"  {cat}: {i+1}/{len(items)}")

    print(f"  {cat}: 全部完成 ✓")
    del df
    gc.collect()

# ============================================
# 输出描述统计
# ============================================
print("\n" + "=" * 60)
print("[1] 描述性统计")
stats_df = pd.DataFrame(all_stats).dropna()
cat_summary = stats_df.groupby('品类').agg({
    '价格均值': ['mean', 'median'],
    '年化波动率': ['mean', 'median', 'std'],
    '最大回撤': ['mean', 'median', 'min'],
    '周均收益率': ['mean', 'median'],
}).round(4)
print(cat_summary.to_string())
stats_df.to_csv(os.path.join(output_dir, '描述性统计_全量.csv'), index=False, encoding='utf-8-sig')
print(f"  保存: 描述性统计_全量.csv ({len(stats_df)}条)")

# ============================================
# 比特币
# ============================================
print("\n[2] 比特币分析")
btc = pd.read_csv(os.path.join(data_dir, '比特币_周K线.csv.gz'))
btc['close'] = pd.to_numeric(btc['close'], errors='coerce')
btc_close = btc['close'].dropna().values
btc_returns = np.diff(btc_close) / btc_close[:-1]
btc_peak = np.maximum.accumulate(btc_close)
with np.errstate(divide='ignore', invalid='ignore'):
    btc_dd = np.where(btc_peak > 0, (btc_close - btc_peak) / btc_peak, 0)

print(f"  数据量: {len(btc_close)}条")
print(f"  价格均值: {np.mean(btc_close):.2f} USD")
print(f"  年化波动率: {np.std(btc_returns) * np.sqrt(52) * 100:.2f}%")
print(f"  最大回撤: {np.min(btc_dd) * 100:.2f}%")

# ============================================
# 事件研究结果
# ============================================
print("\n[3] 事件研究法结果")
event_df = pd.DataFrame(all_event_results).sort_values('事件', key=lambda col: col.map({event['name']: i for i, event in enumerate(events)}), kind='stable')
event_summary = event_df.groupby(['事件', '品类'])['价格变化率'].agg(['mean', 'median', 'std', 'count']).round(2)
print(event_summary.to_string())
event_df.to_csv(os.path.join(output_dir, '事件研究法结果_全量.csv'), index=False, encoding='utf-8-sig')
print(f"  保存: 事件研究法结果_全量.csv ({len(event_df)}条)")

# ============================================
# 崩盘分析结果
# ============================================
print("\n[4] 崩盘分析（2025年10月）")
crash_df = pd.DataFrame(all_crash_results).dropna()
crash_summary = crash_df.groupby('品类')['价格变化率'].agg(['mean', 'median', 'std', 'min', 'max', 'count']).round(2)
print(crash_summary.to_string())

print("\n跌幅最大的20个饰品:")
top_drops = crash_df.nsmallest(20, '价格变化率')
for _, row in top_drops.iterrows():
    print(f"  {row['品类']} | {row['饰品名']}: {row['价格变化率']:.2f}%")

crash_df.to_csv(os.path.join(output_dir, '崩盘分析结果_全量.csv'), index=False, encoding='utf-8-sig')
print(f"  保存: 崩盘分析结果_全量.csv ({len(crash_df)}条)")

# ============================================
# 相关性分析
# ============================================
print("\n[5] 品类间相关性")
category_prices = {}
for cat in categories:
    filepath = os.path.join(data_dir, f'{cat}_周K线.csv.gz')
    if not os.path.exists(filepath):
        continue
    df = pd.read_csv(filepath)
    df['timestamp'] = pd.to_numeric(df['timestamp'], errors='coerce')
    df['date'] = pd.to_datetime(df['timestamp'], unit='s')
    df['close'] = pd.to_numeric(df['close'], errors='coerce')
    avg = df.groupby('date')['close'].mean()
    category_prices[cat] = avg
    del df

btc = pd.read_csv(os.path.join(data_dir, '比特币_周K线.csv.gz'))
btc['timestamp'] = pd.to_numeric(btc['timestamp'], errors='coerce')
btc['date'] = pd.to_datetime(btc['timestamp'], unit='s')
btc['close'] = pd.to_numeric(btc['close'], errors='coerce')
category_prices['比特币'] = btc.set_index('date')['close']

combined = pd.DataFrame(category_prices)
correlation = combined.corr()
print("\n品类间相关性矩阵:")
print(correlation.round(3).to_string())
correlation.to_csv(os.path.join(output_dir, '品类相关性矩阵_全量.csv'), encoding='utf-8-sig')
print(f"  保存: 品类相关性矩阵_全量.csv")

# ============================================
# 汇总
# ============================================
print("\n" + "=" * 60)
print("全量分析完成 ✓")
print("=" * 60)
for f in sorted(os.listdir(output_dir)):
    path = os.path.join(output_dir, f)
    size = os.path.getsize(path)
    print(f"  {f}: {size:,} bytes")
