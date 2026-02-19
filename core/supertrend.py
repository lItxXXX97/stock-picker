# coding=utf-8
"""
超级趋势ATR指标计算模块
核心功能：计算超级趋势指标，判断趋势方向和强度
增强功能：BOLL+唐奇安共振、ADX趋势强度、MACD确认
"""
import numpy as np
import pandas as pd


def calculate_atr(df, period=14):
    """
    计算ATR(平均真实波幅)
    
    Args:
        df: DataFrame，包含high, low, close列
        period: ATR计算周期
    
    Returns:
        Series: ATR值
    """
    df = df.copy()
    
    df['tr'] = np.maximum(
        df['high'] - df['low'],
        np.maximum(
            abs(df['high'] - df['close'].shift(1)),
            abs(df['low'] - df['close'].shift(1))
        )
    )
    
    df['atr'] = df['tr'].rolling(window=period).mean()
    
    return df['atr']


def calculate_bollinger_bands(df, period=20, num_std=2):
    """
    计算布林带 (BOLL)
    
    Args:
        df: DataFrame
        period: 均线周期
        num_std: 标准差倍数
    
    Returns:
        DataFrame: 包含BOLL上下轨
    """
    df = df.copy()
    
    df['bb_middle'] = df['close'].rolling(window=period).mean()
    df['bb_std'] = df['close'].rolling(window=period).std()
    df['bb_upper'] = df['bb_middle'] + num_std * df['bb_std']
    df['bb_lower'] = df['bb_middle'] - num_std * df['bb_std']
    
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle'] * 100
    
    return df


def calculate_donchian_channel(df, period=20):
    """
    计算唐奇安通道 (Donchian Channel)
    
    Args:
        df: DataFrame
        period: 周期
    
    Returns:
        DataFrame: 包含唐奇安上下轨
    """
    df = df.copy()
    
    df['donchian_upper'] = df['high'].rolling(window=period).max()
    df['donchian_lower'] = df['low'].rolling(window=period).min()
    df['donchian_middle'] = (df['donchian_upper'] + df['donchian_lower']) / 2
    
    return df


def calculate_adx(df, period=14):
    """
    计算ADX (平均趋向指数)
    用于衡量趋势强度
    
    Args:
        df: DataFrame
        period: 周期
    
    Returns:
        DataFrame: 包含ADX, +DI, -DI
    """
    df = df.copy()
    
    high = df['high']
    low = df['low']
    close = df['close']
    
    df['plus_dm'] = np.where(
        (high - high.shift(1)) > (low.shift(1) - low),
        np.maximum(high - high.shift(1), 0),
        0
    )
    df['minus_dm'] = np.where(
        (low.shift(1) - low) > (high - high.shift(1)),
        np.maximum(low.shift(1) - low, 0),
        0
    )
    
    df['atr_14'] = calculate_atr(df, period)
    
    df['plus_di'] = (df['plus_dm'].rolling(window=period).mean() / df['atr_14']) * 100
    df['minus_di'] = (df['minus_dm'].rolling(window=period).mean() / df['atr_14']) * 100
    
    dx = np.abs(df['plus_di'] - df['minus_di']) / (df['plus_di'] + df['minus_di']) * 100
    df['adx'] = dx.rolling(window=period).mean()
    
    return df


def calculate_macd(df, fast_period=12, slow_period=26, signal_period=9):
    """
    计算MACD
    
    Args:
        df: DataFrame
        fast_period: 快线周期
        slow_period: 慢线周期
        signal_period: 信号线周期
    
    Returns:
        DataFrame: 包含MACD, signal, histogram
    """
    df = df.copy()
    
    df['ema_fast'] = df['close'].ewm(span=fast_period, adjust=False).mean()
    df['ema_slow'] = df['close'].ewm(span=slow_period, adjust=False).mean()
    
    df['macd'] = df['ema_fast'] - df['ema_slow']
    df['macd_signal'] = df['macd'].ewm(span=signal_period, adjust=False).mean()
    df['macd_histogram'] = df['macd'] - df['macd_signal']
    
    return df


def calculate_consolidation(df, period=60):
    """
    计算长期蓄势识别
    识别价格长期在狭窄区间内波动的股票
    
    Args:
        df: DataFrame
        period: 观察周期
    
    Returns:
        dict: 蓄势信息
    """
    if len(df) < period:
        return {'is_consolidating': False, 'amplitude': 0, 'width_pct': 0}
    
    recent = df.tail(period)
    high = recent['high'].max()
    low = recent['low'].min()
    close = df['close'].iloc[-1]
    
    amplitude = (high - low) / low * 100
    
    result = {
        'is_consolidating': amplitude < 30,
        'amplitude': amplitude,
        'consolidation_high': high,
        'consolidation_low': low,
        'price_position_in_range': (close - low) / (high - low) if high > low else 0.5
    }
    
    return result


def calculate_supertrend(df, atr_period=14, multiplier=3.0):
    """
    计算超级趋势指标
    
    Args:
        df: DataFrame，包含high, low, close列
        atr_period: ATR计算周期
        multiplier: ATR乘数
    
    Returns:
        DataFrame: 包含超级趋势相关列
    """
    df = df.copy()
    
    df['atr'] = calculate_atr(df, atr_period)
    
    df['hl2'] = (df['high'] + df['low']) / 2
    
    df['upper_band'] = df['hl2'] + multiplier * df['atr']
    df['lower_band'] = df['hl2'] - multiplier * df['atr']
    
    df['supertrend'] = 0.0
    df['trend_direction'] = 0
    
    for i in range(1, len(df)):
        if pd.isna(df['atr'].iloc[i]):
            df.loc[df.index[i], 'supertrend'] = df['upper_band'].iloc[i]
            df.loc[df.index[i], 'trend_direction'] = 1
            continue
        
        prev_trend = df['trend_direction'].iloc[i-1] if i > 0 else 1
        prev_supertrend = df['supertrend'].iloc[i-1] if i > 0 else df['lower_band'].iloc[i]
        
        if prev_trend == 1:
            if df['close'].iloc[i] < prev_supertrend:
                df.loc[df.index[i], 'supertrend'] = df['upper_band'].iloc[i]
                df.loc[df.index[i], 'trend_direction'] = -1
            else:
                df.loc[df.index[i], 'supertrend'] = max(df['lower_band'].iloc[i], prev_supertrend)
                df.loc[df.index[i], 'trend_direction'] = 1
        else:
            if df['close'].iloc[i] > prev_supertrend:
                df.loc[df.index[i], 'supertrend'] = df['lower_band'].iloc[i]
                df.loc[df.index[i], 'trend_direction'] = 1
            else:
                df.loc[df.index[i], 'supertrend'] = min(df['upper_band'].iloc[i], prev_supertrend)
                df.loc[df.index[i], 'trend_direction'] = -1
    
    return df


def calculate_trend_score(df, weights=None):
    """
    计算趋势评分（趋势跟随专用）
    
    评分维度：
    1. 趋势方向得分（30分）：超级趋势方向
    2. 趋势强度得分（25分）：ADX、均线斜率
    3. 成交量确认得分（20分）：成交量放大
    4. 价格位置得分（15分）：价格相对位置
    5. 动量得分（10分）：涨跌幅、突破
    
    Args:
        df: DataFrame，包含超级趋势计算结果
        weights: 权重配置
    
    Returns:
        dict: 评分详情
    """
    if weights is None:
        weights = {
            'trend_direction': 30,
            'trend_strength': 25,
            'volume_confirm': 20,
            'price_position': 15,
            'momentum': 10
        }
    
    if len(df) < 20:
        return None
    
    last = df.iloc[-1]
    prev = df.iloc[-2]
    prev5 = df.iloc[-6] if len(df) > 5 else prev
    
    score_detail = {}
    total_score = 0
    
    # ========== 1. 趋势方向得分（30分）==========
    trend_direction_score = 0
    trend_direction = last.get('trend_direction', 0)
    
    if trend_direction == 1:
        trend_direction_score = 30
        score_detail['trend_status'] = "上升趋势"
    elif trend_direction == -1:
        trend_direction_score = 0
        score_detail['trend_status'] = "下降趋势"
    else:
        trend_direction_score = 15
        score_detail['trend_status'] = "趋势不明"
    
    # 趋势转向加分
    prev_trend_direction = prev.get('trend_direction', 0)
    if prev_trend_direction == -1 and trend_direction == 1:
        trend_direction_score += 5
        score_detail['trend_event'] = "趋势转多"
    elif prev_trend_direction == 1 and trend_direction == -1:
        score_detail['trend_event'] = "趋势转空"
    
    score_detail['trend_direction_score'] = min(trend_direction_score, weights['trend_direction'])
    total_score += score_detail['trend_direction_score']
    
    # ========== 2. 趋势强度得分（25分）==========
    trend_strength_score = 0
    
    # 2.1 价格与超级趋势的距离
    supertrend = last.get('supertrend', 0)
    close = last.get('close', 0)
    if supertrend > 0 and close > 0:
        distance_ratio = (close - supertrend) / supertrend
        if distance_ratio > 0.05:
            trend_strength_score += 10
            score_detail['trend_distance'] = "强势远离趋势线"
        elif distance_ratio > 0.02:
            trend_strength_score += 7
            score_detail['trend_distance'] = "正常偏离"
        elif distance_ratio > 0:
            trend_strength_score += 5
            score_detail['trend_distance'] = "贴近趋势线"
        else:
            score_detail['trend_distance'] = "趋势线下方"
    
    # 2.2 均线斜率（趋势持续性）
    if 'ema_20' in df.columns:
        ema_20_slope = (last['ema_20'] - prev5['ema_20']) / prev5['ema_20'] * 100 if prev5['ema_20'] > 0 else 0
        if ema_20_slope > 2:
            trend_strength_score += 10
            score_detail['ma_slope'] = "均线陡峭向上"
        elif ema_20_slope > 0.5:
            trend_strength_score += 7
            score_detail['ma_slope'] = "均线平稳向上"
        elif ema_20_slope > 0:
            trend_strength_score += 3
            score_detail['ma_slope'] = "均线微幅向上"
        else:
            score_detail['ma_slope'] = "均线向下"
    
    # 2.3 连续上涨天数
    up_days = 0
    for i in range(1, min(10, len(df))):
        if df.iloc[-i]['close'] > df.iloc[-i-1]['close']:
            up_days += 1
        else:
            break
    
    if up_days >= 5:
        trend_strength_score += 5
        score_detail['up_days'] = f"连续{up_days}天上涨"
    elif up_days >= 3:
        trend_strength_score += 3
        score_detail['up_days'] = f"连续{up_days}天上涨"
    
    score_detail['trend_strength_score'] = min(trend_strength_score, weights['trend_strength'])
    total_score += score_detail['trend_strength_score']
    
    # ========== 3. 成交量确认得分（20分）==========
    volume_score = 0
    
    volume = last.get('volume', 0)
    vol_ma_20 = last.get('vol_ma_20', 0)
    
    if vol_ma_20 > 0:
        vol_ratio = volume / vol_ma_20
        
        if vol_ratio >= 2.0:
            volume_score = 20
            score_detail['volume_status'] = f"巨量({vol_ratio:.1f}倍)"
        elif vol_ratio >= 1.5:
            volume_score = 15
            score_detail['volume_status'] = f"放量({vol_ratio:.1f}倍)"
        elif vol_ratio >= 1.2:
            volume_score = 10
            score_detail['volume_status'] = f"温和放量({vol_ratio:.1f}倍)"
        elif vol_ratio >= 0.8:
            volume_score = 5
            score_detail['volume_status'] = f"量能正常({vol_ratio:.1f}倍)"
        else:
            score_detail['volume_status'] = f"缩量({vol_ratio:.1f}倍)"
    else:
        score_detail['volume_status'] = "无法计算"
    
    score_detail['volume_score'] = min(volume_score, weights['volume_confirm'])
    total_score += score_detail['volume_score']
    
    # ========== 4. 价格位置得分（15分）==========
    price_position_score = 0
    
    high_20 = last.get('high_20d', 0) or df['high'].tail(20).max()
    low_20 = last.get('low_20d', 0) or df['low'].tail(20).min()
    
    if high_20 > low_20:
        price_position = (close - low_20) / (high_20 - low_20)
        
        if price_position >= 0.95:
            price_position_score = 15
            score_detail['price_position'] = "接近新高"
        elif price_position >= 0.8:
            price_position_score = 12
            score_detail['price_position'] = "强势区域"
        elif price_position >= 0.6:
            price_position_score = 8
            score_detail['price_position'] = "中上区域"
        elif price_position >= 0.4:
            price_position_score = 5
            score_detail['price_position'] = "中间区域"
        else:
            score_detail['price_position'] = "弱势区域"
    
    # 是否突破20日高点
    if close >= high_20 * 0.98:
        price_position_score += 3
        score_detail['breakout'] = "突破20日高点"
    
    score_detail['price_position_score'] = min(price_position_score, weights['price_position'])
    total_score += score_detail['price_position_score']
    
    # ========== 5. 动量得分（10分）==========
    momentum_score = 0
    
    # 5日涨幅
    if len(df) >= 5:
        return_5d = (close - df.iloc[-5]['close']) / df.iloc[-5]['close'] * 100
        if return_5d > 10:
            momentum_score += 5
            score_detail['return_5d'] = f"5日涨{return_5d:.1f}%"
        elif return_5d > 5:
            momentum_score += 3
            score_detail['return_5d'] = f"5日涨{return_5d:.1f}%"
        elif return_5d > 0:
            momentum_score += 1
            score_detail['return_5d'] = f"5日涨{return_5d:.1f}%"
        else:
            score_detail['return_5d'] = f"5日跌{return_5d:.1f}%"
    
    # 20日涨幅
    if len(df) >= 20:
        return_20d = (close - df.iloc[-20]['close']) / df.iloc[-20]['close'] * 100
        if return_20d > 20:
            momentum_score += 5
            score_detail['return_20d'] = f"20日涨{return_20d:.1f}%"
        elif return_20d > 10:
            momentum_score += 3
            score_detail['return_20d'] = f"20日涨{return_20d:.1f}%"
        elif return_20d > 0:
            momentum_score += 1
            score_detail['return_20d'] = f"20日涨{return_20d:.1f}%"
        else:
            score_detail['return_20d'] = f"20日跌{return_20d:.1f}%"
    
    score_detail['momentum_score'] = min(momentum_score, weights['momentum'])
    total_score += score_detail['momentum_score']
    
    # ========== 汇总 ==========
    score_detail['total_score'] = total_score
    
    # 趋势状态判断
    if total_score >= 80:
        score_detail['state'] = "强势上涨"
        score_detail['action'] = "持有/加仓"
    elif total_score >= 65:
        score_detail['state'] = "趋势向上"
        score_detail['action'] = "持有"
    elif total_score >= 50:
        score_detail['state'] = "震荡偏强"
        score_detail['action'] = "观望"
    elif total_score >= 35:
        score_detail['state'] = "震荡偏弱"
        score_detail['action'] = "减仓"
    else:
        score_detail['state'] = "趋势向下"
        score_detail['action'] = "离场"
    
    return score_detail


def get_stock_state(score_detail):
    """
    根据评分获取股票状态
    
    Args:
        score_detail: 评分详情
    
    Returns:
        tuple: (状态, 颜色, 操作建议)
    """
    if score_detail is None:
        return "数据不足", "灰色", "等待数据"
    
    total_score = score_detail.get('total_score', 0)
    trend_status = score_detail.get('trend_status', '')
    trend_event = score_detail.get('trend_event', '')
    
    if trend_event == "趋势转多":
        return "趋势转多", "红色", "买入信号"
    elif trend_event == "趋势转空":
        return "趋势转空", "绿色", "卖出信号"
    elif total_score >= 80:
        return "强势上涨", "红色", "持有/加仓"
    elif total_score >= 65:
        return "趋势向上", "橙色", "持有"
    elif total_score >= 50:
        return "震荡偏强", "黄色", "观望"
    elif total_score >= 35:
        return "震荡偏弱", "灰色", "减仓"
    else:
        return "趋势向下", "绿色", "离场"


def check_breakout(df, lookback=20):
    """
    检查是否突破（增强版：BOLL+唐奇安共振）
    
    Args:
        df: DataFrame
        lookback: 回看天数
    
    Returns:
        dict: 突破信息
    """
    if len(df) < lookback:
        return None
    
    last = df.iloc[-1]
    close = last.get('close', 0)
    
    high_n = df['high'].tail(lookback).max()
    low_n = df['low'].tail(lookback).min()
    
    result = {
        'is_breakout_up': False,
        'is_breakout_down': False,
        'high_n': high_n,
        'low_n': low_n,
        'breakout_type': None,
        'boll_breakout': False,
        'donchian_breakout': False,
        'resonance_breakout': False,
        'volume_confirm': False,
        'adx_strong': False,
        'macd_golden_cross': False,
        'consolidation_info': {}
    }
    
    if close >= high_n * 0.98:
        result['is_breakout_up'] = True
        result['donchian_breakout'] = True
        result['breakout_type'] = "向上突破"
    
    if close <= low_n * 1.02:
        result['is_breakout_down'] = True
        result['breakout_type'] = "向下突破"
    
    if 'bb_upper' in df.columns:
        bb_upper = last.get('bb_upper', 0)
        if close >= bb_upper * 0.99:
            result['boll_breakout'] = True
    
    if result['boll_breakout'] and result['donchian_breakout']:
        result['resonance_breakout'] = True
    
    if 'vol_ma_20' in df.columns and last.get('vol_ma_20', 0) > 0:
        vol_ratio = last['volume'] / last['vol_ma_20']
        if vol_ratio >= 1.5:
            result['volume_confirm'] = True
    
    if 'adx' in df.columns:
        adx = last.get('adx', 0)
        if adx > 25:
            result['adx_strong'] = True
    
    if 'macd' in df.columns and 'macd_signal' in df.columns:
        if last.get('macd', 0) > last.get('macd_signal', 0):
            prev = df.iloc[-2] if len(df) > 1 else last
            if prev.get('macd', 0) <= prev.get('macd_signal', 0):
                result['macd_golden_cross'] = True
    
    if len(df) >= 60:
        result['consolidation_info'] = calculate_consolidation(df, 60)
    
    return result
