"""
稳健性检验 + 异质性分析
1. 稳健性检验：不同估计窗口/事件窗口重算CAR
2. 异质性分析：按稀有度分组
"""
import pandas as pd
import numpy as np
from scipy import stats
import os, warnings
warnings.filterwarnings('ignore')

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data_dir = ROOT / "data"
output_dir = ROOT / "output"
output_dir.mkdir(exist_ok=True)


categories = ['刀具', '手套', '枪械皮肤', '贴纸']
events = [
    {'name': '五红换一金', 'date': pd.Timestamp('2025-10-23')},
    {'name': '黄盾撤回', 'date': pd.Timestamp('2025-07-15')},
    {'name': '手套终端机', 'date': pd.Timestamp('2026-03-12')},
    {'name': '纪念品汰换', 'date': pd.Timestamp('2026-05-22')},
]

# 稳健性检验的窗口组合
window_configs = [
    {'name': '基准模型', 'est_start': -16, 'est_end': -4, 'evt_start': -4, 'evt_end': 4},
    {'name': '长估计窗口', 'est_start': -20, 'est_end': -5, 'evt_start': -4, 'evt_end': 4},
    {'name': '短事件窗口', 'est_start': -16, 'est_end': -4, 'evt_start': -2, 'evt_end': 2},
    {'name': '长事件窗口', 'est_start': -16, 'est_end': -4, 'evt_start': -6, 'evt_end': 6},
]

def compute_car(df, event_dt, est_start_w, est_end_w, evt_start_w, evt_end_w, min_est=4, min_items=10):
    """计算CAR的通用函数"""
    est_start = event_dt + pd.Timedelta(weeks=est_start_w)
    est_end = event_dt + pd.Timedelta(weeks=est_end_w)
    evt_start = event_dt + pd.Timedelta(weeks=evt_start_w)
    evt_end = event_dt + pd.Timedelta(weeks=evt_end_w)

    # 估计窗口
    est_data = df[(df['date'] >= est_start) & (df['date'] < est_end)]
    est_mean = est_data.groupby('marketHashName')['return'].mean()
    est_count = est_data.groupby('marketHashName')['return'].count()
    valid_items = est_count[est_count >= min_est].index

    # 事件窗口
    evt_data = df[(df['date'] >= evt_start) & (df['date'] <= evt_end)]
    evt_data = evt_data[evt_data['marketHashName'].isin(valid_items)]

    if len(valid_items) < min_items:
        return None

    est_mean_valid = est_mean[est_mean.index.isin(valid_items)]
    evt_data = evt_data.merge(est_mean_valid.rename('normal_return'), left_on='marketHashName', right_index=True)
    evt_data['AR'] = evt_data['return'] - evt_data['normal_return']

    car_per_item = evt_data.groupby('marketHashName')['AR'].sum()

    return {
        'n': len(car_per_item),
        'mean': car_per_item.mean(),
        'median': car_per_item.median(),
        'std': car_per_item.std(),
        't': stats.ttest_1samp(car_per_item, 0).statistic,
        'p': stats.ttest_1samp(car_per_item, 0).pvalue,
    }

# ============================================
# 加载所有数据
# ============================================
print("加载数据...")
all_data = {}
for cat in categories:
    filepath = os.path.join(data_dir, f'{cat}_周K线.csv.gz')
    df = pd.read_csv(filepath)
    df['timestamp'] = pd.to_numeric(df['timestamp'], errors='coerce')
    df['date'] = pd.to_datetime(df['timestamp'], unit='s')
    df['close'] = pd.to_numeric(df['close'], errors='coerce')
    df = df.dropna(subset=['close'])
    df = df[df['close'] > 0]
    df = df.sort_values(['marketHashName', 'date'])
    df['return'] = df.groupby('marketHashName')['close'].pct_change()
    df = df.dropna(subset=['return'])
    df = df[np.isfinite(df['return'])]
    all_data[cat] = df
    print(f"  {cat}: {len(df)}行")

# ============================================
# 1. 稳健性检验
# ============================================
print("\n" + "="*60)
print("稳健性检验：不同窗口组合的CAR")
print("="*60)

robustness_results = []

for config in window_configs:
    print(f"\n--- {config['name']} (估计:{config['est_start']}~{config['est_end']}, 事件:{config['evt_start']}~{config['evt_end']}) ---")

    for event in events:
        for cat in categories:
            result = compute_car(
                all_data[cat], event['date'],
                config['est_start'], config['est_end'],
                config['evt_start'], config['evt_end']
            )

            if result:
                sig = '***' if result['p'] < 0.01 else ('**' if result['p'] < 0.05 else ('*' if result['p'] < 0.1 else ''))
                robustness_results.append({
                    '窗口组合': config['name'],
                    '事件': event['name'],
                    '品类': cat,
                    '饰品数': result['n'],
                    'CAR均值': result['mean'],
                    'CAR中位数': result['median'],
                    't统计量': result['t'],
                    'p值': result['p'],
                    '显著性': sig,
                })
                print(f"  {event['name']} {cat}: CAR={result['mean']:.4f}, p={result['p']:.4f} {sig}")

# 保存
robustness_df = pd.DataFrame(robustness_results)
robustness_df.to_csv(os.path.join(output_dir, '稳健性检验_CAR.csv'), index=False, encoding='utf-8-sig')

# ============================================
# 2. 异质性分析（按稀有度分组）
# ============================================
print("\n" + "="*60)
print("异质性分析：按稀有度分组")
print("="*60)

# 稀有度分类（基于marketHashName中的关键词）
def get_rarity(name):
    name_lower = name.lower()
    if '★' in name and ('knife' in name_lower or 'gloves' in name_lower or 'wraps' in name_lower):
        return '传奇（刀具/手套）'
    elif '★' in name:
        return '稀有（★饰品）'
    elif 'stattrak' in name_lower:
        return 'StatTrak'
    elif 'souvenir' in name_lower:
        return '纪念品'
    else:
        return '普通'

heterogeneity_results = []

for event in events:
    print(f"\n--- {event['name']} ---")

    for cat in categories:
        df = all_data[cat].copy()
        df['稀有度'] = df['marketHashName'].apply(get_rarity)

        for rarity in df['稀有度'].unique():
            rarity_df = df[df['稀有度'] == rarity]

            result = compute_car(rarity_df, event['date'], -16, -4, -4, 4, min_est=4, min_items=5)

            if result:
                sig = '***' if result['p'] < 0.01 else ('**' if result['p'] < 0.05 else ('*' if result['p'] < 0.1 else ''))
                heterogeneity_results.append({
                    '事件': event['name'],
                    '品类': cat,
                    '稀有度': rarity,
                    '饰品数': result['n'],
                    'CAR均值': result['mean'],
                    'CAR中位数': result['median'],
                    't统计量': result['t'],
                    'p值': result['p'],
                    '显著性': sig,
                })
                print(f"  {cat}/{rarity}: n={result['n']}, CAR={result['mean']:.4f}, p={result['p']:.4f} {sig}")

# 保存
heterogeneity_df = pd.DataFrame(heterogeneity_results)
heterogeneity_df.to_csv(os.path.join(output_dir, '异质性分析_稀有度.csv'), index=False, encoding='utf-8-sig')

# ============================================
# 3. 汇总输出
# ============================================
print("\n" + "="*60)
print("稳健性检验汇总")
print("="*60)
print(robustness_df.to_string(index=False))

print("\n" + "="*60)
print("异质性分析汇总（五红换一金事件）")
print("="*60)
h_het = heterogeneity_df[heterogeneity_df['事件'] == '五红换一金']
print(h_het.to_string(index=False))

print(f"\n保存完成: {output_dir}")
