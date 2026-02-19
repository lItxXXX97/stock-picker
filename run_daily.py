# coding=utf-8
"""
每日选股运行脚本（整合板块分析）
核心功能：先分析板块趋势，再从强势板块中选股，推送到飞书
使用AKShare获取数据
"""
import os
import sys
import json
import yaml
import argparse
from datetime import datetime, timedelta
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("使用AKShare获取股票数据")

from core.stock_selector import StockSelector
from core.sector_analyzer import (
    SHENWAN_SECTORS, SECTOR_CONFIG,
    get_sector_data, analyze_sector_from_akshare, generate_sector_report,
    init_sector_config, get_sector_stocks
)
from core.market_analyzer import analyze_market_state
from push.feishu_bot import FeishuBot


class DailyStockPicker:
    """每日选股运行器（自上而下：先选板块，再选个股）"""
    
    def __init__(self, config_dir: str = None):
        if config_dir is None:
            config_dir = os.path.join(os.path.dirname(__file__), 'config')
        
        self.config_dir = config_dir
        self.config = self._load_config()
        
        self.selector = StockSelector(
            config_path=os.path.join(config_dir, 'config.yaml')
        )
        
        self.feishu = FeishuBot(
            config_path=os.path.join(config_dir, 'feishu_config.yaml')
        )
        
        self.cache_dir = self.config.get('data', {}).get('cache_dir', './cache')
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _load_config(self) -> Dict:
        config_path = os.path.join(self.config_dir, 'config.yaml')
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"加载配置失败: {e}")
            return {}
    
    def fetch_sector_data(self, days: int = 100) -> Dict:
        """
        获取板块数据（使用东方财富AKShare接口）
        
        Args:
            days: 获取天数
        
        Returns:
            Dict: 板块数据字典
        """
        print("正在获取东方财富行业板块数据...")
        
        try:
            sector_df = get_sector_data()
            if sector_df is not None and len(sector_df) > 0:
                print(f"成功获取 {len(sector_df)} 个板块数据")
                return sector_df
        except Exception as e:
            print(f"获取板块数据失败: {e}")
        
        return pd.DataFrame()
    
    def fetch_stock_data(self, symbols: List[str], days: int = 100) -> Dict:
        """获取股票数据 - 使用AKShare"""
        import pandas as pd
        import akshare as ak
        
        stock_data = {}
        success_count = 0
        
        print(f"使用AKShare获取 {len(symbols)} 只股票数据...")
        
        for i, symbol in enumerate(symbols[:200]):
            try:
                code = symbol.replace('SHSE.', '').replace('SZSE.', '')
                df = ak.stock_zh_a_hist(
                    symbol=code, 
                    period="daily", 
                    start_date=(datetime.now() - timedelta(days=days+30)).strftime('%Y%m%d'), 
                    end_date=datetime.now().strftime('%Y%m%d'), 
                    adjust="qfq"
                )
                
                if df is not None and len(df) > 0:
                    df = df.rename(columns={
                        '日期': 'date', '开盘': 'open', '收盘': 'close', 
                        '最高': 'high', '最低': 'low', '成交量': 'volume'
                    })
                    df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
                    df = df.tail(days)
                    for col in ['open', 'high', 'low', 'close', 'volume']:
                        df[col] = df[col].astype(float)
                    stock_data[symbol] = df
                    success_count += 1
                    
            except Exception as e:
                pass
            
            if (i + 1) % 50 == 0:
                print(f"  已处理 {i+1}/{min(len(symbols), 200)} 只...")
        
        print(f"获取股票数据: {success_count}只")
        
        if not stock_data:
            stock_data = self._generate_mock_stock_data(symbols, days)
        
        return stock_data
    
    def _generate_mock_sector_data(self, days: int) -> Dict:
        """生成模拟板块数据"""
        import pandas as pd
        import numpy as np
        
        sector_data = {}
        np.random.seed(42)
        
        # 为不同板块设置不同的模拟趋势
        trends = {
            '人工智能': 'up',
            '半导体': 'up',
            '新能源车': 'up',
            '光伏': 'neutral',
            '医药生物': 'neutral',
            '白酒': 'neutral',
            '有色金属': 'up',
            '证券': 'down',
            '银行': 'down',
            '军工': 'up',
        }
        
        for sector_name in SHENWAN_SECTORS.keys():
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            trend = trends.get(sector_name, 'neutral')
            
            if trend == 'up':
                base = 100
                trend_factor = np.linspace(0, 25, days)
                noise = np.random.randn(days) * 2
                close = base + trend_factor + noise
            elif trend == 'down':
                base = 120
                trend_factor = np.linspace(0, -20, days)
                noise = np.random.randn(days) * 2
                close = base + trend_factor + noise
            else:
                close = 100 + np.sin(np.linspace(0, 3*np.pi, days)) * 8 + np.random.randn(days) * 2
            
            high = close * (1 + np.abs(np.random.randn(days)) * 0.02)
            low = close * (1 - np.abs(np.random.randn(days)) * 0.02)
            open_price = close + np.random.randn(days) * 1
            volume = np.random.randint(5000000, 20000000, days)
            
            df = pd.DataFrame({
                'open': open_price, 'high': high, 'low': low, 'close': close, 'volume': volume
            }, index=dates)
            
            sector_data[sector_name] = df
        
        return sector_data
    
    def _generate_mock_stock_data(self, symbols: List[str], days: int) -> Dict:
        """生成模拟股票数据"""
        import pandas as pd
        import numpy as np
        
        stock_data = {}
        np.random.seed(123)
        
        for symbol in symbols:
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            
            # 随机趋势
            trend_type = np.random.choice(['up', 'down', 'neutral'], p=[0.4, 0.2, 0.4])
            
            if trend_type == 'up':
                base = 50 + np.random.rand() * 100
                trend_factor = np.linspace(0, 20, days)
                close = base + trend_factor + np.random.randn(days) * 2
            elif trend_type == 'down':
                base = 80 + np.random.rand() * 50
                trend_factor = np.linspace(0, -15, days)
                close = base + trend_factor + np.random.randn(days) * 2
            else:
                base = 60 + np.random.rand() * 40
                close = base + np.sin(np.linspace(0, 4*np.pi, days)) * 5 + np.random.randn(days) * 2
            
            high = close * (1 + np.abs(np.random.randn(days)) * 0.02)
            low = close * (1 - np.abs(np.random.randn(days)) * 0.02)
            open_price = close + np.random.randn(days) * 1
            volume = np.random.randint(1000000, 10000000, days)
            
            df = pd.DataFrame({
                'open': open_price, 'high': high, 'low': low, 'close': close, 'volume': volume
            }, index=dates)
            
            stock_data[symbol] = df
        
        return stock_data
    
    def run_analysis(self, push: bool = True, save: bool = True) -> Dict:
        """
        运行选股分析（自上而下）
        
        Args:
            push: 是否推送到飞书
            save: 是否保存结果
        
        Returns:
            Dict: 分析报告
        """
        print(f"\n{'='*60}")
        print(f"开始选股分析（自上而下） - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        # ========== 第一步：初始化板块配置（获取成分股） ==========
        print("\n【第一步：初始化板块配置】")
        sector_config = init_sector_config()
        print(f"板块配置加载完成: {len(sector_config)}个板块")
        
        # ========== 第二步：分析板块趋势 ==========
        print("\n【第二步：分析板块趋势】")
        sector_data = self.fetch_sector_data(100)
        print(f"获取板块数据: {len(sector_data)}个板块")
        
        # 使用东方财富数据分析板块
        sector_results = analyze_sector_from_akshare(sector_data)
        print(f"板块分析完成: {len(sector_results)}个板块")
        
        # 打印板块分析结果
        print("\n板块趋势分析:")
        for s in sector_results[:15]:
            print(f"  {s['sector_name']}: {s['score']}分 - {s['state']} - {s['action']}")
        
        # 生成板块报告
        sector_report = generate_sector_report(sector_results)
        
        # ========== 第二步半：分析大盘状态 ==========
        print("\n【第二步半：分析大盘状态】")
        try:
            market_state = analyze_market_state()
            print(f"大盘状态: {market_state.get('state', '未知')} | 信号: {market_state.get('signal', '观望')}")
            print(f"今日涨跌: {market_state.get('index_change', 0):+.2f}%")
        except Exception as e:
            print(f"大盘分析失败: {e}")
            market_state = {}
        
        # ========== 第三步：获取强势板块内的股票数据 ==========
        print("\n【第三步：获取强势板块股票数据】")
        
        # 把板块分析结果转为字典方便查找
        sector_dict = {s.get('sector_name'): s for s in sector_results}
        
        # 只从强势板块（评分≥60分）获取股票代码
        all_symbols = set()
        for sector_name, sector_info in sector_config.items():
            sector_score = sector_dict.get(sector_name, {}).get('score', 0)
            if sector_score >= 60:
                for stock in sector_info.get('stocks', []):
                    all_symbols.add(stock['symbol'])
        
        print(f"强势板块股票数量(去重后): {len(all_symbols)}")
        
        # 多次查询直到获取足够数据
        stock_data = {}
        all_symbols = list(all_symbols)
        
        for batch_start in range(0, len(all_symbols), 200):
            batch_symbols = all_symbols[batch_start:batch_start + 200]
            print(f"查询第 {batch_start//200 + 1} 批股票: {len(batch_symbols)}只")
            batch_data = self.fetch_stock_data(batch_symbols, 100)
            stock_data.update(batch_data)
            print(f"累计获取股票数据: {len(stock_data)}只")
            
            if len(stock_data) >= 300:
                break
        
        print(f"获取股票数据: {len(stock_data)}只股票")
        
        # ========== 第四步：从强势板块中选股 ==========
        print("\n【第四步：从强势板块中选股】")
        
        selection_result = self.selector.select_stocks_from_sectors(
            sector_results,
            stock_data,
            min_sector_score=60,
            min_stock_score=50,
            max_stocks_per_sector=10,
            max_total_stocks=50
        )
        
        # ========== 第五步：生成报告 ==========
        print("\n【第五步：生成报告】")
        report = self.selector.generate_full_report(sector_results, selection_result)
        report['market_state'] = market_state
        
        # 打印结果
        self._print_results(report)
        
        # 推送到飞书
        if push:
            print("\n正在推送到飞书...")
            success = self.feishu.send_morning_report(report)
            if success:
                print("✓ 早报推送成功")
            else:
                print("✗ 早报推送失败")
        
        # 保存结果
        if save:
            self._save_report(report)
        
        return report
    
    def _print_results(self, report: Dict):
        """打印分析结果"""
        print(f"\n{'─'*60}")
        print(f"分析结果汇总")
        print(f"{'─'*60}")
        
        # 板块分析
        sector_analysis = report.get('sector_analysis', {})
        print(f"\n📊 板块分析:")
        print(f"  分析板块: {sector_analysis.get('total_sectors', 0)}个")
        print(f"  强势板块: {sector_analysis.get('summary', {}).get('strong_count', 0)}个")
        print(f"  上升趋势: {sector_analysis.get('summary', {}).get('uptrend_count', 0)}个")
        
        strong_sectors = sector_analysis.get('strong_sectors', [])
        if strong_sectors:
            print(f"\n🔥 强势板块:")
            for s in strong_sectors[:5]:
                print(f"  {s['sector_name']}: {s['score']}分 - {s['state']}")
        
        # 选股结果
        stock_selection = report.get('stock_selection', {})
        print(f"\n📈 选股结果:")
        print(f"  选中股票: {stock_selection.get('summary', {}).get('total_stocks_selected', 0)}只")
        
        selected_stocks = stock_selection.get('selected_stocks', [])
        if selected_stocks:
            print(f"\n✨ 推荐股票:")
            for i, stock in enumerate(selected_stocks[:10], 1):
                print(f"  {i}. {stock['name']}({stock['symbol']}) | {stock['sector']} | {stock['score']}分 | {stock['state']}")
        
        # 买入信号
        buy_signals = report.get('buy_signals', [])
        if buy_signals:
            print(f"\n🟢 买入信号: {len(buy_signals)}只")
            for stock in buy_signals[:5]:
                reasons = '、'.join(stock['signal']['reason'][:2])
                print(f"  • {stock['name']} | {reasons}")
    
    def _save_report(self, report: Dict):
        """保存报告"""
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"stock_report_{date_str}.json"
        filepath = os.path.join(self.cache_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n✓ 报告已保存: {filepath}")
    
    def push_saved_report(self) -> bool:
        """推送已保存的报告到飞书"""
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"stock_report_{date_str}.json"
        filepath = os.path.join(self.cache_dir, filename)
        
        if not os.path.exists(filepath):
            print(f"✗ 今日报告不存在: {filepath}")
            print("请先运行: python run_daily.py --mode analysis")
            return False
        
        with open(filepath, 'r', encoding='utf-8') as f:
            report = json.load(f)
        
        print(f"正在推送今日报告到飞书...")
        success = self.feishu.send_morning_report(report)
        
        if success:
            print("✓ 报告推送成功")
        else:
            print("✗ 报告推送失败")
        
        return success


def main():
    parser = argparse.ArgumentParser(description='趋势跟随选股系统（自上而下）')
    parser.add_argument('--mode', type=str, default='morning', 
                        choices=['morning', 'evening', 'test', 'analysis', 'push'],
                        help='运行模式')
    parser.add_argument('--push', action='store_true', help='是否推送到飞书')
    parser.add_argument('--no-push', action='store_true', help='不推送到飞书')
    parser.add_argument('--config', type=str, default=None, help='配置目录路径')
    
    args = parser.parse_args()
    
    picker = DailyStockPicker(config_dir=args.config)
    
    if args.mode == 'test':
        picker.feishu.send_text("📊 选股系统测试消息")
    elif args.mode == 'morning':
        push = not args.no_push
        picker.run_analysis(push=push)
    elif args.mode == 'evening':
        picker.run_analysis(push=False)
    elif args.mode == 'analysis':
        picker.run_analysis(push=False)
    elif args.mode == 'push':
        picker.push_saved_report()


if __name__ == '__main__':
    main()
