# coding=utf-8
"""
简单测试脚本 - 测试板块分析和选股功能
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.stock_selector import StockSelector
from core.sector_analyzer import SECTOR_CONFIG, generate_sector_report, init_sector_config
from core.supertrend import calculate_supertrend, calculate_trend_score, get_stock_state
import pandas as pd
import numpy as np
from datetime import datetime

def generate_trending_data(days=100, trend='up'):
    """生成趋势数据"""
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    
    if trend == 'up':
        base = 100
        trend_factor = np.linspace(0, 25, days)
        close = base + trend_factor + np.random.randn(days) * 2
    elif trend == 'down':
        base = 120
        trend_factor = np.linspace(0, -20, days)
        close = base + trend_factor + np.random.randn(days) * 2
    else:
        close = 100 + np.sin(np.linspace(0, 3*np.pi, days)) * 8 + np.random.randn(days) * 2
    
    high = close * (1 + np.abs(np.random.randn(days)) * 0.02)
    low = close * (1 - np.abs(np.random.randn(days)) * 0.02)
    open_price = close + np.random.randn(days) * 1
    volume = np.random.randint(5000000, 20000000, days)
    
    return pd.DataFrame({
        'open': open_price, 'high': high, 'low': low, 'close': close, 'volume': volume
    }, index=dates)

print("="*60)
print("趋势跟随选股系统 - 板块分析测试")
print("="*60)

# 初始化选股引擎
selector = StockSelector()

# ========== 测试1：板块分析 ==========
print("\n【测试1：板块趋势分析】")

# 生成模拟板块数据
sector_trends = {
    '新能源': 'up',
    '医药生物': 'neutral',
    '科技软件': 'up',
    '半导体': 'up',
    '消费电子': 'down',
    '医美化妆品': 'neutral',
    '军工': 'up',
    '智能制造': 'neutral'
}

sector_data = {}
for sector_name, trend in sector_trends.items():
    sector_data[sector_name] = generate_trending_data(100, trend)

# 分析板块
sector_results = selector.analyze_all_sectors(sector_data)

print("\n板块分析结果:")
print(f"{'板块名称':<12} {'评分':<6} {'状态':<10} {'操作建议':<10} {'5日涨幅':<8}")
print("-"*60)
for s in sector_results:
    print(f"{s['sector_name']:<12} {s['score']:<6} {s['state']:<10} {s['action']:<10} {s['return_5d']:.1f}%")

# 筛选强势板块
strong_sectors = selector.select_strong_sectors(sector_results, min_score=50)
print(f"\n强势板块: {len(strong_sectors)}个")
for s in strong_sectors:
    print(f"  {s['sector_name']}: {s['score']}分 - {s['state']}")

# ========== 测试2：从强势板块选股 ==========
print("\n【测试2：从强势板块选股】")

# 生成模拟股票数据
stock_data = {}
for sector_name, sector_info in SECTOR_CONFIG.items():
    for stock in sector_info.get('stocks', []):
        symbol = stock['symbol']
        # 强势板块的股票更可能有上升趋势
        if sector_name in [s['sector_name'] for s in strong_sectors]:
            trend = 'up' if np.random.rand() > 0.3 else 'neutral'
        else:
            trend = 'down' if np.random.rand() > 0.5 else 'neutral'
        stock_data[symbol] = generate_trending_data(100, trend)

# 选股
selection = selector.select_stocks_from_sectors(
    sector_results,
    stock_data,
    min_sector_score=45,
    min_stock_score=50,
    max_stocks_per_sector=3,
    max_total_stocks=10
)

print(f"\n选股结果: {len(selection['selected_stocks'])}只股票")
print(f"{'股票名称':<12} {'代码':<14} {'板块':<10} {'评分':<6} {'状态':<10}")
print("-"*60)
for stock in selection['selected_stocks']:
    print(f"{stock['name']:<12} {stock['symbol']:<14} {stock['sector']:<10} {stock['score']:<6} {stock['state']:<10}")

# ========== 测试3：买入信号 ==========
print("\n【测试3：买入信号】")

buy_signals = [s for s in selection['selected_stocks'] if s['signal']['type'] == 'BUY']
print(f"买入信号: {len(buy_signals)}只")
for stock in buy_signals[:5]:
    reasons = '、'.join(stock['signal']['reason'][:2])
    print(f"  {stock['name']}: {reasons}")

print("\n" + "="*60)
print("测试完成！系统运行正常")
print("="*60)
