"""
山寨币分析 v2 - 使用真实CoinGecko/Yahoo Finance数据
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os, warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'SimSun']
plt.rcParams['axes.unicode_minus'] = False

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data_dir = ROOT / "data"
output_dir = ROOT / "output"
output_dir.mkdir(exist_ok=True)


# 加载数据
altcoins = {}
for name in ['以太坊', 'Solana', 'Luna', 'FTX_Token', 'Cardano']:
    filepath = os.path.join(data_dir, f'{name}_周K线.csv.gz')
    if os.path.exists(filepath):
        df = pd.read_csv(filepath)
        df['date'] = pd.to_datetime(df['timestamp'], unit='s')
        df['close'] = pd.to_numeric(df['close'], errors='coerce')
        altcoins[name] = df
        print(f"{name}: {len(df)}条, {df['date'].min().strftime('%Y-%m-%d')} ~ {df['date'].max().strftime('%Y-%m-%d')}")

# ============================================
# 崩盘事件精确计算
# ============================================
print("\n=== 崩盘事件精确计算 ===")

events = {
    'Luna崩盘': pd.Timestamp('2022-05-09'),
    '三箭资本': pd.Timestamp('2022-06-27'),
    'FTX破产': pd.Timestamp('2022-11-11'),
}

crash_results = []
for evt_name, evt_date in events.items():
    for coin_name, df in altcoins.items():
        pre = df[df['date'] < evt_date].tail(4)
        post = df[df['date'] >= evt_date].head(4)

        if len(pre) > 0 and len(post) > 0:
            pre_price = pre['close'].iloc[-1]
            post_price = post['close'].iloc[0]
            if pre_price > 0:
                change = (post_price / pre_price - 1) * 100
                crash_results.append({
                    '事件': evt_name,
                    '币种': coin_name,
                    '事件前价格': pre_price,
                    '事件后价格': post_price,
                    '变化率(%)': change,
                })
                print(f"  {evt_name} {coin_name}: {pre_price:.4f} -> {post_price:.4f} ({change:.2f}%)")

# 保存
crash_df = pd.DataFrame(crash_results)
crash_df.to_csv(os.path.join(output_dir, '山寨币崩盘事件_精确.csv'), index=False, encoding='utf-8-sig')

# ============================================
# 图表1：山寨币价格走势（归一化）
# ============================================
print("\n生成图表...")
fig, ax = plt.subplots(figsize=(10, 5))

colors = {'以太坊': '#627eea', 'Solana': '#9945ff', 'FTX_Token': '#02a6c7', 'Cardano': '#0033ad'}
for name, df in altcoins.items():
    if name == 'Luna':
        continue  # Luna数据不完整，跳过
    df_plot = df[df['close'] > 0].copy()
    if len(df_plot) > 0:
        normalized = df_plot['close'] / df_plot['close'].iloc[0] * 100
        ax.plot(df_plot['date'], normalized, label=name, linewidth=1.2, color=colors.get(name, 'gray'))

ax.set_title('山寨币价格走势（归一化，基期=100）', fontsize=14)
ax.set_xlabel('日期', fontsize=11)
ax.set_ylabel('归一化价格', fontsize=11)
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(output_dir, '图5-3_山寨币价格走势.png'), dpi=200)
plt.close()
print("图5-3 已生成")

# ============================================
# 图表2：崩盘幅度对比
# ============================================
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

for idx, (evt_name, evt_date) in enumerate(events.items()):
    ax = axes[idx]
    names = []
    changes = []
    for coin_name, df in altcoins.items():
        pre = df[df['date'] < evt_date].tail(4)
        post = df[df['date'] >= evt_date].head(4)
        if len(pre) > 0 and len(post) > 0:
            pre_price = pre['close'].iloc[-1]
            post_price = post['close'].iloc[0]
            if pre_price > 0:
                change = (post_price / pre_price - 1) * 100
                names.append(coin_name)
                changes.append(change)

    if names:
        colors_bar = ['#e74c3c' if c < -50 else '#f39c12' if c < -30 else '#3498db' for c in changes]
        bars = ax.barh(names, changes, color=colors_bar, edgecolor='white')
        ax.set_title(f'{evt_name}\n({evt_date.strftime("%Y-%m-%d")})', fontsize=11, fontweight='bold')
        ax.set_xlabel('价格变化率(%)', fontsize=10)
        ax.axvline(x=0, color='black', linewidth=0.5)
        ax.grid(True, alpha=0.2, axis='x')

        for bar, val in zip(bars, changes):
            ax.text(bar.get_width() - 1, bar.get_y() + bar.get_height()/2,
                    f'{val:.1f}%', va='center', ha='right', fontsize=9, color='white', fontweight='bold')

plt.suptitle('加密货币重大崩盘事件价格变化（真实数据）', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(output_dir, '图5-4_山寨币崩盘对比.png'), dpi=200)
plt.close()
print("图5-4 已生成")

# ============================================
# 图表3：CS2与加密货币崩盘对比
# ============================================
fig, ax = plt.subplots(figsize=(10, 6))

# 从真实数据中提取
luna_crash = crash_df[(crash_df['事件']=='Luna崩盘') & (crash_df['币种']=='以太坊')]['变化率(%)'].values
ftx_crash = crash_df[(crash_df['事件']=='FTX破产') & (crash_df['币种']=='FTX_Token')]['变化率(%)'].values

labels = ['五红换一金\n(CS2手套)', '五红换一金\n(CS2刀具)']
values = [-56.95, -42.45]
colors_list = ['#e74c3c', '#e74c3c']

if len(luna_crash) > 0:
    labels.append('Luna崩盘\n(ETH)')
    values.append(luna_crash[0])
    colors_list.append('#8e44ad')

if len(ftx_crash) > 0:
    labels.append('FTX破产\n(FTT)')
    values.append(ftx_crash[0])
    colors_list.append('#8e44ad')

x = np.arange(len(labels))
bars = ax.bar(x, values, width=0.6, color=colors_list, edgecolor='white')

for bar, val in zip(bars, values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() - 2,
            f'{val:.1f}%', ha='center', va='top', fontsize=11, color='white', fontweight='bold')

ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=10)
ax.set_ylabel('价格变化率(%)', fontsize=11)
ax.set_title('CS2饰品与加密货币崩盘幅度对比（真实数据）', fontsize=13, fontweight='bold')
ax.axhline(y=0, color='black', linewidth=0.5)
ax.grid(True, alpha=0.2, axis='y')

from matplotlib.patches import Patch
legend_elements = [Patch(facecolor='#e74c3c', label='CS2饰品（中心化）'),
                   Patch(facecolor='#8e44ad', label='加密货币（去中心化）')]
ax.legend(handles=legend_elements, fontsize=10)

plt.tight_layout()
plt.savefig(os.path.join(output_dir, '图5-5_CS2与加密货币崩盘对比.png'), dpi=200)
plt.close()
print("图5-5 已生成")

# ============================================
# 输出汇总
# ============================================
print("\n=== 山寨币崩盘分析汇总 ===")
print(crash_df.to_string(index=False))
print(f"\n保存: {output_dir}/山寨币崩盘事件_精确.csv")
