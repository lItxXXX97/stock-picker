# coding=utf-8
"""
核心模块
"""
from .supertrend import (
    calculate_supertrend,
    calculate_trend_score,
    get_stock_state,
    check_breakout
)
from .sector_analyzer import (
    get_sector_data,
    get_sector_historical,
    analyze_sector_with_history,
    analyze_sector_from_akshare,
    generate_sector_report,
    SHENWAN_SECTORS,
    SECTOR_CONFIG,
    ST_BLACKLIST,
    calculate_daily_trend_score,
    calculate_weekly_trend_score,
    analyze_stock_with_trend,
    init_sector_config,
    get_sector_stocks,
    load_sector_config,
    update_sector_config,
    load_sector_config_from_cache,
    save_sector_config_to_cache
)
from .stock_selector import StockSelector
from .market_analyzer import analyze_market_state
from .multi_factor import (
    calculate_multi_factor_score,
    calculate_momentum_factor,
    calculate_volume_factor,
    calculate_volatility_factor,
    calculate_strength_factor,
    filter_stocks_by_factors,
    calculate_consolidation_breakout_factor,
    filter_consolidation_breakout_stocks
)
from .position_manager import PositionManager

__all__ = [
    'calculate_supertrend',
    'calculate_trend_score', 
    'get_stock_state',
    'check_breakout',
    'get_sector_data',
    'get_sector_historical',
    'analyze_sector_with_history',
    'analyze_sector_from_akshare',
    'generate_sector_report',
    'SHENWAN_SECTORS',
    'SECTOR_CONFIG',
    'ST_BLACKLIST',
    'calculate_daily_trend_score',
    'calculate_weekly_trend_score',
    'analyze_stock_with_trend',
    'init_sector_config',
    'get_sector_stocks',
    'load_sector_config',
    'update_sector_config',
    'load_sector_config_from_cache',
    'save_sector_config_to_cache',
    'StockSelector',
    'analyze_market_state',
    'calculate_multi_factor_score',
    'calculate_momentum_factor',
    'calculate_volume_factor',
    'calculate_volatility_factor',
    'calculate_strength_factor',
    'filter_stocks_by_factors',
    'PositionManager'
]
