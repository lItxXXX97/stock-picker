# coding=utf-8
"""
多因子选股模块
提供多种选股因子：趋势、动量、成交量、波动率、资金面
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional


def calculate_momentum_factor(df: pd.DataFrame) -> Dict:
    """
    计算动量因子
    
    Args:
        df: 股票K线数据
    
    Returns:
        Dict: 动量因子得分 {momentum_score, momentum_signal}
    """
    if df is None or len(df) < 20:
        return {'momentum_score': 0, 'momentum_signal': 'unknown'}
    
    close = df['close'].astype(float)
    
    return_5d = (close.iloc[-1] - close.iloc[-5]) / close.iloc[-5] * 100 if len(close) >= 5 else 0
    return_10d = (close.iloc[-1] - close.iloc[-10]) / close.iloc[-10] * 100 if len(close) >= 10 else 0
    return_20d = (close.iloc[-1] - close.iloc[-20]) / close.iloc[-20] * 100 if len(close) >= 20 else 0
    
    momentum_score = 0
    
    if return_20d >= 15:
        momentum_score += 30
    elif return_20d >= 8:
        momentum_score += 22
    elif return_20d >= 3:
        momentum_score += 15
    elif return_20d >= 0:
        momentum_score += 8
    
    if return_10d >= 10:
        momentum_score += 25
    elif return_10d >= 5:
        momentum_score += 18
    elif return_10d >= 0:
        momentum_score += 10
    
    if return_5d >= 8:
        momentum_score += 25
    elif return_5d >= 3:
        momentum_score += 18
    elif return_5d >= 0:
        momentum_score += 10
    
    momentum_score = min(100, momentum_score)
    
    if momentum_score >= 70:
        signal = '强势动量'
    elif momentum_score >= 45:
        signal = '中等动量'
    else:
        signal = '弱势动量'
    
    return {
        'momentum_score': momentum_score,
        'momentum_signal': signal,
        'return_5d': return_5d,
        'return_10d': return_10d,
        'return_20d': return_20d
    }


def calculate_volume_factor(df: pd.DataFrame) -> Dict:
    """
    计算成交量因子
    
    Args:
        df: 股票K线数据
    
    Returns:
        Dict: 成交量因子得分 {volume_score, volume_signal}
    """
    if df is None or len(df) < 20:
        return {'volume_score': 0, 'volume_signal': 'unknown'}
    
    volume = df['volume'].astype(float)
    close = df['close'].astype(float)
    
    vol_ma5 = volume.rolling(5).mean()
    vol_ma10 = volume.rolling(10).mean()
    vol_ma20 = volume.rolling(20).mean()
    
    current_vol = volume.iloc[-1]
    vol_ratio_5 = current_vol / vol_ma5.iloc[-1] if vol_ma5.iloc[-1] > 0 else 1
    vol_ratio_10 = current_vol / vol_ma10.iloc[-1] if vol_ma10.iloc[-1] > 0 else 1
    vol_ratio_20 = current_vol / vol_ma20.iloc[-1] if vol_ma20.iloc[-1] > 0 else 1
    
    avg_vol_20 = vol_ma20.iloc[-1]
    price_change = (close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100 if len(close) > 1 else 0
    
    volume_score = 0
    
    if vol_ratio_5 >= 2.0:
        volume_score += 30
    elif vol_ratio_5 >= 1.5:
        volume_score += 22
    elif vol_ratio_5 >= 1.2:
        volume_score += 15
    elif vol_ratio_5 >= 1.0:
        volume_score += 8
    
    if vol_ratio_10 >= 1.8:
        volume_score += 25
    elif vol_ratio_10 >= 1.3:
        volume_score += 18
    elif vol_ratio_10 >= 1.0:
        volume_score += 10
    
    if price_change > 5 and vol_ratio_5 > 1.5:
        volume_score += 20
    elif price_change > 3 and vol_ratio_5 > 1.2:
        volume_score += 15
    elif price_change > 0 and vol_ratio_5 > 1.0:
        volume_score += 10
    
    if vol_ratio_20 >= 1.5:
        volume_score += 25
    elif vol_ratio_20 >= 1.2:
        volume_score += 15
    
    volume_score = min(100, volume_score)
    
    if volume_score >= 70:
        signal = '放量上涨'
    elif volume_score >= 45:
        signal = '量能正常'
    else:
        signal = '缩量整理'
    
    return {
        'volume_score': volume_score,
        'volume_signal': signal,
        'vol_ratio_5': vol_ratio_5,
        'vol_ratio_20': vol_ratio_20,
        'current_vol': current_vol
    }


def calculate_volatility_factor(df: pd.DataFrame) -> Dict:
    """
    计算波动率因子
    
    Args:
        df: 股票K线数据
    
    Returns:
        Dict: 波动率因子得分 {volatility_score, volatility_signal}
    """
    if df is None or len(df) < 20:
        return {'volatility_score': 50, 'volatility_signal': 'unknown'}
    
    close = df['close'].astype(float)
    high = df['high'].astype(float)
    low = df['low'].astype(float)
    
    returns = close.pct_change().dropna()
    daily_volatility = returns.std()
    annual_volatility = daily_volatility * np.sqrt(252) * 100
    
    price_range = (high.iloc[-1] - low.iloc[-1]) / low.iloc[-1] * 100
    avg_range = ((high - low) / low * 100).rolling(10).mean().iloc[-1]
    
    volatility_score = 50
    
    if annual_volatility <= 15:
        volatility_score += 25
        range_signal = '低波动'
    elif annual_volatility <= 25:
        volatility_score += 15
        range_signal = '适中'
    elif annual_volatility <= 40:
        volatility_score += 5
        range_signal = '高波动'
    else:
        range_signal = '极高波动'
    
    if avg_range <= 3:
        volatility_score += 15
    elif avg_range <= 5:
        volatility_score += 10
    elif avg_range <= 8:
        volatility_score += 5
    
    volatility_score = min(100, volatility_score)
    
    if volatility_score >= 70:
        signal = '稳定上涨'
    elif volatility_score >= 50:
        signal = '波动适中'
    else:
        signal = '波动较大'
    
    return {
        'volatility_score': volatility_score,
        'volatility_signal': signal,
        'annual_volatility': annual_volatility,
        'avg_range': avg_range
    }


def calculate_strength_factor(df: pd.DataFrame) -> Dict:
    """
    计算强度因子（相对大盘强度）
    
    Args:
        df: 股票K线数据
    
    Returns:
        Dict: 强度因子得分 {strength_score, strength_signal}
    """
    if df is None or len(df) < 20:
        return {'strength_score': 50, 'strength_signal': 'unknown'}
    
    close = df['close'].astype(float)
    
    stock_return_20 = (close.iloc[-1] - close.iloc[-20]) / close.iloc[-20] * 100 if len(close) >= 20 else 0
    stock_return_10 = (close.iloc[-1] - close.iloc[-10]) / close.iloc[-10] * 100 if len(close) >= 10 else 0
    
    strength_score = 50
    
    if stock_return_20 >= 20:
        strength_score += 30
    elif stock_return_20 >= 10:
        strength_score += 22
    elif stock_return_20 >= 5:
        strength_score += 15
    elif stock_return_20 >= 0:
        strength_score += 8
    
    if stock_return_10 >= 15:
        strength_score += 20
    elif stock_return_10 >= 8:
        strength_score += 15
    elif stock_return_10 >= 3:
        strength_score += 10
    
    ma5 = close.rolling(5).mean().iloc[-1]
    ma20 = close.rolling(20).mean().iloc[-1]
    ma60 = close.rolling(60).mean().iloc[-1] if len(close) >= 60 else ma20
    
    if ma5 > ma20 > ma60:
        strength_score += 25
    elif ma5 > ma20:
        strength_score += 15
    
    strength_score = min(100, strength_score)
    
    if strength_score >= 75:
        signal = '强于大盘'
    elif strength_score >= 50:
        signal = '同步大盘'
    else:
        signal = '弱于大盘'
    
    return {
        'strength_score': strength_score,
        'strength_signal': signal,
        'stock_return_20': stock_return_20
    }


def calculate_multi_factor_score(df: pd.DataFrame, factor_weights: Dict = None) -> Dict:
    """
    计算多因子综合评分
    
    Args:
        df: 股票K线数据
        factor_weights: 因子权重配置
    
    Returns:
        Dict: 多因子综合评分
    """
    if factor_weights is None:
        factor_weights = {
            'trend': 0.30,
            'momentum': 0.20,
            'volume': 0.20,
            'volatility': 0.15,
            'strength': 0.15
        }
    
    from .supertrend import calculate_trend_score
    
    trend_factor = calculate_trend_score(df) if df is not None and len(df) >= 20 else {'score': 50}
    momentum_factor = calculate_momentum_factor(df)
    volume_factor = calculate_volume_factor(df)
    volatility_factor = calculate_volatility_factor(df)
    strength_factor = calculate_strength_factor(df)
    
    total_score = (
        trend_factor.get('score', 50) * factor_weights.get('trend', 0.30) +
        momentum_factor.get('momentum_score', 50) * factor_weights.get('momentum', 0.20) +
        volume_factor.get('volume_score', 50) * factor_weights.get('volume', 0.20) +
        volatility_factor.get('volatility_score', 50) * factor_weights.get('volatility', 0.15) +
        strength_factor.get('strength_score', 50) * factor_weights.get('strength', 0.15)
    )
    
    if total_score >= 70:
        action = '强烈买入'
    elif total_score >= 60:
        action = '买入'
    elif total_score >= 50:
        action = '关注'
    elif total_score >= 40:
        action = '观望'
    else:
        action = '回避'
    
    return {
        'total_score': round(total_score, 1),
        'action': action,
        'trend_score': trend_factor.get('score', 50),
        'momentum_score': momentum_factor.get('momentum_score', 50),
        'volume_score': volume_factor.get('volume_score', 50),
        'volatility_score': volatility_factor.get('volatility_score', 50),
        'strength_score': strength_factor.get('strength_score', 50),
        'trend_signal': trend_factor.get('signal', 'unknown'),
        'momentum_signal': momentum_factor.get('momentum_signal', 'unknown'),
        'volume_signal': volume_factor.get('volume_signal', 'unknown'),
        'volatility_signal': volatility_factor.get('volatility_signal', 'unknown'),
        'strength_signal': strength_factor.get('strength_signal', 'unknown')
    }


def filter_stocks_by_factors(stocks: List[Dict], min_scores: Dict = None) -> List[Dict]:
    """
    根据多因子评分筛选股票
    
    Args:
        stocks: 股票列表
        min_scores: 最小评分要求
    
    Returns:
        List: 筛选后的股票列表
    """
    if min_scores is None:
        min_scores = {
            'total_score': 50,
            'trend_score': 45,
            'momentum_score': 40,
            'volume_score': 40,
            'strength_score': 45
        }
    
    filtered = []
    
    for stock in stocks:
        total = stock.get('total_score', 0)
        
        if total >= min_scores.get('total_score', 50):
            if (stock.get('trend_score', 0) >= min_scores.get('trend_score', 45) and
                stock.get('momentum_score', 0) >= min_scores.get('momentum_score', 40) and
                stock.get('volume_score', 0) >= min_scores.get('volume_score', 40) and
                stock.get('strength_score', 0) >= min_scores.get('strength_score', 45)):
                filtered.append(stock)
    
    filtered.sort(key=lambda x: x.get('total_score', 0), reverse=True)
    
    return filtered


def calculate_consolidation_breakout_factor(df: pd.DataFrame) -> Dict:
    """
    计算横盘突破因子（趋势预备队）
    特征：大趋势向上，短期横盘震荡，准备突破
    
    筛选条件：
    1. 长期趋势向上（20日均线>60日均线）
    2. 短期横盘震荡（20日内振幅<15%）
    3. 成交量缩量横盘（量能萎缩到地量）
    4. 均线黏合（5日、10日、20日均线收敛）
    
    Args:
        df: 股票K线数据
    
    Returns:
        Dict: 横盘突破因子得分
    """
    if df is None or len(df) < 60:
        return {'breakout_score': 0, 'breakout_signal': '数据不足'}
    
    close = df['close'].astype(float)
    volume = df['volume'].astype(float)
    
    ma5 = close.rolling(5).mean()
    ma20 = close.rolling(20).mean()
    ma60 = close.rolling(60).mean()
    
    volatility_20 = (close.rolling(20).max() - close.rolling(20).min()) / close.rolling(20).min() * 100
    
    vol_ma20 = volume.rolling(20).mean()
    current_vol_ratio = volume.iloc[-1] / vol_ma20.iloc[-1] if vol_ma20.iloc[-1] > 0 else 1
    
    avg_vol_60 = volume.rolling(60).mean()
    vol_shrink_ratio = vol_ma20.iloc[-1] / avg_vol_60.iloc[-1] if avg_vol_60.iloc[-1] > 0 else 1
    
    ma_convergence = abs(ma5.iloc[-1] - ma20.iloc[-1]) / ma20.iloc[-1] * 100
    
    breakout_score = 0
    signals = []
    
    if ma20.iloc[-1] > ma60.iloc[-1]:
        breakout_score += 30
        signals.append('长期趋势向上')
    
    if volatility_20.iloc[-1] <= 10:
        breakout_score += 25
        signals.append('横盘震荡')
    elif volatility_20.iloc[-1] <= 15:
        breakout_score += 15
        signals.append('小幅震荡')
    
    if vol_shrink_ratio <= 0.6:
        breakout_score += 25
        signals.append('地量横盘')
    elif vol_shrink_ratio <= 0.8:
        breakout_score += 15
        signals.append('缩量横盘')
    
    if ma_convergence <= 2:
        breakout_score += 20
        signals.append('均线黏合')
    elif ma_convergence <= 5:
        breakout_score += 10
        signals.append('均线收敛')
    
    if current_vol_ratio >= 1.5:
        breakout_score += 10
        signals.append('放量异动')
    
    breakout_score = min(100, breakout_score)
    
    if breakout_score >= 70:
        signal = '横盘突破临界'
    elif breakout_score >= 50:
        signal = '趋势预备队'
    elif breakout_score >= 35:
        signal = '横盘整理'
    else:
        signal = '趋势不明'
    
    return {
        'breakout_score': breakout_score,
        'breakout_signal': signal,
        'signals': signals,
        'volatility_20': volatility_20.iloc[-1] if len(volatility_20) > 0 else 0,
        'vol_shrink_ratio': vol_shrink_ratio,
        'ma_convergence': ma_convergence,
        'long_term_trend': '向上' if ma20.iloc[-1] > ma60.iloc[-1] else '向下'
    }


def filter_consolidation_breakout_stocks(stocks: List[Dict], min_breakout_score: int = 40) -> List[Dict]:
    """
    筛选趋势预备队股票
    
    Args:
        stocks: 股票列表
        min_breakout_score: 最小横盘突破评分
    
    Returns:
        List: 筛选后的股票列表
    """
    filtered = [s for s in stocks if s.get('breakout_score', 0) >= min_breakout_score]
    filtered.sort(key=lambda x: x.get('breakout_score', 0), reverse=True)
    return filtered
