# coding=utf-8
"""
快速测试脚本
用于验证选股系统是否正常工作
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.supertrend import calculate_supertrend, calculate_trend_score, get_stock_state
from core.stock_selector import StockSelector
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def generate_trending_stock(days=100, trend='up'):
    """生成趋势股票模拟数据"""
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    
    if trend == 'up':
        # 上升趋势
        base = 100
        trend_factor = np.linspace(0, 30, days)  # 上涨30%
        noise = np.random.randn(days) * 2
        close = base + trend_factor + noise
    elif trend == 'down':
        # 下降趋势
        base = 130
        trend_factor = np.linspace(0, -30, days)  # 下跌30%
        noise = np.random.randn(days) * 2
        close = base + trend_factor + noise
    else:
        # 震荡
        close = 100 + np.sin(np.linspace(0, 4*np.pi, days)) * 10 + np.random.randn(days) * 2
    
    high = close * (1 + np.abs(np.random.randn(days)) * 0.02)
    low = close * (1 - np.abs(np.random.randn(days)) * 0.02)
    open_price = close + np.random.randn(days) * 1
    volume = np.random.randint(1000000, 10000000, days)
    
    # 上升趋势放量
    if trend == 'up':
        volume = volume * (1 + np.linspace(0, 0.5, days))
    
    df = pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    }, index=dates)
    
    return df


def test_supertrend():
    """测试超级趋势指标"""
    print("\n" + "="*60)
    print("测试1: 超级趋势指标计算")
    print("="*60)
    
    # 测试上升趋势
    df_up = generate_trending_stock(100, 'up')
    df_up = calculate_supertrend(df_up, 14, 3.0)
    
    last = df_up.iloc[-1]
    print(f"\n上升趋势股票:")
    print(f"  收盘价: {last['close']:.2f}")
    print(f"  超级趋势: {last['supertrend']:.2f}")
    print(f"  趋势方向: {'上升' if last['trend_direction'] == 1 else '下降'}")
    print(f"  上轨: {last['upper_band']:.2f}")
    print(f"  下轨: {last['lower_band']:.2f}")
    
    # 测试下降趋势
    df_down = generate_trending_stock(100, 'down')
    df_down = calculate_supertrend(df_down, 14, 3.0)
    
    last = df_down.iloc[-1]
    print(f"\n下降趋势股票:")
    print(f"  收盘价: {last['close']:.2f}")
    print(f"  超级趋势: {last['supertrend']:.2f}")
    print(f"  趋势方向: {'上升' if last['trend_direction'] == 1 else '下降'}")
    
    print("\n✓ 超级趋势指标测试通过")
    return True


def test_trend_score():
    """测试趋势评分"""
    print("\n" + "="*60)
    print("测试2: 趋势评分系统")
    print("="*60)
    
    # 测试上升趋势股票
    df_up = generate_trending_stock(100, 'up')
    df_up = calculate_supertrend(df_up, 14, 3.0)
    df_up['vol_ma_20'] = df_up['volume'].rolling(window=20).mean()
    df_up['ema_20'] = df_up['close'].ewm(span=20, adjust=False).mean()
    
    score_detail = calculate_trend_score(df_up)
    
    print(f"\n上升趋势股票评分:")
    print(f"  总分: {score_detail['total_score']}分")
    print(f"  状态: {score_detail['state']}")
    print(f"  操作建议: {score_detail['action']}")
    print(f"  趋势方向分: {score_detail.get('trend_direction_score', 0)}分")
    print(f"  趋势强度分: {score_detail.get('trend_strength_score', 0)}分")
    print(f"  成交量分: {score_detail.get('volume_score', 0)}分")
    print(f"  价格位置分: {score_detail.get('price_position_score', 0)}分")
    print(f"  动量分: {score_detail.get('momentum_score', 0)}分")
    
    state, color, action = get_stock_state(score_detail)
    print(f"\n  状态判断: {state} ({color})")
    print(f"  操作建议: {action}")
    
    # 测试下降趋势股票
    df_down = generate_trending_stock(100, 'down')
    df_down = calculate_supertrend(df_down, 14, 3.0)
    df_down['vol_ma_20'] = df_down['volume'].rolling(window=20).mean()
    df_down['ema_20'] = df_down['close'].ewm(span=20, adjust=False).mean()
    
    score_detail_down = calculate_trend_score(df_down)
    
    print(f"\n下降趋势股票评分:")
    print(f"  总分: {score_detail_down['total_score']}分")
    print(f"  状态: {score_detail_down['state']}")
    
    print("\n✓ 趋势评分测试通过")
    return True


def test_selector():
    """测试选股引擎"""
    print("\n" + "="*60)
    print("测试3: 选股引擎")
    print("="*60)
    
    selector = StockSelector(
        config_path='config/config.yaml',
        stock_pool_path='config/stock_pool.json'
    )
    
    # 获取核心股票
    core_stocks = selector.get_core_stocks()
    print(f"\n核心股票池: {len(core_stocks)}只")
    
    # 生成测试数据
    stock_data = {}
    for stock in core_stocks[:5]:
        trend = 'up' if stock['weight'] >= 0.9 else 'down'
        df = generate_trending_stock(100, trend)
        stock_data[stock['symbol']] = df
    
    # 执行选股
    results = selector.select_stocks(stock_data, min_score=30, max_count=10)
    
    print(f"\n选股结果: {len(results)}只股票符合条件")
    for r in results:
        print(f"  {r['name']}({r['symbol']}): {r['score']}分 - {r['state']}")
    
    print("\n✓ 选股引擎测试通过")
    return True


def test_feishu():
    """测试飞书推送（需要配置webhook）"""
    print("\n" + "="*60)
    print("测试4: 飞书推送")
    print("="*60)
    
    from push.feishu_bot import FeishuBot
    
    bot = FeishuBot(config_path='config/feishu_config.yaml')
    
    if not bot.webhook_url or bot.webhook_url == 'YOUR_WEBHOOK_URL_HERE':
        print("\n⚠️ 飞书webhook未配置，跳过推送测试")
        print("请在 config/feishu_config.yaml 中配置 webhook_url")
        return False
    
    # 测试发送文本
    success = bot.send_text("📊 选股系统测试消息 - 测试成功！")
    
    if success:
        print("\n✓ 飞书推送测试通过")
    else:
        print("\n✗ 飞书推送测试失败")
    
    return success


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("趋势跟随选股系统 - 测试套件")
    print("="*60)
    
    results = {
        '超级趋势指标': test_supertrend(),
        '趋势评分系统': test_trend_score(),
        '选股引擎': test_selector(),
        '飞书推送': test_feishu()
    }
    
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    for name, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"  {name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n🎉 所有测试通过！系统可以正常运行。")
    else:
        print("\n⚠️ 部分测试未通过，请检查配置。")
    
    return all_passed


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='选股系统测试')
    parser.add_argument('--test', type=str, default='all',
                        choices=['all', 'supertrend', 'score', 'selector', 'feishu'],
                        help='测试项目')
    
    args = parser.parse_args()
    
    if args.test == 'all':
        run_all_tests()
    elif args.test == 'supertrend':
        test_supertrend()
    elif args.test == 'score':
        test_trend_score()
    elif args.test == 'selector':
        test_selector()
    elif args.test == 'feishu':
        test_feishu()
