# coding=utf-8
"""
选股引擎模块（整合板块分析）
核心功能：先分析板块趋势，再从强势板块中选股
"""
import json
import yaml
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional

from .supertrend import (
    calculate_supertrend, 
    calculate_trend_score, 
    get_stock_state,
    check_breakout,
    calculate_bollinger_bands,
    calculate_donchian_channel,
    calculate_adx,
    calculate_macd,
    calculate_consolidation
)
from .sector_analyzer import (
    SHENWAN_SECTORS,
    SECTOR_CONFIG,
    generate_sector_report,
    get_strong_sectors,
    get_sector_stocks
)


class StockSelector:
    """选股引擎（自上而下：先选板块，再选个股）"""
    
    def __init__(self, config_path=None, stock_pool_path=None):
        """初始化选股引擎"""
        self.config = self._load_config(config_path)
        self.supertrend_config = self.config.get('supertrend', {})
        self.signal_config = self.config.get('signal', {})
        self.trend_score_config = self.config.get('trend_score', {})
        self.sector_config = SECTOR_CONFIG
        
    def _load_config(self, config_path):
        """加载配置文件"""
        if config_path is None:
            config_path = '../config/config.yaml'
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return self._default_config()
    
    def _default_config(self):
        """默认配置"""
        return {
            'supertrend': {'atr_period': 14, 'multiplier': 3.0},
            'signal': {
                'buy_threshold': 70,
                'sell_threshold': 40,
                'volume_ratio_min': 1.2,
                'max_price_deviation': 0.08
            },
            'trend_score': {
                'weights': {
                    'trend_direction': 30,
                    'trend_strength': 25,
                    'volume_confirm': 20,
                    'price_position': 15,
                    'momentum': 10
                }
            }
        }
    
    def get_all_sectors(self) -> List[str]:
        """获取所有板块名称"""
        return list(self.sector_config.keys())
    
    def get_sector_stocks(self, sector_name: str) -> List[Dict]:
        """获取板块内股票"""
        return get_sector_stocks(sector_name)
    
    def analyze_all_sectors(self, sector_data_dict: Dict) -> List[Dict]:
        """
        分析所有板块（适配新的统计数据结构）
        
        Args:
            sector_data_dict: 板块数据字典 {sector_name: 统计数据}
        
        Returns:
            List[Dict]: 板块分析结果列表
        """
        results = []
        
        for sector_name, sector_data in sector_data_dict.items():
            if sector_data is None:
                continue
            
            result = analyze_sector(sector_data, sector_name)
            if result:
                results.append(result)
        
        return sorted(results, key=lambda x: x['score'], reverse=True)
    
    def select_strong_sectors(self, sector_results: List[Dict], min_score: int = 50) -> List[Dict]:
        """
        筛选强势板块
        
        Args:
            sector_results: 板块分析结果
            min_score: 最低评分
        
        Returns:
            List[Dict]: 强势板块列表
        """
        return get_strong_sectors(sector_results, min_score)
    
    def analyze_stock(self, df: pd.DataFrame, symbol: str, name: str = '', 
                      sector: str = '', weight: float = 1.0) -> Optional[Dict]:
        """
        分析单只股票（增强版：包含BOLL+唐奇安共振检测）
        
        Args:
            df: 股票历史数据
            symbol: 股票代码
            name: 股票名称
            sector: 所属板块
            weight: 权重
        
        Returns:
            Dict: 分析结果
        """
        if df is None or len(df) < 30:
            return None
        
        df = df.copy()
        
        atr_period = self.supertrend_config.get('atr_period', 14)
        multiplier = self.supertrend_config.get('multiplier', 3.0)
        df = calculate_supertrend(df, atr_period, multiplier)
        
        df = calculate_bollinger_bands(df, period=20, num_std=2)
        
        df = calculate_donchian_channel(df, period=20)
        
        df = calculate_adx(df, period=14)
        
        df = calculate_macd(df, fast_period=12, slow_period=26, signal_period=9)
        
        df['vol_ma_20'] = df['volume'].rolling(window=20).mean()
        df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()
        df['high_20d'] = df['high'].rolling(window=20).max()
        df['low_20d'] = df['low'].rolling(window=20).min()
        
        weights = self.trend_score_config.get('weights', None)
        score_detail = calculate_trend_score(df, weights)
        
        if score_detail is None:
            return None
        
        breakout_info = check_breakout(df, 20)
        
        state, color, action = get_stock_state(score_detail)
        
        last = df.iloc[-1]
        
        result = {
            'symbol': symbol,
            'name': name,
            'sector': sector,
            'weight': weight,
            'close': last['close'],
            'change_pct': (last['close'] - df.iloc[-2]['close']) / df.iloc[-2]['close'] * 100 if len(df) > 1 else 0,
            'volume': last['volume'],
            'vol_ma_20': last['vol_ma_20'],
            'vol_ratio': last['volume'] / last['vol_ma_20'] if last['vol_ma_20'] > 0 else 0,
            'supertrend': last['supertrend'],
            'trend_direction': last['trend_direction'],
            'upper_band': last['upper_band'],
            'lower_band': last['lower_band'],
            'atr': last['atr'],
            'bb_upper': last.get('bb_upper', 0),
            'bb_middle': last.get('bb_middle', 0),
            'bb_lower': last.get('bb_lower', 0),
            'donchian_upper': last.get('donchian_upper', 0),
            'donchian_lower': last.get('donchian_lower', 0),
            'adx': last.get('adx', 0),
            'plus_di': last.get('plus_di', 0),
            'minus_di': last.get('minus_di', 0),
            'macd': last.get('macd', 0),
            'macd_signal': last.get('macd_signal', 0),
            'state': state,
            'state_color': color,
            'action': action,
            'score': score_detail['total_score'],
            'score_detail': score_detail,
            'breakout': breakout_info,
            'analyze_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        change_pct = result.get('change_pct', 0)
        if change_pct <= -9.5:
            return None
        
        result['signal'] = self._generate_signal(result)
        
        return result
    
    def _generate_signal(self, analysis_result: Dict) -> Dict:
        """
        生成交易信号（增强版：BOLL+唐奇安共振）
        
        信号判定规则（根据资料优化）：
        1. BOLL+唐奇安共振突破
        2. 成交量确认 (1.5倍以上)
        3. ADX趋势强度确认 (>25)
        4. MACD金叉确认
        """
        signal = {'type': None, 'reason': [], 'confidence': 0}
        
        buy_threshold = self.signal_config.get('buy_threshold', 70)
        sell_threshold = self.signal_config.get('sell_threshold', 40)
        volume_ratio_min = self.signal_config.get('volume_ratio_min', 1.2)
        
        score = analysis_result['score']
        trend_direction = analysis_result['trend_direction']
        vol_ratio = analysis_result['vol_ratio']
        breakout = analysis_result.get('breakout', {})
        
        buy_reasons = []
        buy_confidence = 0
        score_detail = analysis_result.get('score_detail', {})
        
        if breakout.get('resonance_breakout'):
            buy_reasons.append("BOLL+唐奇安共振突破")
            buy_confidence += 35
        
        if score_detail.get('trend_event') == "趋势转多":
            buy_reasons.append("超级趋势转多")
            buy_confidence += 25
        
        if breakout.get('boll_breakout') and breakout.get('donchian_breakout'):
            buy_confidence += 20
        
        if score >= buy_threshold:
            buy_reasons.append(f"趋势评分{score}分")
            buy_confidence += 15
        
        if vol_ratio >= 1.5:
            buy_reasons.append(f"成交量放大{vol_ratio:.1f}倍")
            buy_confidence += 15
        elif vol_ratio >= volume_ratio_min:
            buy_reasons.append(f"成交量温和放大{vol_ratio:.1f}倍")
            buy_confidence += 8
        
        if breakout.get('adx_strong'):
            buy_reasons.append("ADX>25趋势强")
            buy_confidence += 15
        
        if breakout.get('macd_golden_cross'):
            buy_reasons.append("MACD金叉")
            buy_confidence += 15
        
        if breakout.get('is_breakout_up'):
            buy_reasons.append("突破20日高点")
            buy_confidence += 10
        
        consolidation_info = breakout.get('consolidation_info', {})
        if consolidation_info.get('is_consolidating'):
            buy_reasons.append(f"长期蓄势({consolidation_info.get('amplitude', 0):.0f}%振幅)")
            buy_confidence += 10
        
        if len(buy_reasons) >= 2 and buy_confidence >= 50:
            signal['type'] = 'BUY'
            signal['reason'] = buy_reasons
            signal['confidence'] = min(buy_confidence, 100)
        
        if len(buy_reasons) >= 1 and buy_confidence >= 35:
            if score >= 60 or trend_direction == 1:
                signal['type'] = 'BUY'
                signal['reason'] = buy_reasons
                signal['confidence'] = min(buy_confidence + 10, 100)
        
        sell_reasons = []
        sell_confidence = 0
        
        if score_detail.get('trend_event') == "趋势转空":
            sell_reasons.append("超级趋势转空")
            sell_confidence += 35
        
        if score < sell_threshold:
            sell_reasons.append(f"趋势评分仅{score}分")
            sell_confidence += 25
        
        if trend_direction == -1:
            sell_reasons.append("跌破超级趋势线")
            sell_confidence += 20
        
        if breakout.get('is_breakout_down'):
            sell_reasons.append("跌破20日低点")
            sell_confidence += 20
        
        if analysis_result.get('adx', 0) < 20 and trend_direction == 0:
            sell_reasons.append("ADX<20趋势不明")
            sell_confidence += 10
        
        if len(sell_reasons) >= 2 and sell_confidence >= 50:
            signal['type'] = 'SELL'
            signal['reason'] = sell_reasons
            signal['confidence'] = min(sell_confidence, 100)
        
        return signal
    
    def select_stocks_from_sectors(self, sector_results: List[Dict], 
                                    stock_data_dict: Dict[str, pd.DataFrame],
                                    min_sector_score: int = 50,
                                    min_stock_score: int = 50,
                                    max_stocks_per_sector: int = 3,
                                    max_total_stocks: int = 15) -> Dict:
        """
        从强势板块中选股（自上而下）
        
        Args:
            sector_results: 板块分析结果
            stock_data_dict: 股票数据字典
            min_sector_score: 板块最低评分
            min_stock_score: 股票最低评分
            max_stocks_per_sector: 每个板块最多选股数
            max_total_stocks: 总共最多选股数
        
        Returns:
            Dict: 选股结果
        """
        # 1. 筛选强势板块
        strong_sectors = self.select_strong_sectors(sector_results, min_sector_score)
        
        print(f"\n强势板块: {len(strong_sectors)}个")
        for s in strong_sectors:
            print(f"  {s['sector_name']}: {s['score']}分 - {s['state']}")
        
        # 2. 从强势板块中选股
        all_stock_results = []
        sector_stock_results = {}
        
        for sector in strong_sectors:
            sector_name = sector['sector_name']
            sector_score = sector['score']
            stocks = self.get_sector_stocks(sector_name)
            
            sector_stocks = []
            
            for stock_info in stocks:
                symbol = stock_info['symbol']
                
                if symbol not in stock_data_dict:
                    continue
                
                df = stock_data_dict[symbol]
                
                result = self.analyze_stock(
                    df,
                    symbol=symbol,
                    name=stock_info.get('name', ''),
                    sector=sector_name,
                    weight=stock_info.get('weight', 1.0)
                )
                
                if result and result['score'] >= min_stock_score:
                    stock_name = result.get('name', '')
                    if '*ST' in stock_name or 'ST' in stock_name:
                        continue
                    result['sector_score'] = sector_score
                    result['total_score'] = result['score'] + sector_score * 0.2
                    sector_stocks.append(result)
            
            # 按评分排序，取前N只
            sector_stocks.sort(key=lambda x: x['total_score'], reverse=True)
            sector_stocks = sector_stocks[:max_stocks_per_sector]
            
            sector_stock_results[sector_name] = {
                'sector_info': sector,
                'stocks': sector_stocks
            }
            
            all_stock_results.extend(sector_stocks)
        
        # 3. 综合排序
        all_stock_results.sort(key=lambda x: x['total_score'], reverse=True)
        all_stock_results = all_stock_results[:max_total_stocks]
        
        return {
            'strong_sectors': strong_sectors,
            'sector_stock_results': sector_stock_results,
            'selected_stocks': all_stock_results,
            'summary': {
                'total_sectors_analyzed': len(sector_results),
                'strong_sectors_count': len(strong_sectors),
                'total_stocks_selected': len(all_stock_results)
            }
        }
    
    def generate_full_report(self, sector_results: List[Dict], 
                             stock_selection: Dict) -> Dict:
        """
        生成完整报告（板块+个股）
        
        Args:
            sector_results: 板块分析结果
            stock_selection: 选股结果
        
        Returns:
            Dict: 完整报告
        """
        sector_report = generate_sector_report(sector_results)
        
        # 买入信号：去重，只保留评分最高的
        all_selected = stock_selection['selected_stocks']
        seen = {}
        for s in all_selected:
            key = s.get('symbol', '')
            if key and (key not in seen or s.get('score', 0) > seen[key].get('score', 0)):
                seen[key] = s
        
        unique_stocks = list(seen.values())
        
        buy_signals = [s for s in unique_stocks 
                       if s['signal']['type'] == 'BUY' and s.get('score', 0) >= 65]
        watch_signals = [s for s in unique_stocks 
                        if s.get('score', 0) >= 40 and s.get('score', 0) < 65]
        sell_signals = [s for s in unique_stocks 
                        if s['signal']['type'] == 'SELL']
        
        return {
            'generate_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'sector_analysis': sector_report,
            'stock_selection': stock_selection,
            'buy_signals': buy_signals,
            'watch_signals': watch_signals,
            'sell_signals': sell_signals,
            'summary': {
                'total_sectors': len(sector_results),
                'strong_sectors': len(stock_selection['strong_sectors']),
                'selected_stocks': len(unique_stocks),
                'buy_signals': len(buy_signals),
                'watch_signals': len(watch_signals),
                'sell_signals': len(sell_signals)
            }
        }
