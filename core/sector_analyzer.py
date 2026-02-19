# coding=utf-8
"""
板块分析模块 - 基于东方财富API (AKShare)
"""
import akshare as ak
import pandas as pd
import numpy as np
import os
import json
from datetime import datetime
from typing import Dict, List
import time


def get_sector_data() -> pd.DataFrame:
    """
    获取东方财富行业板块实时数据
    
    Returns:
        DataFrame: 板块数据，包含涨跌幅、涨跌家数等
    """
    try:
        df = ak.stock_board_industry_name_em()
        return df
    except Exception as e:
        print(f"获取板块数据失败: {e}")
        return pd.DataFrame()


def get_sector_historical(sector_code: str, days: int = 250) -> pd.DataFrame:
    """
    获取板块历史K线数据（支持日线和周线）
    
    Args:
        sector_code: 板块名称，如 "银行"、"半导体"
        days: 天数（获取足够长用于计算周线）
    
    Returns:
        DataFrame: K线数据
    """
    try:
        # 获取日线数据用于计算周线
        df = ak.stock_board_industry_hist_em(
            symbol=sector_code,
            period="日k",
            start_date=(datetime.now() - pd.Timedelta(days=days)).strftime('%Y%m%d'),
            end_date=datetime.now().strftime('%Y%m%d'),
            adjust="qfq"
        )
        return df
    except Exception as e:
        print(f"获取板块 {sector_code} 历史数据失败: {e}")
        return pd.DataFrame()


def convert_to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    """
    将日K线转换为周K线
    
    Args:
        df: 日K线数据
    
    Returns:
        DataFrame: 周K线数据
    """
    if df is None or len(df) == 0:
        return df
    
    df = df.copy()
    
    date_col = '日期' if '日期' in df.columns else ('date' if 'date' in df.columns else None)
    if date_col:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.set_index(date_col)
    elif isinstance(df.index, pd.DatetimeIndex):
        pass
    else:
        return pd.DataFrame()
    
    col_map = {
        'open': '开盘',
        'close': '收盘', 
        'high': '最高',
        'low': '最低',
        'volume': '成交量'
    }
    
    available_cols = {}
    for eng, cn in col_map.items():
        if eng in df.columns:
            available_cols[eng] = eng
        elif cn in df.columns:
            available_cols[eng] = cn
    
    weekly = pd.DataFrame()
    if 'open' in available_cols:
        weekly['开盘'] = df[available_cols['open']].resample('W-MON').first()
    if 'close' in available_cols:
        weekly['收盘'] = df[available_cols['close']].resample('W-MON').last()
    if 'high' in available_cols:
        weekly['最高'] = df[available_cols['high']].resample('W-MON').max()
    if 'low' in available_cols:
        weekly['最低'] = df[available_cols['low']].resample('W-MON').min()
    if 'volume' in available_cols:
        weekly['成交量'] = df[available_cols['volume']].resample('W-MON').sum()
    
    weekly = weekly.dropna()
    
    if len(weekly) > 0 and date_col:
        weekly = weekly.reset_index()
        weekly.rename(columns={date_col: '日期'}, inplace=True)
    
    return weekly


def analyze_sector_with_history(sector_info: Dict, sector_name: str = "") -> Dict:
    """
    综合分析板块（实时数据 + 周线走势）
    使用周线来判断中长期趋势
    
    Args:
        sector_info: 实时板块数据
        sector_name: 板块名称
    
    Returns:
        Dict: 综合分析结果
    """
    try:
        sector_code = sector_info.get('sector_code', '')
        
        # 获取足够长的历史数据（用于计算周线）
        hist_df = get_sector_historical(sector_name, days=250)
        
        if hist_df is None or len(hist_df) < 40:
            return analyze_single_sector(sector_info, sector_name)
        
        # 转换为周K线
        weekly_df = convert_to_weekly(hist_df)
        
        if weekly_df is None or len(weekly_df) < 10:
            return analyze_single_sector(sector_info, sector_name)
        
        # 使用周线计算指标
        close = weekly_df['收盘'].astype(float)
        high = weekly_df['最高'].astype(float)
        low = weekly_df['最低'].astype(float)
        volume = weekly_df['成交量'].astype(float)
        
        current_close = close.iloc[-1]
        
        # 周线涨跌幅
        return_5w = (current_close - close.iloc[-5]) / close.iloc[-5] * 100 if len(close) >= 5 else 0
        return_10w = (current_close - close.iloc[-10]) / close.iloc[-10] * 100 if len(close) >= 10 else 0
        return_20w = (current_close - close.iloc[-20]) / close.iloc[-20] * 100 if len(close) >= 20 else 0
        
        # 周线均线系统
        ma5_w = close.rolling(5).mean()
        ma10_w = close.rolling(10).mean()
        ma20_w = close.rolling(20).mean()
        
        # 趋势判断（基于周线）
        ma_bullish = ma5_w.iloc[-1] > ma10_w.iloc[-1] > ma20_w.iloc[-1]
        ma_bearish = ma5_w.iloc[-1] < ma10_w.iloc[-1] < ma20_w.iloc[-1]
        
        trend_direction = 1 if ma_bullish else (-1 if ma_bearish else 0)
        
        # 实时数据
        change_pct = float(str(sector_info.get('涨跌幅', '0')).replace('%', ''))
        up_count = int(sector_info.get('上涨家数', 0))
        down_count = int(sector_info.get('下跌家数', 0))
        total_count = up_count + down_count
        up_ratio = up_count / total_count * 100 if total_count > 0 else 0
        
        score = 0
        score_detail = {}
        
        # 1. 周线趋势评分 (40分) - 中长期趋势
        if return_10w >= 15:
            score += 40
            score_detail['weekly_trend'] = f"10周大涨{return_10w:.1f}%"
        elif return_10w >= 8:
            score += 32
            score_detail['weekly_trend'] = f"10周上涨{return_10w:.1f}%"
        elif return_10w >= 3:
            score += 24
            score_detail['weekly_trend'] = f"10周上涨{return_10w:.1f}%"
        elif return_10w >= 0:
            score += 16
            score_detail['weekly_trend'] = f"10周微涨{return_10w:.1f}%"
        elif return_10w >= -5:
            score += 8
            score_detail['weekly_trend'] = f"10周小跌{return_10w:.1f}%"
        
        # 2. 周线均线系统 (25分)
        if ma_bullish:
            spread = (ma5_w.iloc[-1] - ma20_w.iloc[-1]) / ma20_w.iloc[-1] * 100
            if spread > 10:
                score += 25
                score_detail['weekly_ma'] = "周线多头发散"
            else:
                score += 20
                score_detail['weekly_ma'] = "周线多头排列"
        elif ma_bearish:
            score_detail['weekly_ma'] = "周线空头排列"
        else:
            score += 12
            score_detail['weekly_ma'] = "周线均线缠绕"
        
        # 3. 实时涨跌 (15分)
        if change_pct >= 3:
            score += 15
            score_detail['realtime'] = f"今日大涨{change_pct:.1f}%"
        elif change_pct >= 1:
            score += 11
            score_detail['realtime'] = f"今日上涨{change_pct:.1f}%"
        elif change_pct >= 0:
            score += 7
            score_detail['realtime'] = f"今日微涨{change_pct:.1f}%"
        else:
            score_detail['realtime'] = f"今日{change_pct:.1f}%"
        
        # 4. 上涨家数比例 (10分)
        if up_ratio >= 70:
            score += 10
            score_detail['stocks'] = f"{up_ratio:.0f}%上涨"
        elif up_ratio >= 50:
            score += 7
            score_detail['stocks'] = f"{up_ratio:.0f}%上涨"
        elif up_ratio >= 30:
            score += 3
            score_detail['stocks'] = f"{up_ratio:.0f}%上涨"
        
        # 5. 周线量能配合 (10分)
        vol_ma = volume.rolling(10).mean()
        vol_ratio = volume.iloc[-1] / vol_ma.iloc[-1] if vol_ma.iloc[-1] > 0 else 1
        if vol_ratio >= 1.5:
            score += 10
            score_detail['volume'] = f"周线放量{vol_ratio:.1f}倍"
        elif vol_ratio >= 1.2:
            score += 7
            score_detail['volume'] = f"周线温和放量{vol_ratio:.1f}倍"
        
        score = min(100, score)
        
        # 状态判断
        if score >= 75:
            state = "强势上涨"
            action = "重点关注"
            color = "red"
        elif score >= 55:
            state = "趋势向上"
            action = "可以参与"
            color = "orange"
        elif score >= 40:
            state = "震荡整理"
            action = "观望等待"
            color = "yellow"
        elif score >= 25:
            state = "趋势偏弱"
            action = "谨慎参与"
            color = "gray"
        else:
            state = "下跌趋势"
            action = "回避"
            color = "green"
        
        leader_stock = sector_info.get('领涨股票', '')
        leader_change = str(sector_info.get('领涨股票-涨跌幅', '0')).replace('%', '')
        
        return {
            'sector_name': sector_name,
            'sector_code': sector_code,
            'close': current_close,
            'change_pct': change_pct,
            'return_5d': return_5w,
            'return_10d': return_10w,
            'return_20d': return_20w,
            'trend_direction': trend_direction,
            'trend_event': '',
            'supertrend': 0,
            'score': score,
            'score_detail': score_detail,
            'state': state,
            'action': action,
            'color': color,
            'ma_bullish': ma_bullish,
            'vol_ratio': vol_ratio,
            'price_position': up_ratio / 100,
            'up_count': up_count,
            'down_count': down_count,
            'total_stocks': total_count,
            'up_ratio': up_ratio,
            'leader_stock': leader_stock,
            'leader_change': leader_change,
            'analyze_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
    except Exception as e:
        print(f"分析板块 {sector_name} 失败: {e}")
        return analyze_single_sector(sector_info, sector_name)


def analyze_single_sector(sector_info: Dict, sector_name: str = "") -> Dict:
    """
    简单分析单个板块（仅用实时数据）
    """
    try:
        change_pct = float(str(sector_info.get('涨跌幅', '0')).replace('%', ''))
        up_count = int(sector_info.get('上涨家数', 0))
        down_count = int(sector_info.get('下跌家数', 0))
        total_count = up_count + down_count
        up_ratio = up_count / total_count * 100 if total_count > 0 else 0
        
        score = 0
        score_detail = {}
        
        if change_pct >= 3:
            score += 30
            score_detail['change'] = f"大涨{change_pct:.1f}%"
        elif change_pct >= 1:
            score += 22
            score_detail['change'] = f"上涨{change_pct:.1f}%"
        elif change_pct >= 0:
            score += 15
            score_detail['change'] = f"微涨{change_pct:.1f}%"
        elif change_pct >= -1:
            score += 8
            score_detail['change'] = f"小跌{change_pct:.1f}%"
        
        if up_ratio >= 80:
            score += 30
            score_detail['up_ratio'] = f"强势({up_ratio:.0f}%上涨)"
        elif up_ratio >= 60:
            score += 22
            score_detail['up_ratio'] = f"偏强({up_ratio:.0f}%上涨)"
        elif up_ratio >= 40:
            score += 15
            score_detail['up_ratio'] = f"震荡({up_ratio:.0f}%上涨)"
        elif up_ratio >= 20:
            score += 8
            score_detail['up_ratio'] = f"偏弱({up_ratio:.0f}%上涨)"
        
        if change_pct >= 2 and up_ratio >= 50:
            score += 20
            score_detail['strength'] = "板块强势"
        elif change_pct >= 1 or up_ratio >= 60:
            score += 15
            score_detail['strength'] = "板块偏强"
        
        leader_stock = sector_info.get('领涨股票', '')
        try:
            leader_change = float(str(sector_info.get('领涨股票-涨跌幅', '0')).replace('%', ''))
            if leader_change >= 5:
                score += 10
            elif leader_change >= 3:
                score += 7
            elif leader_change >= 0:
                score += 3
        except:
            pass
        
        if score >= 80:
            score += 10
        elif score >= 60:
            score += 7
        elif score >= 40:
            score += 4
        
        score = min(100, score)
        
        if score >= 75:
            state = "强势上涨"
            action = "重点关注"
            color = "red"
        elif score >= 55:
            state = "趋势向上"
            action = "可以参与"
            color = "orange"
        elif score >= 40:
            state = "震荡整理"
            action = "观望等待"
            color = "yellow"
        elif score >= 25:
            state = "趋势偏弱"
            action = "谨慎参与"
            color = "gray"
        else:
            state = "下跌趋势"
            action = "回避"
            color = "green"
        
        return {
            'sector_name': sector_name,
            'sector_code': sector_info.get('板块代码', ''),
            'close': 0,
            'change_pct': change_pct,
            'return_5d': change_pct,
            'return_10d': 0,
            'return_20d': 0,
            'trend_direction': 1 if change_pct > 0 and up_ratio > 40 else -1,
            'trend_event': '',
            'supertrend': 0,
            'score': score,
            'score_detail': score_detail,
            'state': state,
            'action': action,
            'color': color,
            'ma_bullish': up_ratio > 50,
            'vol_ratio': 1.0,
            'price_position': up_ratio / 100,
            'up_count': up_count,
            'down_count': down_count,
            'total_stocks': total_count,
            'up_ratio': up_ratio,
            'leader_stock': sector_info.get('领涨股票', ''),
            'leader_change': str(sector_info.get('领涨股票-涨跌幅', '0')).replace('%', ''),
            'analyze_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
    except Exception as e:
        return None


def analyze_sector_from_akshare(df: pd.DataFrame) -> List[Dict]:
    """
    分析板块数据（基于东方财富实时数据）
    
    Args:
        df: 东方财富板块数据
    
    Returns:
        List[Dict]: 板块分析结果列表
    """
    if df is None or len(df) == 0:
        return []
    
    results = []
    
    for _, row in df.iterrows():
        try:
            change_pct = float(str(row.get('涨跌幅', '0')).replace('%', ''))
            up_count = int(row.get('上涨家数', 0))
            down_count = int(row.get('下跌家数', 0))
            total_count = up_count + down_count
            up_ratio = up_count / total_count * 100 if total_count > 0 else 0
            
            sector_name = row.get('板块名称', '')
            sector_code = row.get('板块代码', '')
            leader_stock = row.get('领涨股票', '')
            leader_change = str(row.get('领涨股票-涨跌幅', '0')).replace('%', '')
            
            score = 0
            score_detail = {}
            
            # 1. 涨跌幅评分 (30分)
            if change_pct >= 3:
                score += 30
                score_detail['change'] = f"大涨{change_pct:.1f}%"
            elif change_pct >= 1:
                score += 22
                score_detail['change'] = f"上涨{change_pct:.1f}%"
            elif change_pct >= 0:
                score += 15
                score_detail['change'] = f"微涨{change_pct:.1f}%"
            elif change_pct >= -1:
                score += 8
                score_detail['change'] = f"小跌{change_pct:.1f}%"
            else:
                score_detail['change'] = f"大跌{change_pct:.1f}%"
            
            # 2. 上涨家数比例 (30分)
            if up_ratio >= 80:
                score += 30
                score_detail['up_ratio'] = f"强势({up_ratio:.0f}%上涨)"
            elif up_ratio >= 60:
                score += 22
                score_detail['up_ratio'] = f"偏强({up_ratio:.0f}%上涨)"
            elif up_ratio >= 40:
                score += 15
                score_detail['up_ratio'] = f"震荡({up_ratio:.0f}%上涨)"
            elif up_ratio >= 20:
                score += 8
                score_detail['up_ratio'] = f"偏弱({up_ratio:.0f}%上涨)"
            else:
                score_detail['up_ratio'] = f"弱势({up_ratio:.0f}%上涨)"
            
            # 3. 绝对强度 (20分)
            if change_pct >= 2 and up_ratio >= 50:
                score += 20
                score_detail['strength'] = "板块强势"
            elif change_pct >= 1 or up_ratio >= 60:
                score += 15
                score_detail['strength'] = "板块偏强"
            elif change_pct >= 0 or up_ratio >= 40:
                score += 8
                score_detail['strength'] = "板块震荡"
            else:
                score_detail['strength'] = "板块偏弱"
            
            # 4. 领涨股表现 (10分)
            try:
                leader_change_float = float(leader_change)
                if leader_change_float >= 5:
                    score += 10
                    score_detail['leader'] = f"{leader_stock}+{leader_change_float:.1f}%"
                elif leader_change_float >= 3:
                    score += 7
                    score_detail['leader'] = f"{leader_stock}+{leader_change_float:.1f}%"
                elif leader_change_float >= 0:
                    score += 3
                    score_detail['leader'] = f"{leader_stock}+{leader_change_float:.1f}%"
            except:
                score_detail['leader'] = leader_stock
            
            # 5. 综合评分 (10分)
            if score >= 80:
                score += 10
            elif score >= 60:
                score += 7
            elif score >= 40:
                score += 4
            
            score = min(100, score)
            
            # 状态判断
            if score >= 75:
                state = "强势上涨"
                action = "重点关注"
                color = "red"
            elif score >= 55:
                state = "趋势向上"
                action = "可以参与"
                color = "orange"
            elif score >= 40:
                state = "震荡整理"
                action = "观望等待"
                color = "yellow"
            elif score >= 25:
                state = "趋势偏弱"
                action = "谨慎参与"
                color = "gray"
            else:
                state = "下跌趋势"
                action = "回避"
                color = "green"
            
            results.append({
                'sector_name': sector_name,
                'sector_code': sector_code,
                'close': 0,
                'change_pct': change_pct,
                'return_5d': change_pct,
                'return_10d': 0,
                'return_20d': 0,
                'trend_direction': 1 if change_pct > 0 and up_ratio > 40 else -1,
                'trend_event': '',
                'supertrend': 0,
                'score': score,
                'score_detail': score_detail,
                'state': state,
                'action': action,
                'color': color,
                'ma_bullish': up_ratio > 50,
                'vol_ratio': 1.0,
                'price_position': up_ratio / 100,
                'up_count': up_count,
                'down_count': down_count,
                'total_stocks': total_count,
                'up_ratio': up_ratio,
                'leader_stock': leader_stock,
                'leader_change': leader_change,
                'analyze_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
        except Exception as e:
            print(f"分析板块数据失败: {e}")
            continue
    
    return sorted(results, key=lambda x: x['score'], reverse=True)


def generate_sector_report(sector_results: List[Dict]) -> Dict:
    """生成板块分析报告"""
    sorted_results = sorted(sector_results, key=lambda x: x['score'], reverse=True)
    
    strong = [s for s in sorted_results if s['score'] >= 70]
    uptrend = [s for s in sorted_results if 50 <= s['score'] < 70]
    neutral = [s for s in sorted_results if 35 <= s['score'] < 50]
    weak = [s for s in sorted_results if s['score'] < 35]
    
    return {
        'generate_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_sectors': len(sector_results),
        'strong_sectors': strong,
        'uptrend_sectors': uptrend,
        'neutral_sectors': neutral,
        'weak_sectors': weak,
        'all_sectors': sorted_results,
        'summary': {
            'strong_count': len(strong),
            'uptrend_count': len(uptrend),
            'neutral_count': len(neutral),
            'weak_count': len(weak),
            'avg_score': np.mean([s['score'] for s in sector_results]) if sector_results else 0
        }
    }


SHENWAN_SECTORS = {}
ST_BLACKLIST = []
SECTOR_CONFIG = {}

SECTOR_CACHE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'cache', 'sector_stocks.json')


def save_sector_config_to_cache(sector_config: Dict) -> bool:
    """
    保存板块配置到本地缓存文件
    
    Args:
        sector_config: 板块配置字典
    
    Returns:
        bool: 是否保存成功
    """
    try:
        os.makedirs(os.path.dirname(SECTOR_CACHE_FILE), exist_ok=True)
        with open(SECTOR_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(sector_config, f, ensure_ascii=False, indent=2)
        print(f"板块配置已缓存到: {SECTOR_CACHE_FILE}")
        return True
    except Exception as e:
        print(f"保存板块配置失败: {e}")
        return False


def load_sector_config_from_cache() -> Dict:
    """
    从本地缓存加载板块配置
    
    Returns:
        Dict: 板块配置字典，如果缓存不存在或无效则返回空字典
    """
    if not os.path.exists(SECTOR_CACHE_FILE):
        print("本地板块缓存文件不存在")
        return {}
    
    try:
        with open(SECTOR_CACHE_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        if config and len(config) > 0:
            file_time = os.path.getmtime(SECTOR_CACHE_FILE)
            file_date = datetime.fromtimestamp(file_time).strftime('%Y-%m-%d')
            today = datetime.now().strftime('%Y-%m-%d')
            
            print(f"从本地缓存加载板块配置: {len(config)}个板块")
            print(f"缓存日期: {file_date}, 当前日期: {today}")
            
            if file_date == today:
                print("缓存已是今日数据")
                return config
            else:
                print("缓存已过期，需要更新")
                return {}
    except Exception as e:
        print(f"加载本地缓存失败: {e}")
        return {}


def load_sector_config(use_cache: bool = True, force_update: bool = False) -> Dict:
    """
    加载板块配置（优先从本地缓存读取）
    
    Args:
        use_cache: 是否使用本地缓存
        force_update: 是否强制更新缓存
    
    Returns:
        Dict: 板块配置字典 {板块名: {stocks: [...]}}
    """
    if use_cache and not force_update:
        cached_config = load_sector_config_from_cache()
        if cached_config:
            return cached_config
    
    sector_config = {}
    
    try:
        print("正在从东方财富获取板块成分股数据...")
        df = ak.stock_board_industry_name_em()
        if df is not None and len(df) > 0:
            for idx, row in df.iterrows():
                sector_name = row.get('板块名称', '')
                if sector_name:
                    stocks = get_sector_stocks_from_akshare(sector_name)
                    if stocks:
                        sector_config[sector_name] = {
                            'stocks': stocks,
                            'description': row.get('行业名称', '')
                        }
                        print(f"  {sector_name}: {len(stocks)}只股票")
                    time.sleep(0.2)
        
        if sector_config:
            save_sector_config_to_cache(sector_config)
    except Exception as e:
        print(f"加载板块配置失败: {e}")
        cached_config = load_sector_config_from_cache()
        if cached_config:
            return cached_config
    
    return sector_config


def update_sector_config() -> Dict:
    """强制更新板块配置"""
    return load_sector_config(use_cache=False, force_update=True)


def init_sector_config(use_cache: bool = True, force_update: bool = False):
    """
    初始化板块配置
    
    Args:
        use_cache: 是否使用本地缓存
        force_update: 是否强制更新缓存
    """
    global SECTOR_CONFIG
    SECTOR_CONFIG = load_sector_config(use_cache=use_cache, force_update=force_update)
    return SECTOR_CONFIG


def get_sector_stocks_from_akshare(sector_name: str) -> List[Dict]:
    """
    获取板块成分股（使用东方财富AKShare）
    
    Args:
        sector_name: 板块名称，如 "银行"、"半导体"
    
    Returns:
        List[Dict]: 成分股列表 [{symbol, name, weight}, ...]
    """
    try:
        df = ak.stock_board_industry_cons_em(symbol=sector_name)
        if df is not None and len(df) > 0:
            stocks = []
            for _, row in df.iterrows():
                code = str(row.get('代码', ''))
                if code.startswith('6'):
                    symbol = f"SHSE.{code}"
                else:
                    symbol = f"SZSE.{code}"
                stocks.append({
                    'symbol': symbol,
                    'name': row.get('名称', ''),
                    'weight': 1.0
                })
            return stocks
    except Exception as e:
        print(f"获取板块 {sector_name} 成分股失败: {e}")
    return []


def calculate_daily_trend_score(df: pd.DataFrame) -> Dict:
    """
    计算日线短线趋势评分（基于日K线）
    
    Args:
        df: 日K线数据
    
    Returns:
        Dict: 趋势评分结果 {daily_score, daily_trend, daily_signal}
    """
    if df is None or len(df) < 20:
        return {'daily_score': 0, 'daily_trend': 'unknown', 'daily_signal': '观望'}
    
    df = df.copy()
    close = df['close'].astype(float)
    high = df['high'].astype(float)
    low = df['low'].astype(float)
    volume = df['volume'].astype(float)
    
    current_close = close.iloc[-1]
    current_volume = volume.iloc[-1]
    
    daily_score = 0
    daily_detail = []
    
    return_5d = (current_close - close.iloc[-5]) / close.iloc[-5] * 100 if len(close) >= 5 else 0
    return_10d = (current_close - close.iloc[-10]) / close.iloc[-10] * 100 if len(close) >= 10 else 0
    
    ma5 = close.rolling(5).mean()
    ma10 = close.rolling(10).mean()
    ma20 = close.rolling(20).mean()
    
    vol_ma5 = volume.rolling(5).mean()
    vol_ratio = current_volume / vol_ma5.iloc[-1] if vol_ma5.iloc[-1] > 0 else 1
    
    ma_bullish = ma5.iloc[-1] > ma10.iloc[-1] > ma20.iloc[-1]
    ma_bearish = ma5.iloc[-1] < ma10.iloc[-1] < ma20.iloc[-1]
    
    if return_5d >= 8:
        daily_score += 25
        daily_detail.append(f"5日涨幅{return_5d:.1f}%")
    elif return_5d >= 3:
        daily_score += 18
        daily_detail.append(f"5日涨幅{return_5d:.1f}%")
    elif return_5d >= 0:
        daily_score += 10
        daily_detail.append(f"5日微涨{return_5d:.1f}%")
    elif return_5d >= -5:
        daily_score += 5
        daily_detail.append(f"5日小跌{return_5d:.1f}%")
    
    if ma_bullish:
        spread = (ma5.iloc[-1] - ma20.iloc[-1]) / ma20.iloc[-1] * 100
        if spread > 5:
            daily_score += 25
            daily_detail.append("日线多头发散")
        else:
            daily_score += 20
            daily_detail.append("日线多头排列")
    elif ma_bearish:
        daily_detail.append("日线空头排列")
    else:
        daily_score += 10
        daily_detail.append("日线均线缠绕")
    
    if vol_ratio >= 2.0:
        daily_score += 20
        daily_detail.append(f"日线放量{vol_ratio:.1f}倍")
    elif vol_ratio >= 1.5:
        daily_score += 15
        daily_detail.append(f"日线放量{vol_ratio:.1f}倍")
    elif vol_ratio >= 1.2:
        daily_score += 10
        daily_detail.append(f"日线温和放量{vol_ratio:.1f}倍")
    
    if current_close > close.iloc[-5] and current_close > close.iloc[-10]:
        daily_score += 15
        daily_detail.append("短期均线向上")
    
    if current_close >= high.iloc[-20]:
        daily_score += 15
        daily_detail.append("20日新高")
    
    daily_score = min(100, daily_score)
    
    if ma_bullish and return_5d > 0:
        daily_trend = "短线强势"
        daily_signal = "买入"
    elif ma_bearish or return_5d < -5:
        daily_trend = "短线走弱"
        daily_signal = "观望"
    elif return_5d > 3:
        daily_trend = "短线上涨"
        daily_signal = "关注"
    else:
        daily_trend = "震荡整理"
        daily_signal = "观望"
    
    return {
        'daily_score': daily_score,
        'daily_trend': daily_trend,
        'daily_signal': daily_signal,
        'daily_detail': daily_detail,
        'return_5d': return_5d,
        'return_10d': return_10d,
        'vol_ratio': vol_ratio,
        'ma_bullish': ma_bullish
    }


def calculate_weekly_trend_score(df: pd.DataFrame) -> Dict:
    """
    计算周线长线趋势评分（基于周K线）
    
    Args:
        df: 日K线数据（会自动转换为周K线）
    
    Returns:
        Dict: 趋势评分结果 {weekly_score, weekly_trend, weekly_signal}
    """
    if df is None or len(df) < 50:
        return {'weekly_score': 0, 'weekly_trend': 'unknown', 'weekly_signal': '观望'}
    
    weekly_df = convert_to_weekly(df)
    
    if weekly_df is None or len(weekly_df) < 10:
        return {'weekly_score': 0, 'weekly_trend': 'unknown', 'weekly_signal': '观望'}
    
    close = weekly_df['收盘'].astype(float)
    high = weekly_df['最高'].astype(float)
    low = weekly_df['最低'].astype(float)
    volume = weekly_df['成交量'].astype(float)
    
    current_close = close.iloc[-1]
    current_volume = volume.iloc[-1]
    
    weekly_score = 0
    weekly_detail = []
    
    return_5w = (current_close - close.iloc[-5]) / close.iloc[-5] * 100 if len(close) >= 5 else 0
    return_10w = (current_close - close.iloc[-10]) / close.iloc[-10] * 100 if len(close) >= 10 else 0
    
    ma5_w = close.rolling(5).mean()
    ma10_w = close.rolling(10).mean()
    ma20_w = close.rolling(20).mean()
    
    vol_ma10 = volume.rolling(10).mean()
    vol_ratio = current_volume / vol_ma10.iloc[-1] if vol_ma10.iloc[-1] > 0 else 1
    
    ma_bullish = ma5_w.iloc[-1] > ma10_w.iloc[-1] > ma20_w.iloc[-1]
    ma_bearish = ma5_w.iloc[-1] < ma10_w.iloc[-1] < ma20_w.iloc[-1]
    
    if return_10w >= 20:
        weekly_score += 30
        weekly_detail.append(f"10周大涨{return_10w:.1f}%")
    elif return_10w >= 10:
        weekly_score += 24
        weekly_detail.append(f"10周上涨{return_10w:.1f}%")
    elif return_10w >= 3:
        weekly_score += 18
        weekly_detail.append(f"10周上涨{return_10w:.1f}%")
    elif return_10w >= 0:
        weekly_score += 10
        weekly_detail.append(f"10周微涨{return_10w:.1f}%")
    elif return_10w >= -8:
        weekly_score += 5
        weekly_detail.append(f"10周小跌{return_10w:.1f}%")
    
    if ma_bullish:
        spread = (ma5_w.iloc[-1] - ma20_w.iloc[-1]) / ma20_w.iloc[-1] * 100
        if spread > 10:
            weekly_score += 30
            weekly_detail.append("周线多头发散")
        else:
            weekly_score += 25
            weekly_detail.append("周线多头排列")
    elif ma_bearish:
        weekly_detail.append("周线空头排列")
    else:
        weekly_score += 12
        weekly_detail.append("周线均线缠绕")
    
    if vol_ratio >= 1.5:
        weekly_score += 20
        weekly_detail.append(f"周线放量{vol_ratio:.1f}倍")
    elif vol_ratio >= 1.2:
        weekly_score += 15
        weekly_detail.append(f"周线温和放量{vol_ratio:.1f}倍")
    elif vol_ratio >= 1.0:
        weekly_score += 8
        weekly_detail.append("周线量能正常")
    
    if return_5w >= 5 and return_10w >= 10:
        weekly_score += 20
        weekly_detail.append("中期趋势强劲")
    elif return_5w >= 0 and return_10w >= 5:
        weekly_score += 10
        weekly_detail.append("中期趋势向好")
    
    weekly_score = min(100, weekly_score)
    
    if ma_bullish and return_10w > 10:
        weekly_trend = "长线强势"
        weekly_signal = "买入"
    elif ma_bearish or return_10w < -10:
        weekly_trend = "长线走弱"
        weekly_signal = "观望"
    elif return_10w > 5:
        weekly_trend = "长线上涨"
        weekly_signal = "关注"
    else:
        weekly_trend = "震荡整理"
        weekly_signal = "观望"
    
    return {
        'weekly_score': weekly_score,
        'weekly_trend': weekly_trend,
        'weekly_signal': weekly_signal,
        'weekly_detail': weekly_detail,
        'return_5w': return_5w,
        'return_10w': return_10w,
        'vol_ratio': vol_ratio,
        'ma_bullish': ma_bullish
    }


def analyze_stock_with_trend(df: pd.DataFrame, symbol: str, name: str = '', sector: str = '') -> Dict:
    """
    综合分析股票（含日线/周线趋势评分）
    
    Args:
        df: 股票K线数据
        symbol: 股票代码
        name: 股票名称
        sector: 所属板块
    
    Returns:
        Dict: 分析结果（含日线和周线趋势评分）
    """
    if df is None or len(df) < 30:
        return None
    
    daily_trend = calculate_daily_trend_score(df)
    weekly_trend = calculate_weekly_trend_score(df)
    
    close = df['close'].astype(float)
    current_close = close.iloc[-1]
    change_pct = (current_close - close.iloc[-2]) / close.iloc[-2] * 100 if len(df) > 1 else 0
    
    total_score = (daily_trend['daily_score'] * 0.4 + weekly_trend['weekly_score'] * 0.6)
    
    if daily_trend['daily_signal'] == '买入' and weekly_trend['weekly_signal'] == '买入':
        action = "重点买入"
        state = "强势上涨"
    elif daily_trend['daily_signal'] == '买入':
        action = "短线关注"
        state = "短线强势"
    elif weekly_trend['weekly_signal'] == '买入':
        action = "中线关注"
        state = "趋势向好"
    else:
        action = "观望"
        state = "震荡整理"
    
    return {
        'symbol': symbol,
        'name': name,
        'sector': sector,
        'close': current_close,
        'change_pct': change_pct,
        'daily_trend': daily_trend,
        'weekly_trend': weekly_trend,
        'total_score': total_score,
        'state': state,
        'action': action
    }


def get_strong_sectors(sector_results: List[Dict], min_score: int = 50) -> List[Dict]:
    """获取强势板块"""
    strong = [s for s in sector_results if s['score'] >= min_score]
    return sorted(strong, key=lambda x: x['score'], reverse=True)


def get_sector_stocks(sector_name: str) -> List[Dict]:
    """获取板块内股票"""
    if not SECTOR_CONFIG:
        init_sector_config()
    return SECTOR_CONFIG.get(sector_name, {}).get('stocks', [])
