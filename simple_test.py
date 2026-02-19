# coding=utf-8
"""简单测试脚本"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.supertrend import calculate_supertrend, calculate_trend_score, get_stock_state
import pandas as pd
import numpy as np
from datetime import datetime

def generate_trending_stock(days=100, trend='up'):
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    
    if trend == 'up':
        base = 100
        trend_factor = np.linspace(0, 30, days)
        noise = np.random.randn(days) * 2
        close = base + trend_factor + noise
    elif trend == 'down':
        base = 130
        trend_factor = np.linspace(0, -30, days)
        noise = np.random.randn(days) * 2
        close = base + trend_factor + noise
    else:
        close = 100 + np.sin(np.linspace(0, 4*np.pi, days)) * 10 + np.random.randn(days) * 2
    
    high = close * (1 + np.abs(np.random.randn(days)) * 0.02)
    low = close * (1 - np.abs(np.random.randn(days)) * 0.02)
    open_price = close + np.random.randn(days) * 1
    volume = np.random.randint(1000000, 10000000, days)
    
    if trend == 'up':
        volume = volume * (1 + np.linspace(0, 0.5, days))
    
    return pd.DataFrame({
        'open': open_price, 'high': high, 'low': low, 'close': close, 'volume': volume
    }, index=dates)

print("="*60)
print("趋势跟随选股系统 - 测试")
print("="*60)

# 测试上升趋势
print("\n【测试1: 上升趋势股票】")
df_up = generate_trending_stock(100, 'up')
df_up = calculate_supertrend(df_up, 14, 3.0)
df_up['vol_ma_20'] = df_up['volume'].rolling(window=20).mean()
df_up['ema_20'] = df_up['close'].ewm(span=20, adjust=False).mean()

last = df_up.iloc[-1]
print(f"收盘价: {last['close']:.2f}")
print(f"超级趋势: {last['supertrend']:.2f}")
print(f"趋势方向: {'上升' if last['trend_direction'] == 1 else '下降'}")

score = calculate_trend_score(df_up)
print(f"\n评分结果:")
print(f"  总分: {score['total_score']}分")
print(f"  状态: {score['state']}")
print(f"  操作: {score['action']}")

state, color, action = get_stock_state(score)
print(f"  状态判断: {state} ({color})")

# 测试下降趋势
print("\n【测试2: 下降趋势股票】")
df_down = generate_trending_stock(100, 'down')
df_down = calculate_supertrend(df_down, 14, 3.0)
df_down['vol_ma_20'] = df_down['volume'].rolling(window=20).mean()
df_down['ema_20'] = df_down['close'].ewm(span=20, adjust=False).mean()

last = df_down.iloc[-1]
print(f"收盘价: {last['close']:.2f}")
print(f"超级趋势: {last['supertrend']:.2f}")
print(f"趋势方向: {'上升' if last['trend_direction'] == 1 else '下降'}")

score = calculate_trend_score(df_down)
print(f"\n评分结果:")
print(f"  总分: {score['total_score']}分")
print(f"  状态: {score['state']}")
print(f"  操作: {score['action']}")

print("\n" + "="*60)
print("测试完成!")
print("="*60)
