# coding=utf-8
"""
测试板块配置加载和趋势评分功能
"""
import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.sector_analyzer import (
    init_sector_config, 
    SECTOR_CONFIG,
    get_sector_stocks,
    calculate_daily_trend_score,
    calculate_weekly_trend_score,
    analyze_stock_with_trend
)

print("=" * 60)
print("测试1: 板块配置加载")
print("=" * 60)

print("\n开始初始化板块配置...")
init_sector_config()

print(f"\n已加载板块数量: {len(SECTOR_CONFIG)}")

if SECTOR_CONFIG:
    sample_sector = list(SECTOR_CONFIG.keys())[0]
    stocks = get_sector_stocks(sample_sector)
    print(f"\n示例板块 '{sample_sector}' 成分股数量: {len(stocks)}")
    if stocks:
        print(f"前3只股票: {stocks[:3]}")
else:
    print("警告: 板块配置为空")

print("\n" + "=" * 60)
print("测试2: 日线趋势评分")
print("=" * 60)

np.random.seed(42)
dates = pd.date_range(end=datetime.now(), periods=60, freq='D')
base = 50
trend_factor = np.linspace(0, 15, 60)
close = base + trend_factor + np.random.randn(60) * 2
high = close * 1.02
low = close * 0.98
open_price = close + np.random.randn(60) * 0.5
volume = np.random.randint(1000000, 5000000, 60)

df = pd.DataFrame({
    'open': open_price, 'high': high, 'low': low, 
    'close': close, 'volume': volume
}, index=dates)

daily_result = calculate_daily_trend_score(df)
print(f"\n日线趋势评分: {daily_result['daily_score']}")
print(f"日线趋势: {daily_result['daily_trend']}")
print(f"日线信号: {daily_result['daily_signal']}")
print(f"5日涨幅: {daily_result.get('return_5d', 0):.2f}%")
print(f"详情: {daily_result.get('daily_detail', [])}")

print("\n" + "=" * 60)
print("测试3: 周线趋势评分")
print("=" * 60)

weekly_result = calculate_weekly_trend_score(df)
print(f"\n周线趋势评分: {weekly_result['weekly_score']}")
print(f"周线趋势: {weekly_result['weekly_trend']}")
print(f"周线信号: {weekly_result['weekly_signal']}")
print(f"10周涨幅: {weekly_result.get('return_10w', 0):.2f}%")
print(f"详情: {weekly_result.get('weekly_detail', [])}")

print("\n" + "=" * 60)
print("测试4: 综合股票分析")
print("=" * 60)

stock_result = analyze_stock_with_trend(df, "TEST.000001", "测试股票", "测试板块")
if stock_result:
    print(f"\n股票: {stock_result['name']}({stock_result['symbol']})")
    print(f"所属板块: {stock_result['sector']}")
    print(f"收盘价: {stock_result['close']:.2f}")
    print(f"涨跌幅: {stock_result['change_pct']:.2f}%")
    print(f"日线评分: {stock_result['daily_trend']['daily_score']}")
    print(f"周线评分: {stock_result['weekly_trend']['weekly_score']}")
    print(f"综合评分: {stock_result['total_score']:.2f}")
    print(f"状态: {stock_result['state']}")
    print(f"操作建议: {stock_result['action']}")
else:
    print("股票分析失败")

print("\n" + "=" * 60)
print("测试完成!")
print("=" * 60)
