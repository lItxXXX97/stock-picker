# coding=utf-8
"""
大盘状态判断模块
基于市场整体走势判断当前市场状态
"""
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict


def get_market_index_data() -> pd.DataFrame:
    """获取上证指数和深证成指数据"""
    try:
        df = ak.stock_zh_index_daily(symbol="sh000001")
        return df
    except Exception as e:
        print(f"获取大盘数据失败: {e}")
        return pd.DataFrame()


def get_shanghai_index_data(days: int = 60) -> pd.DataFrame:
    """获取上证指数历史数据"""
    try:
        df = ak.stock_zh_index_daily(symbol="sh000001")
        if df is not None and len(df) > 0:
            return df.tail(days)
    except Exception as e:
        print(f"获取上证指数失败: {e}")
    return pd.DataFrame()


def analyze_market_state() -> Dict:
    """
    分析大盘状态
    
    Returns:
        Dict: 大盘状态 {state, signal, detail, score}
    """
    df = get_shanghai_index_data(60)
    
    if df is None or len(df) < 30:
        return {
            'state': '无法判断',
            'signal': '观望',
            'detail': '数据获取失败',
            'score': 0,
            'index_change': 0,
            'volume_change': 0
        }
    
    df = df.copy()
    df['close'] = df['close'].astype(float)
    df['volume'] = df['volume'].astype(float)
    
    current_close = df['close'].iloc[-1]
    prev_close = df['close'].iloc[-2] if len(df) > 1 else current_close
    
    index_change = (current_close - prev_close) / prev_close * 100
    
    ma5 = df['close'].rolling(5).mean()
    ma10 = df['close'].rolling(10).mean()
    ma20 = df['close'].rolling(20).mean()
    ma60 = df['close'].rolling(60).mean()
    
    return_5d = (current_close - df['close'].iloc[-5]) / df['close'].iloc[-5] * 100 if len(df) >= 5 else 0
    return_10d = (current_close - df['close'].iloc[-10]) / df['close'].iloc[-10] * 100 if len(df) >= 10 else 0
    return_20d = (current_close - df['close'].iloc[-20]) / df['close'].iloc[-20] * 100 if len(df) >= 20 else 0
    
    vol_ma5 = df['volume'].rolling(5).mean()
    vol_ratio = df['volume'].iloc[-1] / vol_ma5.iloc[-1] if vol_ma5.iloc[-1] > 0 else 1
    
    ma_bullish = ma5.iloc[-1] > ma10.iloc[-1] > ma20.iloc[-1]
    ma_bearish = ma5.iloc[-1] < ma10.iloc[-1] < ma20.iloc[-1]
    
    above_ma20 = current_close > ma20.iloc[-1]
    above_ma60 = current_close > ma60.iloc[-1] if len(df) >= 60 else True
    
    score = 0
    detail_parts = []
    
    if index_change >= 1.5:
        score += 25
        detail_parts.append(f"今日大涨{index_change:.1f}%")
    elif index_change >= 0.5:
        score += 15
        detail_parts.append(f"今日上涨{index_change:.1f}%")
    elif index_change >= 0:
        score += 10
        detail_parts.append(f"今日微涨{index_change:.1f}%")
    else:
        detail_parts.append(f"今日下跌{index_change:.1f}%")
    
    if return_5d >= 5:
        score += 25
        detail_parts.append(f"5日涨幅{return_5d:.1f}%")
    elif return_5d >= 2:
        score += 18
        detail_parts.append(f"5日涨幅{return_5d:.1f}%")
    elif return_5d >= 0:
        score += 10
        detail_parts.append(f"5日微涨{return_5d:.1f}%")
    else:
        score += 5
        detail_parts.append(f"5日下跌{return_5d:.1f}%")
    
    if ma_bullish and above_ma20:
        score += 25
        detail_parts.append("均线多头排列")
    elif ma_bearish:
        score -= 15
        detail_parts.append("均线空头排列")
    elif above_ma20 and above_ma60:
        score += 15
        detail_parts.append("站上20/60日均线")
    elif above_ma20:
        score += 10
        detail_parts.append("站上20日均线")
    else:
        detail_parts.append("跌破20日均线")
    
    if vol_ratio >= 1.5:
        score += 15
        detail_parts.append(f"放量{int(vol_ratio*100)}%")
    elif vol_ratio >= 1.2:
        score += 10
        detail_parts.append(f"温和放量{int(vol_ratio*100)}%")
    
    if return_20d >= 10:
        score += 10
        detail_parts.append(f"20日涨幅{return_20d:.1f}%")
    
    score = max(0, min(100, score))
    
    if score >= 75:
        state = "强势上涨"
        signal = "积极参与"
        color = "red"
    elif score >= 55:
        state = "震荡上行"
        signal = "适量参与"
        color = "orange"
    elif score >= 35:
        state = "震荡整理"
        signal = "谨慎观望"
        color = "grey"
    else:
        state = "走势较弱"
        signal = "防守为主"
        color = "green"
    
    return {
        'state': state,
        'signal': signal,
        'detail': ' | '.join(detail_parts),
        'score': score,
        'color': color,
        'index_change': index_change,
        'return_5d': return_5d,
        'return_10d': return_10d,
        'return_20d': return_20d,
        'vol_ratio': vol_ratio,
        'ma_bullish': ma_bullish,
        'above_ma20': above_ma20,
        'current_index': current_close,
        'analyze_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }


def get_market_summary() -> str:
    """获取大盘简报"""
    state = analyze_market_state()
    return f"{state['state']} | {state['signal']} | {state['index_change']:+.2f}%"
