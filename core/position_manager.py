# coding=utf-8
"""
持仓管理模块
功能：持仓跟踪、收益统计、风险控制、止损止盈提醒
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict


class PositionManager:
    """持仓管理器"""
    
    def __init__(self, data_dir: str = './cache'):
        self.data_dir = data_dir
        self.positions_file = os.path.join(data_dir, 'positions.json')
        self.positions = self._load_positions()
        self.trade_history_file = os.path.join(data_dir, 'trade_history.json')
        self.trade_history = self._load_trade_history()
    
    def _load_positions(self) -> Dict:
        """加载持仓数据"""
        if os.path.exists(self.positions_file):
            try:
                with open(self.positions_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {'positions': [], 'last_update': ''}
    
    def _save_positions(self):
        """保存持仓数据"""
        self.positions['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(self.positions_file, 'w', encoding='utf-8') as f:
            json.dump(self.positions, f, ensure_ascii=False, indent=2)
    
    def _load_trade_history(self) -> List:
        """加载交易历史"""
        if os.path.exists(self.trade_history_file):
            try:
                with open(self.trade_history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return []
    
    def _save_trade_history(self):
        """保存交易历史"""
        with open(self.trade_history_file, 'w', encoding='utf-8') as f:
            json.dump(self.trade_history, f, ensure_ascii=False, indent=2)
    
    def add_position(self, symbol: str, name: str, quantity: int, 
                     avg_cost: float, buy_date: str = None, reason: str = '') -> bool:
        """
        添加持仓
        
        Args:
            symbol: 股票代码
            name: 股票名称
            quantity: 数量（股）
            avg_cost: 平均成本
            buy_date: 买入日期
            reason: 买入理由
        
        Returns:
            bool: 是否成功
        """
        if buy_date is None:
            buy_date = datetime.now().strftime('%Y-%m-%d')
        
        position = {
            'symbol': symbol,
            'name': name,
            'quantity': quantity,
            'avg_cost': avg_cost,
            'buy_date': buy_date,
            'reason': reason,
            'stop_loss': avg_cost * 0.93,
            'take_profit': avg_cost * 1.15,
            'add_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        self.positions['positions'].append(position)
        self._save_positions()
        
        self.add_trade_record('BUY', symbol, name, quantity, avg_cost, buy_date, reason)
        
        return True
    
    def remove_position(self, symbol: str, quantity: int = None, 
                       sell_price: float = None, sell_date: str = None, reason: str = '') -> bool:
        """
        卖出持仓
        
        Args:
            symbol: 股票代码
            quantity: 卖出数量（None表示全部）
            sell_price: 卖出价格
            sell_date: 卖出日期
            reason: 卖出理由
        
        Returns:
            bool: 是否成功
        """
        if sell_date is None:
            sell_date = datetime.now().strftime('%Y-%m-%d')
        
        positions = self.positions['positions']
        
        for pos in positions:
            if pos['symbol'] == symbol:
                if quantity is None or quantity >= pos['quantity']:
                    sell_qty = pos['quantity']
                    positions.remove(pos)
                else:
                    sell_qty = quantity
                    pos['quantity'] -= quantity
                
                if sell_price:
                    profit = (sell_price - pos['avg_cost']) * sell_qty
                    profit_pct = (sell_price - pos['avg_cost']) / pos['avg_cost'] * 100
                else:
                    profit = 0
                    profit_pct = 0
                
                self._save_positions()
                
                self.add_trade_record('SELL', symbol, pos['name'], sell_qty, 
                                     sell_price or 0, sell_date, reason, profit, profit_pct)
                return True
        
        return False
    
    def update_position_price(self, symbol: str, current_price: float) -> Optional[Dict]:
        """
        更新持仓现价
        
        Args:
            symbol: 股票代码
            current_price: 当前价格
        
        Returns:
            Dict: 更新后的持仓信息
        """
        positions = self.positions['positions']
        
        for pos in positions:
            if pos['symbol'] == symbol:
                pos['current_price'] = current_price
                pos['market_value'] = current_price * pos['quantity']
                pos['cost_value'] = pos['avg_cost'] * pos['quantity']
                pos['profit'] = (current_price - pos['avg_cost']) * pos['quantity']
                pos['profit_pct'] = (current_price - pos['avg_cost']) / pos['avg_cost'] * 100
                
                if pos.get('stop_loss') and current_price <= pos['stop_loss']:
                    pos['alert'] = '止损提醒'
                elif pos.get('take_profit') and current_price >= pos['take_profit']:
                    pos['alert'] = '止盈提醒'
                else:
                    pos['alert'] = None
                
                self._save_positions()
                return pos
        
        return None
    
    def update_all_prices(self, prices: Dict[str, float]) -> List[Dict]:
        """
        批量更新持仓价格
        
        Args:
            prices: {symbol: price} 字典
        
        Returns:
            List: 需要提醒的持仓列表
        """
        alerts = []
        
        for symbol, price in prices.items():
            pos = self.update_position_price(symbol, price)
            if pos and pos.get('alert'):
                alerts.append(pos)
        
        return alerts
    
    def get_positions_summary(self) -> Dict:
        """获取持仓汇总"""
        positions = self.positions['positions']
        
        if not positions:
            return {
                'total_market_value': 0,
                'total_cost_value': 0,
                'total_profit': 0,
                'total_profit_pct': 0,
                'position_count': 0,
                'win_count': 0,
                'loss_count': 0
            }
        
        total_market_value = sum(p.get('market_value', 0) for p in positions)
        total_cost_value = sum(p.get('cost_value', p['avg_cost'] * p['quantity']) for p in positions)
        total_profit = sum(p.get('profit', 0) for p in positions)
        total_profit_pct = (total_profit / total_cost_value * 100) if total_cost_value > 0 else 0
        
        win_count = sum(1 for p in positions if p.get('profit_pct', 0) > 0)
        loss_count = sum(1 for p in positions if p.get('profit_pct', 0) < 0)
        
        return {
            'total_market_value': total_market_value,
            'total_cost_value': total_cost_value,
            'total_profit': total_profit,
            'total_profit_pct': total_profit_pct,
            'position_count': len(positions),
            'win_count': win_count,
            'loss_count': loss_count
        }
    
    def get_positions(self) -> List[Dict]:
        """获取所有持仓"""
        return self.positions.get('positions', [])
    
    def add_trade_record(self, action: str, symbol: str, name: str, quantity: int,
                         price: float, date: str, reason: str = '',
                         profit: float = 0, profit_pct: float = 0):
        """添加交易记录"""
        record = {
            'action': action,
            'symbol': symbol,
            'name': name,
            'quantity': quantity,
            'price': price,
            'date': date,
            'reason': reason,
            'profit': profit,
            'profit_pct': profit_pct,
            'record_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        self.trade_history.append(record)
        
        if len(self.trade_history) > 1000:
            self.trade_history = self.trade_history[-1000:]
        
        self._save_trade_history()
    
    def get_trade_history(self, limit: int = 50) -> List:
        """获取交易历史"""
        return self.trade_history[-limit:]
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        if not self.trade_history:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'total_profit': 0,
                'avg_profit_pct': 0
            }
        
        sells = [t for t in self.trade_history if t['action'] == 'SELL' and t.get('profit_pct', 0) != 0]
        
        if not sells:
            return {
                'total_trades': len(self.trade_history),
                'win_rate': 0,
                'total_profit': 0,
                'avg_profit_pct': 0
            }
        
        wins = sum(1 for t in sells if t['profit_pct'] > 0)
        win_rate = wins / len(sells) * 100
        total_profit = sum(t.get('profit', 0) for t in sells)
        avg_profit_pct = sum(t.get('profit_pct', 0) for t in sells) / len(sells)
        
        return {
            'total_trades': len(self.trade_history),
            'completed_trades': len(sells),
            'win_rate': win_rate,
            'total_profit': total_profit,
            'avg_profit_pct': avg_profit_pct
        }
    
    def check_stop_loss_take_profit(self, symbol: str, current_price: float) -> Dict:
        """
        检查是否触发止损止盈
        
        Args:
            symbol: 股票代码
            current_price: 当前价格
        
        Returns:
            Dict: 检查结果
        """
        for pos in self.positions['positions']:
            if pos['symbol'] == symbol:
                result = {
                    'triggered': False,
                    'action': None,
                    'message': ''
                }
                
                if pos.get('stop_loss') and current_price <= pos['stop_loss']:
                    result['triggered'] = True
                    result['action'] = 'SELL'
                    result['message'] = f"触发止损！当前价格 {current_price:.2f} <= 止损价 {pos['stop_loss']:.2f}"
                elif pos.get('take_profit') and current_price >= pos['take_profit']:
                    result['triggered'] = True
                    result['action'] = 'SELL'
                    result['message'] = f"触发止盈！当前价格 {current_price:.2f} >= 止盈价 {pos['take_profit']:.2f}"
                
                return result
        
        return {'triggered': False, 'action': None, 'message': '未找到持仓'}
    
    def generate_position_report(self) -> str:
        """生成持仓报告"""
        summary = self.get_positions_summary()
        positions = self.get_positions()
        
        report = "📊 **持仓报告**\n\n"
        
        report += f"**持仓概况**\n"
        report += f"• 持仓数量: {summary['position_count']} 只\n"
        report += f"• 总市值: {summary['total_market_value']:,.2f} 元\n"
        report += f"• 总成本: {summary['total_cost_value']:,.2f} 元\n"
        report += f"• 总盈亏: {summary['total_profit']:+,.2f} 元 ({summary['total_profit_pct']:+.2f}%)\n"
        
        if positions:
            report += f"\n**持仓明细**\n"
            for pos in sorted(positions, key=lambda x: x.get('profit_pct', 0), reverse=True):
                profit_pct = pos.get('profit_pct', 0)
                emoji = "🟢" if profit_pct > 0 else "🔴"
                report += f"• {pos['name']}({pos['symbol']})\n"
                report += f"  持仓: {pos['quantity']}股 | 成本: {pos['avg_cost']:.2f} | 现价: {pos.get('current_price', 'N/A')}\n"
                report += f"  盈亏: {emoji} {profit_pct:+.2f}%\n"
        
        return report
